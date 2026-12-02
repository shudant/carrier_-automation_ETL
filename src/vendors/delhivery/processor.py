
import pandas as pd

from src.core.base_vendor import BaseVendorProcessor
from src.vendors.delhivery.destination import DestinationMapper
from src.vendors.delhivery.rate_matrix import DelhiveryRateMatrix
from src.vendors.delhivery.tat_matrix import DelhiveryTATMatrix
from src.vendors.delhivery.oda_check import DelhiveryODACheck
from src.utils.logger import ETLLogger


class DelhiveryProcessor(BaseVendorProcessor):

    def __init__(
        self,
        format_file,
        oda_file,
        tat_matrix_data
    ):

        super().__init__("Delhivery")

        self.format_file = format_file
        self.oda_file = oda_file

        self.logger = ETLLogger.get_logger(__name__)

        # Create component objects
        self.destination_mapper = DestinationMapper()

        self.rate_processor = DelhiveryRateMatrix()

        self.tat_processor = DelhiveryTATMatrix(
            tat_matrix_data
        )

        self.oda_processor = DelhiveryODACheck(
            oda_file
        )

    # -------------------------------------
    # Load Vendor Data
    # -------------------------------------

    def load_vendor_data(self, files):

        self.logger.info("Loading Delhivery files")

        format_df = pd.read_excel(self.format_file)

        required_columns = list(format_df.columns)

        all_data = []

        if not files:
            raise ValueError("No Delhivery files uploaded")

        for file in files:

            self.logger.info(
                "Reading vendor file: %s", file
            )

            df = pd.read_excel(file)

            # Add missing columns
            for col in required_columns:

                if col not in df.columns:
                    df[col] = 0

            # Select format columns
            df = df[required_columns]

            all_data.append(df)

        vendor_df = pd.concat(
            [format_df] + all_data,
            ignore_index=True
        )

        self.logger.info(
            "Loaded %s vendor records",
            len(vendor_df)
        )

        return vendor_df

    # -------------------------------------
    # Main Processing Pipeline
    # -------------------------------------

    def process(self, files):

        self.logger.info(
            "Delhivery processing started"
        )

        # 1. Load
        vendor_df = self.load_vendor_data(files)

        # 2. Destination Mapping
        vendor_df = self.destination_mapper.process(
            vendor_df
        )

        self.logger.info("Destination mapping completed")

        # 3. TAT Matrix
        vendor_df = self.tat_processor.process(
            vendor_df
        )

        self.logger.info("TAT calculation completed")

        # 4. Rate Matrix
        vendor_df = self.rate_processor.process(
            vendor_df
        )

        self.logger.info("Rate calculation completed")

        # 5. ODA and charge checks , Waybill Check , Handling Charge Check
        vendor_df = self.oda_processor.process(
            vendor_df
        )

        self.logger.info(
            "Delhivery processing completed"
        )

        return vendor_df
