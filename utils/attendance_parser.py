"""
utils/attendance_parser.py
AttendanceParser class — parses raw PDF text or an XLSX DataFrame
into a clean attendance DataFrame.

Demonstrates: OOP (class, private helpers), File Handling, Pandas.
"""

import re
import pandas as pd
from utils.subject_map import SUBJECT_MAP


class AttendanceParser:
    """
    Parses raw attendance data (PDF text string or XLSX DataFrame)
    into a structured Pandas DataFrame.
    """

    # Columns in the output DataFrame
    OUTPUT_COLUMNS = ["code", "total", "attended", "percent"]

    # Regex: course code format  25XYZ-NNN
    _CODE_PATTERN = re.compile(r"(25[A-Z]{3}-\d+)")

    def __init__(self, raw_data):
        """
        Parameters
        ----------
        raw_data : str | pd.DataFrame
            Either the raw text extracted from a PDF
            or a DataFrame read directly from an XLSX file.
        """
        self.raw_data = raw_data
        self.parsed_df: pd.DataFrame | None = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def parse(self) -> pd.DataFrame:
        """Main parsing method. Returns clean attendance DataFrame."""
        if isinstance(self.raw_data, pd.DataFrame):
            self.parsed_df = self._parse_from_excel(self.raw_data)
        elif isinstance(self.raw_data, str):
            rows = self._extract_subject_rows()
            self.parsed_df = pd.DataFrame(rows, columns=self.OUTPUT_COLUMNS)
        else:
            raise TypeError(f"Unsupported raw_data type: {type(self.raw_data)}")

        return self.parsed_df

    def get_subject_list(self) -> list:
        """Return list of subject names from the parsed DataFrame."""
        if self.parsed_df is None:
            raise RuntimeError("Call parse() before get_subject_list().")
        return [SUBJECT_MAP.get_name(code) for code in self.parsed_df["code"].tolist()]

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _extract_subject_rows(self) -> list:
        """
        Extract per-subject rows from raw PDF text.
        Each row is (code, total, attended, percent).
        """
        rows = []
        for line in self.raw_data.split("\n"):
            code_match = self._CODE_PATTERN.search(line)
            numbers = re.findall(r"\d+\.\d+|\d+", line)

            # Need at least 3 numbers: delivered, attended, percent
            if not code_match or len(numbers) < 3:
                continue

            code = code_match.group(1)
            total = int(numbers[-3])
            attended = int(numbers[-2])
            percent = round((attended / total * 100), 2) if total > 0 else 0.0

            rows.append([code, total, attended, percent])

        return rows

    def _parse_from_excel(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Parse attendance from an XLSX DataFrame.
        Expected columns: Course Code, Eligible Delivered,
                          Eligible Attended, Eligible Percentage.
        """
        required = ["Course Code", "Eligible Delivered",
                    "Eligible Attended", "Eligible Percentage"]

        # Flexible fallback: if standard columns missing, try positional
        if all(col in df.columns for col in required):
            out = df[required].copy()
            out.columns = self.OUTPUT_COLUMNS
        else:
            # Best-effort: take first 4 columns
            out = df.iloc[:, :4].copy()
            out.columns = self.OUTPUT_COLUMNS

        # Ensure numeric types
        out["total"] = pd.to_numeric(out["total"], errors="coerce").fillna(0).astype(int)
        out["attended"] = pd.to_numeric(out["attended"], errors="coerce").fillna(0).astype(int)
        out["percent"] = out.apply(
            lambda r: round((r["attended"] / r["total"]) * 100, 2) if r["total"] > 0 else 0.0,
            axis=1
        )
        # Keep only rows with a valid course code
        out = out[out["code"].astype(str).str.match(r"25[A-Z]{3}-\d+")]
        return out.reset_index(drop=True)
