
import pandas as pd

from src.utils.logger import ETLLogger


class ProductMaster:

    def __init__(self, file_path):

        self.file_path = file_path
        self.logger = ETLLogger.get_logger(__name__)

        self.data = None

    def load(self):

        self.data = pd.read_excel(self.file_path)

        required_columns = ["Material", "sumif"]

        missing = [
            col for col in required_columns
            if col not in self.data.columns
        ]

        if missing:
            raise ValueError(
                f"Product Master missing columns: {missing}"
            )

        self.data = self.data.drop_duplicates(
            subset=["Material"],
            keep="first"
        )

        self.logger.info("Product Master loaded successfully")

        return self.data
