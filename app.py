from pathlib import Path
from uuid import uuid4
import os
import shutil
import sys

from flask import Flask, jsonify, render_template, request, send_file, session
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
MASTER_DIR = BASE_DIR / "master"
TEMPLATE_DIR = BASE_DIR / "src" / "templates"
ALLOWED_EXTENSIONS = {".xlsx", ".xls"}

for folder in (UPLOAD_DIR, OUTPUT_DIR, MASTER_DIR):
    folder.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, template_folder=str(TEMPLATE_DIR))
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "replace-this-with-a-random-secret")
app.config["MAX_CONTENT_LENGTH"] = 150 * 1024 * 1024

# Add future vendors here when their processor and reference files are ready.
# The UI options and the server-side validation both use this registry.
VENDOR_REGISTRY = {
    "delhivery": {
        "label": "Delhivery",
        "format_file": BASE_DIR / "src" / "vendors" / "delhivery" / "requirements" / "format.xlsx",
        "oda_file": BASE_DIR / "src" / "vendors" / "delhivery" / "requirements" / "ODA DELHIVERY (DELHIVERY).xlsx",
    }
}
DEFAULT_PRODUCT_MASTER = MASTER_DIR / "Product Master (CM).xlsx"


def allowed_file(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def get_vendor_configs():
    """Build the config expected by the existing ETLController."""
    from src.vendors.delhivery.tat_matrix import DelhiveryTATMatrix

    configs = {}
    for vendor_key, item in VENDOR_REGISTRY.items():
        if vendor_key == "delhivery":
            configs[vendor_key] = {
                "format_file": item["format_file"],
                "oda_file": item["oda_file"],
                # Uses the complete 9x9 matrix already maintained in tat_matrix.py.
                "tat_matrix_data": DelhiveryTATMatrix.DEFAULT_MATRIX_DATA,
            }
    return configs


def run_existing_pipeline(vendor_name, sap_file, vendor_file, product_master_file):
    """Run the project's actual ETLController and return its generated report."""
    from src.core.etl_controller import ETLController

    vendor_key = vendor_name.strip().lower()
    if vendor_key not in VENDOR_REGISTRY:
        raise ValueError(f"Unsupported vendor: {vendor_name}")

    vendor_settings = VENDOR_REGISTRY[vendor_key]
    required_reference_files = [vendor_settings["format_file"], vendor_settings["oda_file"]]
    missing_refs = [str(path) for path in required_reference_files if not path.exists()]
    if missing_refs:
        raise FileNotFoundError("Vendor reference file(s) missing: " + ", ".join(missing_refs))

    controller = ETLController(
        product_master_file=product_master_file,
        output_folder=OUTPUT_DIR,
        vendor_configs=get_vendor_configs(),
    )
    generated = controller.run(
        vendor_name=vendor_key,
        sap_file=str(sap_file),
        vendor_files=[str(vendor_file)],
    )
    generated_path = Path(generated)
    if not generated_path.is_absolute():
        generated_path = BASE_DIR / generated_path
    if not generated_path.exists():
        raise FileNotFoundError(f"ETLController did not create the expected Excel report: {generated_path}")
    return generated_path


@app.get("/")
def index():
    return render_template(
        "index.html",
        vendors=[{"value": key, "label": value["label"]} for key, value in VENDOR_REGISTRY.items()],
        product_master_exists=DEFAULT_PRODUCT_MASTER.exists(),
    )


@app.post("/upload")
def upload_files():
    vendor_name = (request.form.get("vendor_name") or "").strip().lower()
    if vendor_name not in VENDOR_REGISTRY:
        return jsonify(success=False, message="Please select a supported vendor."), 400

    sap = request.files.get("sap_file")
    vendor = request.files.get("vendor_file")
    master = request.files.get("product_master_file")

    if not sap or not sap.filename:
        return jsonify(success=False, message="Please select the SAP Excel file."), 400
    if not vendor or not vendor.filename:
        return jsonify(success=False, message=f"Please select the {VENDOR_REGISTRY[vendor_name]['label']} vendor Excel file."), 400
    if not allowed_file(sap.filename) or not allowed_file(vendor.filename):
        return jsonify(success=False, message="SAP and vendor files must be .xlsx or .xls files."), 400
    if master and master.filename and not allowed_file(master.filename):
        return jsonify(success=False, message="Product Master must be an .xlsx or .xls file."), 400

    job_id = uuid4().hex
    job_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    sap_path = job_dir / f"sap_{secure_filename(sap.filename)}"
    vendor_path = job_dir / f"vendor_{secure_filename(vendor.filename)}"
    sap.save(sap_path)
    vendor.save(vendor_path)

    product_master_path = None
    if master and master.filename:
        product_master_path = job_dir / f"product_master_{secure_filename(master.filename)}"
        master.save(product_master_path)
    elif DEFAULT_PRODUCT_MASTER.exists():
        product_master_path = DEFAULT_PRODUCT_MASTER

    if product_master_path is None:
        # Keep the SAP/vendor upload paths in session so the user only needs to add the master file.
        session["job_id"] = job_id
        session["vendor_name"] = vendor_name
        session["sap_path"] = str(sap_path)
        session["vendor_path"] = str(vendor_path)
        return jsonify(
            success=False,
            needs_product_master=True,
            message=("Product Master file is not present in the project's master folder. "
                     "Upload Product Master (CM).xlsx to continue."),
            sap_filename=sap.filename,
            vendor_filename=vendor.filename,
        ), 400

    session["job_id"] = job_id
    session["vendor_name"] = vendor_name
    session["sap_path"] = str(sap_path)
    session["vendor_path"] = str(vendor_path)
    session["product_master_path"] = str(product_master_path)
    session.pop("output_path", None)

    return jsonify(
        success=True,
        message="Files uploaded successfully. Ready to run the pipeline.",
        vendor=VENDOR_REGISTRY[vendor_name]["label"],
        sap_filename=sap.filename,
        vendor_filename=vendor.filename,
        product_master_filename=product_master_path.name,
    )


@app.post("/run")
def run_pipeline():
    required_session_values = ["vendor_name", "sap_path", "vendor_path", "product_master_path"]
    if any(not session.get(key) for key in required_session_values):
        return jsonify(success=False, message="Upload the SAP file, vendor file and Product Master before running."), 400

    sap_path = Path(session["sap_path"])
    vendor_path = Path(session["vendor_path"])
    master_path = Path(session["product_master_path"])
    for label, path in (("SAP file", sap_path), ("Vendor file", vendor_path), ("Product Master", master_path)):
        if not path.exists():
            return jsonify(success=False, message=f"{label} was not found. Please upload it again."), 400

    try:
        result_path = run_existing_pipeline(
            vendor_name=session["vendor_name"],
            sap_file=sap_path,
            vendor_file=vendor_path,
            product_master_file=master_path,
        )
        # Keep the exact output path in the user's session for the download endpoint.
        session["output_path"] = str(result_path)
        return jsonify(
            success=True,
            message="Processing completed successfully.",
            download_url="/download",
            output_filename=result_path.name,
        )
    except Exception as exc:
        app.logger.exception("ETL pipeline failed")
        return jsonify(success=False, message=f"Pipeline failed: {exc}"), 500


@app.get("/download")
def download_report():
    output_path = session.get("output_path")
    if not output_path or not Path(output_path).exists():
        return jsonify(success=False, message="No processed report is available. Run the pipeline first."), 404
    path = Path(output_path)
    return send_file(
        path,
        as_attachment=True,
        download_name=path.name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
