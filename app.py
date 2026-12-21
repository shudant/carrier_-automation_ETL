from pathlib import Path
from uuid import uuid4
import os

from flask import Flask, jsonify, render_template, request, send_file, session
from werkzeug.utils import secure_filename

from config import BASE_DIR, UPLOAD_DIR, OUTPUT_DIR
from src.core.etl_controller import ETLController

TEMPLATE_DIR = BASE_DIR / "src" / "templates"
ALLOWED_EXTENSIONS = {".xlsx", ".xls"}
MAX_UPLOAD_BYTES = 100 * 1024 * 1024

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, template_folder=str(TEMPLATE_DIR))
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "please-change-this-secret-key")
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES


def allowed_file(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/upload")
def upload_files():
    vendor_name = (request.form.get("vendor_name") or "").strip()
    if vendor_name not in {
        "Delhivery",
        "Century Cargo",
        "AR Logistics"
        }:
        
        return jsonify(success=False, message="Please select a supported vendor."), 400

    sap = request.files.get("sap_file")
    vendor_files = [f for f in request.files.getlist("vendor_file") if f and f.filename]

    if not sap or not sap.filename:
        return jsonify(success=False, message="Please select the SAP Excel file."), 400
    if not vendor_files:
        return jsonify(success=False, message="Please select at least one vendor Excel file."), 400
    if not allowed_file(sap.filename) or any(not allowed_file(f.filename) for f in vendor_files):
        return jsonify(success=False, message="Only .xlsx and .xls files are supported."), 400

    job_id = uuid4().hex
    job_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    sap_name = secure_filename(sap.filename)
    sap_path = job_dir / f"sap_{sap_name}"
    sap.save(sap_path)

    saved_vendor_paths = []
    saved_vendor_names = []
    for index, file in enumerate(vendor_files, start=1):
        vendor_name_safe = secure_filename(file.filename)
        vendor_path = job_dir / f"vendor_{index}_{vendor_name_safe}"
        file.save(vendor_path)
        saved_vendor_paths.append(str(vendor_path))
        saved_vendor_names.append(vendor_name_safe)

    session.clear()
    session["job_id"] = job_id
    session["vendor_name"] = vendor_name
    session["sap_path"] = str(sap_path)
    session["vendor_paths"] = saved_vendor_paths

    return jsonify(
        success=True,
        message="SAP and vendor files uploaded successfully.",
        vendor_name=vendor_name,
        sap_filename=sap_name,
        vendor_filenames=saved_vendor_names,
    )


@app.post("/run")
def run_pipeline():
    sap_path = session.get("sap_path")
    vendor_paths = session.get("vendor_paths") or []
    vendor_name = session.get("vendor_name")

    if not sap_path or not vendor_paths or not vendor_name:
        return jsonify(success=False, message="Select a vendor and upload SAP and vendor files first."), 400

    sap_file = Path(sap_path)
    vendor_files = [Path(p) for p in vendor_paths]
    if not sap_file.exists() or not all(p.exists() for p in vendor_files):
        return jsonify(success=False, message="One or more uploaded files are missing. Please upload again."), 400

    try:
        result_path = Path(ETLController(output_folder=OUTPUT_DIR).run(vendor_name, sap_file, vendor_files))
        if not result_path.exists():
            return jsonify(success=False, message="Pipeline finished but the output Excel file was not created."), 500
        session["output_path"] = str(result_path)
        return jsonify(success=True, message=f"{vendor_name} processing completed successfully.", output_filename=result_path.name)
    except Exception as exc:
        app.logger.exception("ETL pipeline failed")
        return jsonify(success=False, message=str(exc)), 500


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


@app.errorhandler(413)
def too_large(_error):
    return jsonify(success=False, message="Upload is too large. Maximum combined request size is 100 MB."), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
    # if its run in local host 
    # app.run(host="127.0.0.1", port=5000, debug=True)

