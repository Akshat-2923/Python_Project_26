"""
utils/file_handler.py
File Handling layer — demonstrates:
  - OOP: abstract base class + inheritance + encapsulation
  - File Handling: PDF, XLSX, CSV readers
"""

import os
import re
import pdfplumber
import pandas as pd


class FileHandler:
    """Abstract base class for all file readers."""

    def __init__(self, filepath: str):
        self.filepath = filepath

    def read(self):
        raise NotImplementedError("Subclasses must implement read()")

    def validate(self) -> bool:
        """Check if file exists and has a valid extension."""
        return os.path.isfile(self.filepath)

    def __repr__(self):
        return f"{self.__class__.__name__}(filepath='{self.filepath}')"


class PDFHandler(FileHandler):
    """Reads attendance PDF using pdfplumber."""

    VALID_EXTENSION = ".pdf"

    def validate(self) -> bool:
        return super().validate() and self.filepath.lower().endswith(self.VALID_EXTENSION)

    def read(self) -> str:
        """Returns extracted raw text from all PDF pages."""
        if not self.validate():
            raise FileNotFoundError(f"PDF not found or invalid: {self.filepath}")

        text_parts = []
        with pdfplumber.open(self.filepath) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        return "\n".join(text_parts)


class ExcelHandler(FileHandler):
    """Reads timetable or attendance XLSX files using openpyxl/pandas."""

    VALID_EXTENSION = ".xlsx"

    def validate(self) -> bool:
        return super().validate() and self.filepath.lower().endswith(self.VALID_EXTENSION)

    def read(self) -> pd.DataFrame:
        """Returns DataFrame from Excel file."""
        if not self.validate():
            raise FileNotFoundError(f"Excel file not found or invalid: {self.filepath}")
        return pd.read_excel(self.filepath, engine="openpyxl")


class CSVHandler(FileHandler):
    """Reads calendar or data CSV files."""

    VALID_EXTENSION = ".csv"

    def validate(self) -> bool:
        return super().validate() and self.filepath.lower().endswith(self.VALID_EXTENSION)

    def read(self) -> pd.DataFrame:
        """Returns DataFrame from CSV file."""
        if not self.validate():
            raise FileNotFoundError(f"CSV file not found or invalid: {self.filepath}")
        return pd.read_csv(self.filepath)
