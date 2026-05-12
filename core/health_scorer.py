"""
core/health_scorer.py
HealthScorer class — computes overall attendance health (0–100).

Demonstrates: OOP, NumPy (np.average with weights), Pandas.
"""

import numpy as np
import pandas as pd


class HealthScorer:
    """Computes overall attendance health score (0–100)."""

    def __init__(self, summary_df: pd.DataFrame):
        """
        Parameters
        ----------
        summary_df : pd.DataFrame
            Must have 'percentage' and 'conducted' columns.
        """
        self.df = summary_df.copy()

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def compute_score(self) -> float:
        """
        Weighted average using np.average().
        Weight = number of classes conducted per subject.
        Returns score between 0 and 100.
        """
        active = self.df[self.df["conducted"] > 0]
        if active.empty:
            return 100.0

        percentages = active["percentage"].to_numpy()

        # Simple average of subject percentages
        raw_score = float(np.average(percentages))
        return round(min(100.0, max(0.0, raw_score)), 2)

    def get_label(self, score: float) -> str:
        """Returns 'Healthy', 'At Risk', or 'Critical'."""
        if score >= 80:
            return "Healthy"
        if score >= 65:
            return "At Risk"
        return "Critical"

    def get_color_class(self, score: float) -> str:
        """Returns CSS class name for the score band."""
        if score >= 80:
            return "status-safe"
        if score >= 65:
            return "status-warn"
        return "status-crit"

    def __repr__(self):
        return f"HealthScorer(subjects={len(self.df)})"
