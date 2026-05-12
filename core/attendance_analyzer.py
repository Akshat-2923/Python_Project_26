"""
core/attendance_analyzer.py
AttendanceAnalyzer class — main engine for computing per-subject stats.

Demonstrates: OOP, Pandas DataFrames, NumPy (np.round).
"""

import numpy as np
import pandas as pd
from utils.subject_map import SUBJECT_MAP
from core.budget_calculator import BudgetCalculator


class AttendanceAnalyzer:
    """Main analytical engine for attendance data."""

    THRESHOLD = 75.0

    def __init__(self, attendance_df: pd.DataFrame):
        """
        Parameters
        ----------
        attendance_df : pd.DataFrame
            Columns: code, total, attended, percent
        """
        self.df = attendance_df.copy()
        self.summary: pd.DataFrame | None = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def compute_summary(self) -> pd.DataFrame:
        """
        Returns DataFrame with columns:
        subject, code, conducted, attended, percentage,
        bunk_budget, recovery_classes, status
        """
        rows = []
        for _, row in self.df.iterrows():
            code = str(row["code"])
            conducted = int(row["total"])
            attended = int(row["attended"])

            calc = BudgetCalculator(conducted, attended, self.THRESHOLD)
            budget = calc.bunk_budget()
            recovery = calc.recovery_classes()

            # NumPy round for percentage (req #7)
            pct = np.round((attended / conducted * 100) if conducted > 0 else 0.0, 2)

            if conducted == 0:
                status = "Not Started"
            elif pct < self.THRESHOLD:
                status = "Below Threshold"
            else:
                status = "Safe"

            rows.append({
                "code": code,
                "subject": SUBJECT_MAP.get_name(code),
                "conducted": conducted,
                "attended": attended,
                "percentage": float(pct),
                "bunk_budget": int(budget),
                "recovery_classes": int(recovery),
                "status": status,
            })

        self.summary = pd.DataFrame(rows)
        return self.summary

    def get_subject_percentage(self, subject: str) -> float:
        """Return attendance % for a given subject name or code."""
        self._ensure_summary()
        row = self.summary[
            (self.summary["subject"] == subject) |
            (self.summary["code"] == subject)
        ]
        if row.empty:
            return 0.0
        return float(row.iloc[0]["percentage"])

    def is_below_threshold(self, subject: str,
                           threshold: float = 75.0) -> bool:
        """Return True if the subject's attendance is below threshold."""
        return self.get_subject_percentage(subject) < threshold

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _ensure_summary(self):
        if self.summary is None:
            self.compute_summary()
