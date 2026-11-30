
class DestinationMapper:

    ZONE_LOOKUP = {
        "Delhi": "North One",
        "Uttar Pradesh": "North One",
        "Haryana": "North One",
        "Rajasthan": "North One",
        "Chandigarh": "North Two",
        "Punjab": "North Two",
        "Himachal Pradesh": "North Two",
        "Uttarakhand": "North Two",
        "Jammu & Kashmir": "North Two",
        "Ladakh": "North Two",
        "West Bengal": "East",
        "Orissa": "East",
        "Bihar": "East",
        "Jharkhand": "East",
        "Assam": "NE (North East)",
        "Meghalaya": "NE (North East)",
        "Tripura": "NE (North East)",
        "Arunachal Pradesh": "NE (North East)",
        "Mizoram": "NE (North East)",
        "Manipur": "NE (North East)",
        "Nagaland": "NE (North East)",
        "Sikkim": "NE (North East)",
        "Gujarat": "West One",
        "Daman & Diu": "West One",
        "Dadra & Nagar Haveli": "West One",
        "Maharashtra": "West Two",
        "Goa": "West Two",
        "Andhra Pradesh": "South One",
        "Telangana": "South One",
        "Karnataka": "South One",
        "Tamil Nadu": "South One",
        "Puducherry": "South One",
        "Kerala": "South Two",
        "Madhya Pradesh": "Central",
        "Chhattisgarh": "Central"
    }

    @staticmethod
    def extract_state(series):

        return (
            series.astype("string")
            .str.extract(r"\(([^)]*)\)", expand=False)
            .str.strip()
        )

    def process(self, df):

        df = df.copy()

        # Origin
        if "Origin Center" in df.columns:

            origin = self.extract_state(
                df["Origin Center"]
            )

            idx = df.columns.get_loc("Origin Center") + 1

            df.insert(idx, "Origin", origin)

            df.insert(
                idx + 1,
                "Org",
                origin.map(self.ZONE_LOOKUP)
            )

        # Destination
        if "Destination Center" in df.columns:

            destination = self.extract_state(
                df["Destination Center"]
            )

            idx = df.columns.get_loc(
                "Destination Center"
            ) + 1

            df.insert(idx, "Destination", destination)

            df.insert(
                idx + 1,
                "Destn",
                destination.map(self.ZONE_LOOKUP)
            )

        return df
