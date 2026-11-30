
import numpy as np
import pandas as pd


class DelhiveryRateMatrix:

    ZONES = [
        "North One",
        "North Two",
        "East",
        "NE (North East)",
        "West One",
        "West Two",
        "South One",
        "South Two",
        "Central"
    ]

    MATRIX_DATA = [
        [6.24, 6.46, 11.51, 18.4, 9.73, 11.14, 12.0, 17.41, 9.73],
        [6.61, 6.35, 12.99, 19.8, 10.8, 11.11, 15.63, 19.41, 11.28],
        [10.8, 10.8, 6.7, 14.97, 10.8, 10.8, 11.53, 10.83, 9.73],
        [10.8, 10.8, 9.73, 8.36, 10.8, 10.8, 10.85, 18.46, 10.8],
        [9.73, 10.8, 13.88, 19.2, 8.3, 6.88, 11.57, 15.42, 10.47],
        [11.24, 12.31, 11.0, 19.96, 6.85, 6.24, 10.03, 11.95, 9.73],
        [10.8, 11.09, 10.4, 16.88, 10.8, 9.73, 6.28, 9.73, 9.73],
        [10.8, 12.32, 11.36, 18.0, 10.8, 10.8, 6.24, 8.3, 10.3],
        [9.73, 10.8, 12.33, 17.5, 6.24, 9.73, 11.17, 13.48, 6.78]
    ]

    def __init__(self):

        self.matrix = pd.DataFrame(
            self.MATRIX_DATA,
            index=self.ZONES,
            columns=self.ZONES
        )

    def process(self, df):

        df = df.copy()

        origin = df["Org"].astype("string").str.strip()
        destination = df["Destn"].astype("string").str.strip()

        row_idx = self.matrix.index.get_indexer(origin)
        col_idx = self.matrix.columns.get_indexer(destination)

        valid = (row_idx != -1) & (col_idx != -1)

        df["Cont Rate"] = np.nan

        df.loc[valid, "Cont Rate"] = (
            self.matrix.values[
                row_idx[valid],
                col_idx[valid]
            ]
        )

        # Surcharge
        df["Surcharge"] = 0.0

        is_jk_hp = df["Destination"].isin([
            "Jammu & Kashmir",
            "Himachal Pradesh"
        ])

        is_ne = df["Destn"].eq("NE (North East)")

        not_guwahati = ~df[
            "Destination Center"
        ].astype(str).str.contains(
            "Guwahati",
            case=False,
            na=False
        )

        surcharge_mask = (
            (is_jk_hp | is_ne) & not_guwahati
        )

        df.loc[surcharge_mask, "Surcharge"] = -2.0

        # Rate Difference
        if "Rate" in df.columns:

            base_rate = pd.to_numeric(
                df["Rate"],
                errors="coerce"
            )

            df["Rate difference"] = (
                base_rate
                + df["Surcharge"]
                - df["Cont Rate"]
            )

        return df
