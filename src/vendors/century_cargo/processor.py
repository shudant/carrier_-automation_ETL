from pathlib import Path
import pandas as pd
from src.core.base_vendor import BaseVendorProcessor
from src.utils.logger import ETLLogger


class CenturyCargoProcessor(BaseVendorProcessor):
    """Load and prepare Century Cargo vendor Excel files using format.xlsx."""

    def __init__(self, format_file):
        super().__init__("Century Cargo")
        self.format_file = Path(format_file)
        self.logger = ETLLogger.get_logger(__name__)

    @staticmethod
    def _clean_headers(df):
        df = df.copy()
        df.columns = [str(c).strip() for c in df.columns]
        return df

    def load_vendor_data(self, files):
        if not files:
            raise ValueError("Please upload at least one Century Cargo vendor Excel file.")
        if not self.format_file.exists():
            raise FileNotFoundError(f"Century Cargo format file not found: {self.format_file}")
        format_df = self._clean_headers(pd.read_excel(self.format_file))
        required_columns = list(format_df.columns)
        if not required_columns:
            raise ValueError("Century Cargo format.xlsx has no column headers.")
        frames = []
        for file in files:
            self.logger.info("Reading Century Cargo file: %s", file)
            df = self._clean_headers(pd.read_excel(file))
            for col in required_columns:
                if col not in df.columns:
                    df[col] = 0
            frames.append(df[required_columns])
        vendor_df = pd.concat([format_df[required_columns]] + frames, ignore_index=True)
        return self._add_derived_keys(vendor_df)

    @staticmethod
    def _insert_after(df, source_col, new_col, values):
        if new_col in df.columns:
            df = df.drop(columns=[new_col])
        idx = df.columns.get_loc(source_col) + 1
        df.insert(idx, new_col, values)
        return df

    def _add_derived_keys(self, df):
        if "LR#" not in df.columns:
            raise ValueError("Century Cargo format/vendor file is missing the 'LR#' column.")
        if "CARL Inv#" not in df.columns:
            raise ValueError("Century Cargo format/vendor file is missing the 'CARL Inv#' column.")
        lr_values = df["LR#"].astype("string").str.strip().str.split("-", n=1).str[1]
        lr_values = lr_values.where(df["LR#"].notna(), pd.NA).str.strip()
        df = self._insert_after(df, "LR#", "LR", lr_values)
        invoice_values = df["CARL Inv#"].astype("string").str.strip().str.slice(0, 10)
        invoice_values = invoice_values.where(df["CARL Inv#"].notna(), pd.NA)
        return self._insert_after(df, "CARL Inv#", "CARL Inv", invoice_values)

    def process(self, files):
        self.logger.info("Century Cargo processing started")
        vendor_df = self.load_vendor_data(files)
        self.logger.info("Loaded %s Century Cargo records", len(vendor_df))
        return vendor_df
