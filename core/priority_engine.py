"""
core/priority_engine.py
PriorityEngine class — classifies subjects into priority tiers.

Demonstrates: OOP, Pandas DataFrames, control flow.
"""

import pandas as pd


class PriorityEngine:
    """Classifies subjects into priority tiers."""

    CRITICAL = "Critical"
    WATCH = "Watch"
    SAFE = "Safe"
    NOT_STARTED = "Not Started"

    def __init__(self, summary_df: pd.DataFrame):
        """
        Parameters
        ----------
        summary_df : pd.DataFrame
            Output of AttendanceAnalyzer.compute_summary()
            Must have: conducted, percentage, bunk_budget, recovery_classes
        """
        self.df = summary_df.copy()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def classify_all(self) -> pd.DataFrame:
        """Add a 'priority' column to the summary DataFrame and return it."""
        self.df["priority"] = self.df.apply(self._classify_subject, axis=1)
        return self.df

    def get_critical_subjects(self) -> pd.DataFrame:
        """Return rows where priority == Critical."""
        if "priority" not in self.df.columns:
            self.classify_all()
        return self.df[self.df["priority"] == self.CRITICAL].copy()

    def get_safe_subjects(self) -> pd.DataFrame:
        """Return rows where priority == Safe."""
        if "priority" not in self.df.columns:
            self.classify_all()
        return self.df[self.df["priority"] == self.SAFE].copy()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _classify_subject(self, row) -> str:
        """
        Classification rules:
        - conducted == 0                   → Not Started
        - percentage < 65 OR
          recovery_classes >= 6           → Critical
        - bunk_budget <= 1                → Watch
        - percentage >= 80 AND
          bunk_budget >= 3               → Safe
        - else                            → Watch
        """
        conducted = int(row.get("conducted", 0))
        percentage = float(row.get("percentage", 0.0))
        recovery = int(row.get("recovery_classes", 0))
        budget = int(row.get("bunk_budget", 0))

        if conducted == 0:
            return self.NOT_STARTED
        if percentage < 65 or recovery >= 6:
            return self.CRITICAL
        if budget <= 1:
            return self.WATCH
        if percentage >= 80 and budget >= 3:
            return self.SAFE
        return self.WATCH
