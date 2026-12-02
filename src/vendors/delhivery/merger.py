
import pandas as pd
import numpy as np

from src.utils.logger import ETLLogger


class Merger:

    def __init__(self):

        self.logger = ETLLogger.get_logger(__name__)

    def merge(self, sap_df, vendor_df):

        self.logger.info("Merging SAP and vendor data")

        final_df = sap_df.merge(
            vendor_df,
            left_on="U LR NO.",
            right_on="LRN",
            how="left"
        )

        # -------------------------------------
        # Weight Check
        # -------------------------------------

        billed_weight = pd.to_numeric(
            final_df["Billed Weight"],
            errors="coerce"
        )

        total_weight = pd.to_numeric(
            final_df["total LR WT"],
            errors="coerce"
        )

        final_df["WT check"] = (
            billed_weight - total_weight
        )

        # -------------------------------------
        # WT Excess
        # -------------------------------------

        missing_weight = (
            final_df["total LR WT"].isna()
            | final_df["total LR WT"].astype(str).eq("")
        )

        final_df["WT excess"] = np.where(
            missing_weight,
            "",
            np.where(
                total_weight == 0,
                "need WT confirmation",
                np.where(
                    final_df["WT check"] <= 10,
                    "OK",
                    "excess"
                )
            )
        )

        # -------------------------------------
        # WT Amount Excess
        # -------------------------------------

        rate = pd.to_numeric(
            final_df["Rate"],
            errors="coerce"
        )

        excess_amount = (
            np.floor(final_df["WT check"] / 10)
            * 10
            * rate
        )

        final_df["WT amount excess"] = np.where(
            final_df["WT excess"] == "excess",
            excess_amount,
            ""
        )

        self.logger.info(
            "Merge completed. Total rows: %s",
            len(final_df)
        )

        return final_df
