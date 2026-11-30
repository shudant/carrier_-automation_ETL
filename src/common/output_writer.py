
from datetime import datetime
from pathlib import Path

from src.utils.logger import ETLLogger


class OutputWriter:

    def __init__(self, output_folder):

        self.output_folder = Path(output_folder)

        self.logger = ETLLogger.get_logger(__name__)

    def save(self, df):

        self.output_folder.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        output_file = (
            self.output_folder
            / f"{timestamp}_output.xlsx"
        )

        df.to_excel(
            output_file,
            index=False
        )

        self.logger.info(
            "Output saved: %s",
            output_file
        )

        return output_file
