from pathlib import Path

import numpy as np
import pandas as pd

from src.core.base_vendor import BaseVendorProcessor
from src.utils.logger import ETLLogger


# City groupings and rates are taken from the supplied AR logistics.py rules.
DELHI_NCR = {
    "DELHI", "NEW DELHI", "NOIDA", "GREATER NOIDA", "GHAZIABAD",
    "FARIDABAD", "GURGAON", "GURUGRAM", "DADRI", "FARUKH NAGAR",
    "FARUKHNAGAR", "NAJAFGARH", "SONIPAT", "BAHADURGARH", "REWARI",
    "PALWAL",
}

GROUP_2_CITIES = {
    "JAIPUR", "ZIRAKPUR", "CHANDIGARH", "MOHALI", "SAS NAGAR",
    "SAHIBZADA AJIT SINGH", "KHARAR", "DERA BASSI", "KALKA",
    "PANCHKULA", "PINJORE", "AMBALA", "KARNAL", "KURUKSHETRA",
    "KAITHAL", "YAMUNA NAGAR", "ASSANDH", "PANIPAT", "HISAR", "HANSI",
    "SIRSA", "HARYANA", "MEERUT", "ALIGARH", "SAHARANPUR", "AGRA",
    "MATHURA", "BADDI",
}

GROUP_3_CITIES = {
    "LUCKNOW", "KANPUR", "UTTARAKHAND", "DEHRADUN", "RISHIKESH",
    "ROORKEE", "HALDWANI", "PUNJAB", "LUDHIANA", "JAGRON", "JAGRAON",
    "AMRITSAR", "JALANDHAR", "PHAGWARA", "KAPURTHALA", "PATHANKOT",
    "HOSHIARPUR", "BATALA", "MOGA", "FEROZPUR", "BARNALA", "BHATINDA",
    "BATHINDA", "MALERKOTLA", "DHURI", "NAKODAR", "KOT KAPURA", "SIRHIND",
    "RAJPURA", "PATIALA", "SANGRUR", "RAJASTHAN", "SRI GANGANAGAR",
    "BAREILLY", "JAMMU", "SRINAGAR", "HARIDWAR",
}

NCR_ORIGINS = {
    "GURGAON", "GURUGRAM", "GHAZIABAD", "FARUKH NAGAR", "FARUKHNAGAR",
    "NAJAFGARH", "DELHI", "NOIDA", "FARIDABAD",
}
ZIRAKPUR_ORIGINS = {"ZIRAKPUR", "CHANDIGARH", "MOHALI", "PANCHKULA"}

REQUIRED_VENDOR_COLUMNS = [
    "origin", "destination", "rate", "weight", "delivery date",
    "date", "basic amt", "awb no.",
]


def get_zone_rate_tat(origin, destination):
    """Return (zone, expected rate, TAT) using the supplied AR Logistics matrix."""
    origin = "" if pd.isna(origin) else str(origin).upper().strip()
    destination = "" if pd.isna(destination) else str(destination).upper().strip()

    if origin in NCR_ORIGINS:
        if destination in DELHI_NCR:
            return pd.Series(["NORTH", 5.00, 1])
        if destination in GROUP_2_CITIES:
            return pd.Series(["NORTH II", 5.50, 2])
        if destination in GROUP_3_CITIES:
            return pd.Series(["NORTH III", 6.49, 2])

    elif origin in ZIRAKPUR_ORIGINS:
        if destination in GROUP_2_CITIES:
            return pd.Series(["NORTH", 5.00, 2])
        if destination in DELHI_NCR:
            return pd.Series(["NORTH II", 5.50, 2])
        if destination in GROUP_3_CITIES:
            return pd.Series(["NORTH III", 6.49, 3])

    # Return / reverse shipments to a Delhi-NCR hub.
    elif destination in DELHI_NCR:
        if origin in GROUP_2_CITIES:
            return pd.Series(["NORTH II", 5.50, 2])
        if origin in GROUP_3_CITIES:
            return pd.Series(["NORTH III", 6.49, 2])

    return pd.Series(["CHECK", np.nan, np.nan])


class ARLogisticsProcessor(BaseVendorProcessor):
    """Load and calculate AR Logistics vendor charges for uploaded Excel files."""

    def __init__(self):
        super().__init__("AR Logistics")
        self.logger = ETLLogger.get_logger(__name__)

    @staticmethod
    def _clean_headers(df):
        df = df.copy()
        df.columns = [str(column).strip().lower() for column in df.columns]
        return df

    def load_vendor_data(self, files):
        if not files:
            raise ValueError("Please upload at least one AR Logistics vendor Excel file.")

        frames = []
        for file in files:
            self.logger.info("Reading AR Logistics file: %s", file)
            df = self._clean_headers(pd.read_excel(file))
            missing = [column for column in REQUIRED_VENDOR_COLUMNS if column not in df.columns]
            if missing:
                raise ValueError(
                    f"AR Logistics file '{Path(file).name}' is missing required column(s): "
                    + ", ".join(missing)
                )
            frames.append(df)

        # Concatenation aligns columns by header, so files with extra columns are retained.
        vendor_df = pd.concat(frames, ignore_index=True, sort=False)
        self.logger.info("Loaded %s AR Logistics vendor records", len(vendor_df))
        return vendor_df

    def process(self, files):
        self.logger.info("AR Logistics processing started")
        output_df = self.load_vendor_data(files)

        # Zone, expected rate and TAT.
        zone_data = output_df.apply(
            lambda row: get_zone_rate_tat(row["origin"], row["destination"]),
            axis=1,
        )
        zone_data.columns = ["ZONE", "Expected_Rate", "TAT"]
        output_df[["ZONE", "Expected_Rate", "TAT"]] = zone_data

        # Rate check and excess amount.
        actual_rate = pd.to_numeric(output_df["rate"], errors="coerce")
        expected_rate = pd.to_numeric(output_df["Expected_Rate"], errors="coerce")
        weight = pd.to_numeric(output_df["weight"], errors="coerce")

        rate_status = np.select(
            [expected_rate.isna() | actual_rate.isna(), actual_rate <= expected_rate],
            ["CHECK", "OK asp cont"],
            default="excess",
        )
        output_df["Rate_check"] = rate_status
        output_df["rate_excess"] = np.where(
            output_df["Rate_check"].eq("excess"),
            actual_rate - expected_rate,
            0.0,
        )
        output_df["rate_amount_excess"] = (
            pd.to_numeric(output_df["rate_excess"], errors="coerce") * weight
        )

        # Transit time and liquidated damages (LD).
        output_df["delivery date"] = pd.to_datetime(output_df["delivery date"], errors="coerce", dayfirst=True)
        output_df["date"] = pd.to_datetime(output_df["date"], errors="coerce", dayfirst=True)
        output_df["transit day"] = (
            output_df["delivery date"] - output_df["date"]
        ).dt.days.astype("Int64")
        tat = pd.to_numeric(output_df["TAT"], errors="coerce").astype("Int64")
        output_df["delay day"] = output_df["transit day"] - tat

        delay = pd.to_numeric(output_df["delay day"], errors="coerce").fillna(0)
        basic_amount = pd.to_numeric(output_df["basic amt"], errors="coerce").fillna(0)
        output_df["LD_Amount"] = np.where(
            delay > 2,
            basic_amount * 0.15,
            np.where(delay == 2, basic_amount * 0.10, 0.0),
        )

        self.logger.info("AR Logistics rate, TAT and LD calculations completed")
        return output_df
