
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

# Common files
MASTER_DIR = BASE_DIR / "master"
PRODUCT_MASTER_FILE = MASTER_DIR / "Product Master (CM).xlsx"

# Upload directories
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
LOG_DIR = BASE_DIR / "logs"

SAP_UPLOAD_DIR = UPLOAD_DIR / "SAP_Data"
VENDOR_UPLOAD_DIR = UPLOAD_DIR / "Vendor_Data"
# ----------------------------------------
# Delhivery constants
# -----------------------------------------
DELHIVERY_DIR = (
    BASE_DIR / "src" / "vendors" / "delhivery"
)

DELHIVERY_REQUIREMENTS = (
    DELHIVERY_DIR / "requirements"
)

DELHIVERY_FORMAT_FILE = (
    DELHIVERY_REQUIREMENTS / "format.xlsx"
)

DELHIVERY_ODA_FILE = (
    DELHIVERY_REQUIREMENTS / "ODA DELHIVERY (DELHIVERY).xlsx"
)
# ----------------------------------------
# Century Cargo constants
# -----------------------------------------
CENTURY_DIR = (
    BASE_DIR / "src" / "vendors" / "century_cargo"
)
CENTURY_FORMAT_FILE = (
    CENTURY_DIR / "requirements" / "format.xlsx"
)

# Create application directories
for folder in [
    MASTER_DIR,
    UPLOAD_DIR,
    OUTPUT_DIR,
    LOG_DIR,
    SAP_UPLOAD_DIR,
    VENDOR_UPLOAD_DIR,
]:
    folder.mkdir(parents=True, exist_ok=True)
