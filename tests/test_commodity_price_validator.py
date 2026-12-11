import unittest
import tempfile
import csv
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

from src import commodity_price_validator as validator


class TestCommodityPriceValidator(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_file = Path(self.temp_dir.name) / "prices.csv"

        self.columns = validator.REQUIRED_COLUMNS

        self.valid_record = {
            "COMMODITY": "Rice",
            "MARKET": "Tirupati",
            "PRICE_PER_KG": "42.50",
            "CURRENCY": "INR",
            "UNIT": "KG",
            "PRICE_DATE": "2026-11-12",
            "DATA_SOURCE": "SAMPLE"
        }

    def run_validator(self, records, columns=None):
        columns = columns or self.columns

        with open(self.csv_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            writer.writerows(records)

        output = StringIO()

        with patch.object(validator, "FILE_PATH", str(self.csv_file)):
            with redirect_stdout(output):
                validator.validate_commodity_prices()

        return output.getvalue()

    def test_valid_record(self):
        output = self.run_validator([self.valid_record])
        self.assertIn("Valid records: 1", output)
        self.assertIn("Invalid records: 0", output)

    def test_negative_price(self):
        record = self.valid_record.copy()
        record["PRICE_PER_KG"] = "-10"
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_zero_price(self):
        record = self.valid_record.copy()
        record["PRICE_PER_KG"] = "0"
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_invalid_price(self):
        record = self.valid_record.copy()
        record["PRICE_PER_KG"] = "abc"
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_invalid_date(self):
        record = self.valid_record.copy()
        record["PRICE_DATE"] = "12-11-2026"
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_empty_field(self):
        record = self.valid_record.copy()
        record["MARKET"] = ""
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_missing_value(self):
        record = self.valid_record.copy()
        del record["DATA_SOURCE"]
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_nan_price(self):
        record = self.valid_record.copy()
        record["PRICE_PER_KG"] = "NaN"
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_infinity_price(self):
        record = self.valid_record.copy()
        record["PRICE_PER_KG"] = "Infinity"
        output = self.run_validator([record])
        self.assertIn("Invalid records: 1", output)

    def test_missing_required_column(self):
        columns = self.columns[:-1]
        record = {
            key: value for key, value in self.valid_record.items()
            if key in columns
        }
        output = self.run_validator([record], columns)
        self.assertIn("Required columns are missing", output)

    def tearDown(self):
        self.temp_dir.cleanup()


if __name__ == "__main__":
    unittest.main()
