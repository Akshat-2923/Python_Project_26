"""
utils/timetable_parser.py
TimetableParser class — loads and queries the weekly timetable
for Group A or Group B from XLSX files.

Demonstrates: OOP (class, encapsulation), File Handling (ExcelHandler),
              Pandas DataFrames.
"""

import os
import re
import pandas as pd
from utils.file_handler import ExcelHandler


class TimetableParser:
    """Loads and queries the weekly timetable for a group."""

    DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    _CODE_PATTERN = re.compile(r"(25[A-Z]{3}-\d+)")

    # Paths relative to project root safely resolved via __file__
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _TIMETABLE_PATHS = {
        "A": os.path.join(_BASE_DIR, "data", "timetable_group_A.xlsx"),
        "B": os.path.join(_BASE_DIR, "data", "timetable_group_B.xlsx"),
    }

    def __init__(self, group: str):
        """
        Parameters
        ----------
        group : str
            Either 'A' or 'B'.
        """
        self.group = group.upper()
        self.timetable_df: pd.DataFrame | None = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def load(self) -> None:
        """Load timetable from the appropriate Excel file into self.timetable_df."""
        path = self._TIMETABLE_PATHS.get(self.group)
        if path is None:
            raise ValueError(f"Unknown group '{self.group}'. Expected 'A' or 'B'.")

        handler = ExcelHandler(path)
        raw_df = handler.read()
        self.timetable_df = self._build_schedule(raw_df)

    def get_classes_for_day(self, day: str) -> list:
        """
        Return list of dicts {time, code} scheduled for a given weekday abbreviation.
        e.g. day='Mon' → [{'time': '9:00 AM', 'code': '25CSH-114'}, ...]
        """
        self._ensure_loaded()
        day_cap = day.strip().capitalize()[:3]
        rows = self.timetable_df[
            self.timetable_df["day"].str.lower() == day_cap.lower()
        ]
        return rows[["time", "code"]].to_dict(orient="records")

    def get_weekly_schedule(self) -> dict:
        """Return full week schedule as {day: [subjects]} dict."""
        self._ensure_loaded()
        schedule = {}
        for day in self.DAYS:
            day_lower = day.lower()
            rows = self.timetable_df[
                self.timetable_df["day"].str.lower() == day_lower
            ]
            schedule[day] = rows["code"].tolist()
        return schedule

    def as_dataframe(self) -> pd.DataFrame:
        """Return the raw schedule DataFrame (day, time, code)."""
        self._ensure_loaded()
        return self.timetable_df.copy()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _ensure_loaded(self):
        if self.timetable_df is None:
            raise RuntimeError("Call load() before querying the timetable.")

    def _extract_code(self, cell) -> str | None:
        """Extract course code like 25CSH-114 from an Excel cell value."""
        if pd.isna(cell):
            return None
        match = self._CODE_PATTERN.match(str(cell))
        return match.group(1) if match else None

    def _build_schedule(self, raw_df: pd.DataFrame) -> pd.DataFrame:
        """Convert wide-format raw Excel into long-format (day, time, code)."""
        rows = []
        for _, row in raw_df.iterrows():
            for day in self.DAYS:
                code = self._extract_code(row.get(day))
                if code:
                    rows.append({
                        "day": day,
                        "time": str(row.get("Timing", "")),
                        "code": code
                    })
        return pd.DataFrame(rows)
