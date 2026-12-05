import pandas as pd 
import numpy as np 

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
