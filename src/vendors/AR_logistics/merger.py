import numpy as np
import pandas as pd

from src.utils.logger import ETLLogger


class ARLogisticsMerger:
    """Merge processed AR Logistics rows with the SAP LR-weight pivot."""

    def __init__(self):
        self.logger = ETLLogger.get_logger(__name__)

    @staticmethod
    def _normalise_key(series):
        values = series.astype("string").str.strip()
        values = values.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "<NA>": pd.NA})
        return values.str.replace(r"\.0$", "", regex=True)

    def merge(self, sap_df, vendor_df):
        self.logger.info("Merging AR Logistics data with uploaded SAP data")
        sap = sap_df.copy()
        vendor = vendor_df.copy()

        if "U LR NO." not in sap.columns or "total LR WT" not in sap.columns:
            raise ValueError("SAP processing did not produce 'U LR NO.' and 'total LR WT' columns.")
        if "awb no." not in vendor.columns:
            raise ValueError("AR Logistics vendor data is missing the 'awb no.' column.")

        sap["__lr_key"] = self._normalise_key(sap["U LR NO."])
        vendor["__awb_key"] = self._normalise_key(vendor["awb no."])

        final_df = sap.merge(
            vendor,
            left_on="__lr_key",
            right_on="__awb_key",
            how="left",
            sort=False,
            suffixes=("", "_vendor"),
        )
        final_df.drop(columns=["__lr_key", "__awb_key"], inplace=True)

        # Weight comparison follows the supplied script's 10 kg tolerance.
        vendor_weight = pd.to_numeric(final_df.get("weight"), errors="coerce")
        sap_weight = pd.to_numeric(final_df["total LR WT"], errors="coerce")
        has_sap_weight = (
            final_df["total LR WT"].notna()
            & final_df["total LR WT"].astype(str).str.strip().ne("")
        )
        final_df["WT check"] = vendor_weight - sap_weight

        final_df["WT excess"] = np.select(
            [
                ~has_sap_weight,
                has_sap_weight & sap_weight.eq(0),
                has_sap_weight & vendor_weight.isna(),
                has_sap_weight & (vendor_weight - sap_weight).le(10),
            ],
            ["", "need WT confirmation", "CHECK", "OK"],
            default="excess",
        )

        rate = pd.to_numeric(final_df.get("rate"), errors="coerce")
        weight_difference = pd.to_numeric(final_df["WT check"], errors="coerce")
        excess_amount = np.floor(weight_difference / 10) * 10 * rate
        final_df["WT amount excess"] = np.where(
            final_df["WT excess"].eq("excess"),
            excess_amount,
            "",
        )

        self.logger.info("AR Logistics merge completed. Total rows: %s", len(final_df))
        return final_df
