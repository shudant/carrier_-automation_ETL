import numpy as np
import pandas as pd


class DelhiveryTATMatrix:
    """
    Calculates TAT using the All India Zone TAT Matrix.

    Rows = Origin zone (Org)
    Columns = Destination zone (Destn)
    """

    ZONES = [
        "North One",
        "North Two",
        "East",
        "NE (North East)",
        "West One",
        "West Two",
        "South One",
        "South Two",
        "Central",
    ]

    # All India Zone TAT Matrix
    # Row order and column order both follow ZONES.
    DEFAULT_MATRIX_DATA = [
        [3, 4, 5, 6, 4, 5, 4, 5, 4],  # North One
        [4, 3, 5, 6, 4, 5, 4, 5, 3],  # North Two
        [4, 4, 3, 3, 5, 5, 5, 5, 4],  # East
        [5, 4, 3, 3, 5, 5, 5, 5, 4],  # NE (North East)
        [4, 4, 5, 4, 3, 3, 4, 3, 3],  # West One
        [4, 4, 5, 5, 3, 3, 4, 3, 3],  # West Two
        [5, 5, 6, 6, 4, 4, 3, 3, 3],  # South One
        [5, 5, 6, 6, 4, 4, 3, 3, 4],  # South Two
        [4, 4, 5, 5, 4, 4, 4, 4, 3],  # Central
    ]

    def __init__(self, matrix_data=None):
        if matrix_data is None:
            matrix_data = self.DEFAULT_MATRIX_DATA

        if len(matrix_data) != 9 or any(len(row) != 9 for row in matrix_data):
            raise ValueError("TAT matrix must contain 9 rows and 9 columns.")

        self.matrix = pd.DataFrame(
            matrix_data,
            index=self.ZONES,
            columns=self.ZONES,
        )

    @staticmethod
    def _clean_zone(series):
        """Trim zone names and standardize the North East label."""
        return (
            series.astype("string")
            .str.strip()
            .replace({"North East": "NE (North East)"})
            .fillna("")
        )

    def process(self, df):
        df = df.copy()

        required_columns = ["Org", "Destn"]
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            raise ValueError(
                "Missing required TAT column(s): " + ", ".join(missing_columns)
            )

        origin = self._clean_zone(df["Org"])
        destination = self._clean_zone(df["Destn"])

        row_idx = self.matrix.index.get_indexer(origin)
        col_idx = self.matrix.columns.get_indexer(destination)

        valid = (row_idx != -1) & (col_idx != -1)

        df["TAT"] = np.nan
        df.loc[valid, "TAT"] = self.matrix.to_numpy()[
            row_idx[valid],
            col_idx[valid],
        ]

        return df
