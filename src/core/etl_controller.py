
from src.common.product_master import ProductMaster
from src.common.sap_processor import SAPProcessor
from src.common.merger import Merger
from src.common.output_writer import OutputWriter

from src.vendors.delhivery import DelhiveryProcessor

from src.utils.logger import ETLLogger


class ETLController:

    def __init__(
        self,
        product_master_file,
        output_folder,
        vendor_configs
    ):

        self.product_master_file = product_master_file

        self.output_writer = OutputWriter(output_folder)

        self.vendor_configs = vendor_configs

        self.merger = Merger()

        self.logger = ETLLogger.get_logger(__name__)

    # -------------------------------------
    # Vendor Factory
    # -------------------------------------

    def get_vendor_processor(self, vendor_name):
        """Create the selected vendor processor.

        To add another vendor, import its processor and register its factory
        in this mapping. The dashboard's VENDOR_REGISTRY must also include
        that vendor's display name and reference-file configuration.
        """
        vendor_key = vendor_name.strip().lower()
        config = self.vendor_configs.get(vendor_key)

        if config is None:
            supported = ", ".join(sorted(self.vendor_configs)) or "none"
            raise ValueError(
                f"Unsupported vendor: {vendor_name}. Configured vendors: {supported}"
            )

        # Vendor factory registry. Keep vendor-specific setup isolated here.
        factories = {
            "delhivery": lambda cfg: DelhiveryProcessor(
                format_file=cfg["format_file"],
                oda_file=cfg["oda_file"],
                tat_matrix_data=cfg["tat_matrix_data"],
            ),
        }

        factory = factories.get(vendor_key)
        if factory is None:
            raise ValueError(
                f"No processor factory registered for vendor: {vendor_name}"
            )

        return factory(config)

    # -------------------------------------
    # Main ETL Execution
    # -------------------------------------

    def run(
        self,
        vendor_name,
        sap_file,
        vendor_files
    ):

        self.logger.info(
            "ETL started for vendor: %s",
            vendor_name
        )

        # 1. Load common Product Master
        product_master = ProductMaster(
            self.product_master_file
        ).load()

        # 2. Common SAP Processing
        sap_df = SAPProcessor(
            sap_file,
            product_master
        ).run()

        # 3. Vendor-specific Processing
        vendor_processor = self.get_vendor_processor(
            vendor_name
        )

        vendor_df = vendor_processor.process(
            vendor_files
        )

        # 4. Common Merger
        final_df = self.merger.merge(
            sap_df,
            vendor_df
        )

        # 5. Save Final Output
        output_file = self.output_writer.save(
            final_df
        )

        self.logger.info(
            "ETL completed successfully"
        )

        return output_file
