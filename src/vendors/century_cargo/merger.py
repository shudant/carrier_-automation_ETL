import pandas as pd
from src.utils.logger import ETLLogger


class CenturyCargoMerger:
    """Enrich Century Cargo vendor rows from the uploaded SAP workbook (no SQL)."""

    SAP_COLUMNS = [
        "LR No", "Inv.Doc.no.", "Sold Name", "Ship Name", "Ship City",
        "Comp co", "SAL_STK_MAT", "Cost Center",
    ]
    OUTPUT_SAP_COLUMNS = [
        "Inv.Doc.no.", "Sold Name", "Ship Name", "Ship City",
        "Comp co", "SAL_STK_MAT", "Cost Center",
    ]

    def __init__(self):
        self.logger = ETLLogger.get_logger(__name__)

    @staticmethod
    def _normalise_key(series):
        values = series.astype("string").str.strip()
        values = values.replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "<NA>": pd.NA})
        return values.str.replace(r"\.0$", "", regex=True)

    @staticmethod
    def _lookup_table(df, key_col, value_cols):
        value_cols = [c for c in value_cols if c != key_col]
        work = df[[key_col] + value_cols].copy()
        work[key_col] = CenturyCargoMerger._normalise_key(work[key_col])
        work = work.dropna(subset=[key_col])
        if work.empty:
            return work
        def first_nonblank(values):
            selected = values[values.notna() & values.astype(str).str.strip().ne("")]
            return selected.iloc[0] if not selected.empty else pd.NA
        if value_cols:
            return work.groupby(key_col, as_index=False, sort=False)[value_cols].agg(first_nonblank)
        return work[[key_col]].drop_duplicates(key_col)

    def merge(self, sap_df, vendor_df):
        self.logger.info("Merging Century Cargo data with uploaded SAP data")
        sap = sap_df.copy()
        vendor = vendor_df.copy()
        sap.columns = [str(c).strip() for c in sap.columns]
        missing_sap = [c for c in self.SAP_COLUMNS if c not in sap.columns]
        if missing_sap:
            raise ValueError("Uploaded SAP Excel file is missing columns required by Century Cargo: " + ", ".join(missing_sap))
        missing_vendor = [c for c in ["LR", "CARL Inv"] if c not in vendor.columns]
        if missing_vendor:
            raise ValueError(f"Century Cargo vendor data is missing matching column(s): {missing_vendor}")

        lr_lookup = self._lookup_table(sap, "LR No", self.OUTPUT_SAP_COLUMNS)
        invoice_lookup = self._lookup_table(sap, "Inv.Doc.no.", self.OUTPUT_SAP_COLUMNS)
        lr_lookup = lr_lookup.rename(columns={c: f"__lr_{c}" for c in self.OUTPUT_SAP_COLUMNS})
        invoice_lookup = invoice_lookup.rename(columns={
            "Inv.Doc.no.": "__inv_Inv.Doc.no.",
            **{c: f"__inv_{c}" for c in self.OUTPUT_SAP_COLUMNS if c != "Inv.Doc.no."},
        })

        vendor["__lr_key"] = self._normalise_key(vendor["LR"])
        vendor["__invoice_key"] = self._normalise_key(vendor["CARL Inv"])
        result = vendor.merge(lr_lookup, left_on="__lr_key", right_on="LR No", how="left", sort=False)
        result = result.merge(invoice_lookup, left_on="__invoice_key", right_on="__inv_Inv.Doc.no.", how="left", sort=False)

        for col in self.OUTPUT_SAP_COLUMNS:
            result[col] = result[f"__lr_{col}"].combine_first(result[f"__inv_{col}"])

        # Keep the source script's layout: SAP lookup columns follow the derived LR column.
        internal_cols = [c for c in result.columns if c.startswith("__") or c == "LR No"]
        visible_cols = [c for c in result.columns if c not in internal_cols and c not in self.OUTPUT_SAP_COLUMNS]
        if "LR" in visible_cols:
            insert_at = visible_cols.index("LR") + 1
        else:
            insert_at = len(visible_cols)
        ordered = visible_cols[:insert_at] + self.OUTPUT_SAP_COLUMNS + visible_cols[insert_at:]
        result = result[ordered].copy()
        self.logger.info("Century Cargo merge completed. Total rows: %s", len(result))
        return result
