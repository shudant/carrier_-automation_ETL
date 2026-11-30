
import pandas as pd
import numpy as np


class DelhiveryODACheck:

    def __init__(self, oda_file):

        self.oda_file = oda_file

    def process(self, df):

        df = df.copy()

        oda_df = pd.read_excel(self.oda_file)

        oda_df.columns = oda_df.columns.astype(str).str.strip()

        oda_df["ident"] = (
            oda_df["ident"].astype(str).str.strip()
        )

        df["Destination Pin"] = (
            df["Destination Pin"].astype(str).str.strip()
        )

        oda_lookup = (
            oda_df.drop_duplicates("ident")
            .set_index("ident")["ALL"]
        )

        oda_flag = df["Destination Pin"].map(oda_lookup)

        df["Expected ODA"] = np.where(
            oda_flag.eq(True),
            1000,
            0
        )

        actual_oda = pd.to_numeric(
            df["Destination ODA"],
            errors="coerce"
        ).fillna(0)

        df["check ODA"] = np.where(
            actual_oda == df["Expected ODA"],
            "OK",
            "Excess"
        )

        # Waybill Check

        if (
            "Forward Freight (Frt + FSC)" in df.columns
            and "Waybill Charge" in df.columns
        ):

            freight = pd.to_numeric(
                df["Forward Freight (Frt + FSC)"],
                errors="coerce"
            )

            actual = pd.to_numeric(
                df["Waybill Charge"],
                errors="coerce"
            )

            expected = np.where(freight > 250, 100, 0)

            df["check Waybill Charge"] = np.where(
                actual == expected,
                "OK",
                "Excess"
            )

        # Handling Charge Check

        if (
            "Billed Weight" in df.columns
            and "Handling Charges (Heavy Shipment)" in df.columns
        ):

            weight = pd.to_numeric(
                df["Billed Weight"],
                errors="coerce"
            )

            handling = pd.to_numeric(
                df["Handling Charges (Heavy Shipment)"],
                errors="coerce"
            )

            valid = np.where(
                weight >= 400,
                handling <= weight * 2,
                handling == 0
            )

            df["check Handling Charges"] = np.where(
                valid,
                "OK",
                "Excess"
            )

        return df
