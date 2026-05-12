"""
core/calendar_manager.py
CalendarManager class — loads and queries the Saturday teaching days CSV.

Demonstrates: OOP, File Handling (CSVHandler), Pandas.
"""

import os
import pandas as pd
from utils.file_handler import CSVHandler


class CalendarManager:
    """Loads and queries the Saturday teaching days calendar."""

    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _CSV_PATH = os.path.join(_BASE_DIR, "data", "saturday_teaching_days.csv")

    # Semester calendar hard-coded (same as the original calendar_logic.py)
    HOLIDAYS = {
        "2026-01-14", "2026-01-26", "2026-03-04",
        "2026-03-20", "2026-03-27", "2026-04-14",
    }

    def __init__(self):
        self.special_days: pd.DataFrame | None = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def load(self) -> None:
        """Load saturday_teaching_days.csv into self.special_days."""
        handler = CSVHandler(self._CSV_PATH)
        df = handler.read()
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        self.special_days = df.dropna(subset=["Date"])

    def is_teaching_day(self, date: str) -> bool:
        """
        Return True if the given date (YYYY-MM-DD string) is a
        special Saturday teaching day.
        """
        self._ensure_loaded()
        target = pd.Timestamp(date)
        return bool((self.special_days["Date"] == target).any())

    def get_teaching_days_in_range(self, start: str, end: str) -> list:
        """
        Return list of special teaching dates (as strings) in the given range.
        """
        self._ensure_loaded()
        start_ts = pd.Timestamp(start)
        end_ts   = pd.Timestamp(end)
        mask = (
            (self.special_days["Date"] >= start_ts) &
            (self.special_days["Date"] <= end_ts)
        )
        return [
            d.strftime("%Y-%m-%d")
            for d in self.special_days[mask]["Date"].tolist()
        ]

    def is_holiday(self, date: str) -> bool:
        """Return True if date (YYYY-MM-DD) is a public holiday."""
        return date in self.HOLIDAYS

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _ensure_loaded(self):
        if self.special_days is None:
            self.load()
