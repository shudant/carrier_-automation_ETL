from pathlib import Path

import pandas as pd

from config import (
    PRODUCT_MASTER_FILE,
    OUTPUT_DIR,
    DELHIVERY_FORMAT_FILE,
    DELHIVERY_ODA_FILE,
    CENTURY_FORMAT_FILE,
)
from src.common.product_master import ProductMaster
from src.common.sap_processor import SAPProcessor
from src.common.output_writer import OutputWriter
from src.vendors.delhivery import DelhiveryProcessor, DelhiveryMerger
from src.vendors.century_cargo import CenturyCargoProcessor, CenturyCargoMerger
from src.vendors.AR_logistics import ARLogisticsProcessor,ARLogisticsMerger 
from src.utils.logger import ETLLogger


class ETLController:
    """Routes the uploaded SAP/vendor files through vendor-specific ETL logic."""

    def __init__(self, output_folder=None):
        self.output_folder = Path(output_folder or OUTPUT_DIR)
        self.output_writer = OutputWriter(self.output_folder)
        self.logger = ETLLogger.get_logger(__name__)

    def run(self, vendor_name, sap_file, vendor_files):
        vendor_key = str(vendor_name).strip().lower().replace(" ", "_")
        self.logger.info("ETL started for vendor: %s", vendor_name)

        if vendor_key == "delhivery":
            return self._run_delhivery(sap_file, vendor_files)
        if vendor_key in {"century_cargo"}:
            return self._run_century_cargo(sap_file, vendor_files)
        if vendor_key == "ar_logistics":
            return self._run_ar_logistics(sap_file, vendor_files)
        raise ValueError(f"Unsupported vendor selected: {vendor_name}")

##################################################################################################
    # -------------------------------------
    # Vendor Factory
    # -------------------------------------

#------------------------------------------------------# 
##################### DELHIVERY #########################
#------------------------------------------------------#

    def _run_delhivery(self, sap_file, vendor_files):
        if not PRODUCT_MASTER_FILE.exists():
            raise FileNotFoundError(
                f"Product Master not found: {PRODUCT_MASTER_FILE}. "
                "Place Product Master (CM).xlsx in the master folder."
            )
        if not DELHIVERY_FORMAT_FILE.exists():
            raise FileNotFoundError(f"Delhivery format file not found: {DELHIVERY_FORMAT_FILE}")
        if not DELHIVERY_ODA_FILE.exists():
            raise FileNotFoundError(f"Delhivery ODA reference file not found: {DELHIVERY_ODA_FILE}")

        product_master = ProductMaster(PRODUCT_MASTER_FILE).load()
        sap_df = SAPProcessor(sap_file, product_master).run()
        vendor_df = DelhiveryProcessor(
            format_file=DELHIVERY_FORMAT_FILE,
            oda_file=DELHIVERY_ODA_FILE,
            tat_matrix_data=None,
        ).process(vendor_files)
        final_df = DelhiveryMerger().merge(sap_df, vendor_df)
        return self.output_writer.save(final_df)
    
#-----------------------------------------------------------# 
##################### century_cargo #########################
#-----------------------------------------------------------#

    def _run_century_cargo(self, sap_file, vendor_files):
        if not CENTURY_FORMAT_FILE.exists():
            raise FileNotFoundError(f"Century Cargo format file not found: {CENTURY_FORMAT_FILE}")

        # Century Cargo's supplied script queried Sap_data from SQL Server.
        # This version reads the SAP workbook uploaded on the dashboard instead.
        sap_df = pd.read_excel(sap_file)
        sap_df.columns = [str(c).strip() for c in sap_df.columns]

        vendor_df = CenturyCargoProcessor(CENTURY_FORMAT_FILE).process(vendor_files)
        final_df = CenturyCargoMerger().merge(sap_df, vendor_df)
        return self.output_writer.save(final_df)

#-----------------------------------------------------------# 
##################### AR_logistics #########################
#-----------------------------------------------------------#

    def _run_ar_logistics(self, sap_file, vendor_files):

        if not PRODUCT_MASTER_FILE.exists():
            raise FileNotFoundError(
                f"Product Master not found: {PRODUCT_MASTER_FILE}"
        )

        product_master = ProductMaster(PRODUCT_MASTER_FILE).load()

        sap_df = SAPProcessor(
            sap_file,
            product_master
        ).run()

        vendor_df = ARLogisticsProcessor().process(vendor_files)

        final_df = ARLogisticsMerger().merge(
            sap_df,
            vendor_df
        )
        return self.output_writer.save(final_df)