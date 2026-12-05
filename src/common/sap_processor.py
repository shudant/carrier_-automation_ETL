
import pandas as pd

from src.utils.logger import ETLLogger


class SAPProcessor:

    GROUP_COLUMNS = [
        "LR No",
        "Inv.Doc.no.",
        "Sold Name",
        "Ship Name",
        "Ship City",
        "Mat.CO",
        "Mat Desc",
        "Comp co",
        "SAL_STK_MAT",
        "Cost Center"
    ]

    def __init__(self, sap_file, product_master):

        self.sap_file = sap_file
        self.product_master = product_master

        self.logger = ETLLogger.get_logger(__name__)

    def run(self):

        self.logger.info("SAP processing started")

        # Read SAP file
        sap_df = pd.read_excel(self.sap_file)
        sap_df.columns = [
            str(column).strip()
            for column in sap_df.columns
            ]

        # Validate columns
        required = self.GROUP_COLUMNS + ["Mat Qty"]

        missing = [
            col for col in required
            if col not in sap_df.columns
        ]

        if missing:
            raise ValueError(f"SAP columns missing: {missing}")

        # SAP Pivot
        sap_pivot = (
            sap_df.groupby(
                self.GROUP_COLUMNS,
                dropna=False
            )["Mat Qty"]
            .sum()
            .reset_index()
        )

        # Material code conversion
        sap_pivot["Mat.CO"] = (
            sap_pivot["Mat.CO"]
            .astype(str)
            .str[:7]
        )

        sap_pivot["Mat.CO"] = (
            pd.to_numeric(
                sap_pivot["Mat.CO"],
                errors="coerce"
            )
            .fillna(0)
            .astype(int)
        )

        # Product Master lookup
        lookup = self.product_master[
            ["Material", "sumif"]
        ]

        sap_pivot = sap_pivot.merge(
            lookup,
            left_on="Mat.CO",
            right_on="Material",
            how="left"
        )

        sap_pivot.rename(
            columns={"sumif": "Carl WT"},
            inplace=True
        )

        sap_pivot.drop(
            columns=["Material"],
            inplace=True
        )

        # WT * Q
        sap_pivot["WT*Q"] = (
            sap_pivot["Mat Qty"]
            * sap_pivot["Carl WT"]
        )

        # Sort
        sap_pivot = sap_pivot.sort_values(
            by="LR No",
            ascending=True
        )

        # Unique LR Number
        sap_pivot["U LR NO."] = sap_pivot["LR No"].where(
            sap_pivot["LR No"]
            != sap_pivot["LR No"].shift(-1),
            ""
        )

        # Total LR Weight
        lr_total = sap_pivot.groupby(
            "LR No"
        )["WT*Q"].sum()

        sap_pivot["total LR WT"] = (
            sap_pivot["U LR NO."]
            .map(lr_total)
            .fillna("")
        )

        self.logger.info("SAP processing completed")

        return sap_pivot
