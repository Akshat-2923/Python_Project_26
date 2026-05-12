"""
core/what_if_simulator.py
WhatIfSimulator class — simulates attendance outcome for N attend/bunk classes.

Demonstrates: OOP, NumPy, Matplotlib (base64 chart).
"""

import io
import base64
import math

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


class WhatIfSimulator:
    """Simulates attendance outcome for N more attend/bunk classes."""

    THRESHOLD = 75.0

    def __init__(self, conducted: int, attended: int):
        self.conducted = conducted
        self.attended = attended

    # ------------------------------------------------------------------
    # Simulation methods
    # ------------------------------------------------------------------

    def simulate_attend(self, n: int) -> float:
        """Returns projected % after attending n more classes."""
        if n < 0:
            raise ValueError("n must be non-negative.")
        new_conducted = self.conducted + n
        new_attended = self.attended + n
        if new_conducted == 0:
            return 0.0
        return round((new_attended / new_conducted) * 100, 2)

    def simulate_bunk(self, n: int) -> float:
        """Returns projected % after skipping n more classes."""
        if n < 0:
            raise ValueError("n must be non-negative.")
        new_conducted = self.conducted + n
        if new_conducted == 0:
            return 0.0
        return round((self.attended / new_conducted) * 100, 2)
        
    def simulate_mixed(self, attend_n: int, bunk_n: int) -> float:
        """Returns projected % after attending attend_n and skipping bunk_n more classes."""
        if attend_n < 0 or bunk_n < 0:
            raise ValueError("attend_n and bunk_n must be non-negative.")
        new_conducted = self.conducted + attend_n + bunk_n
        new_attended = self.attended + attend_n
        if new_conducted == 0:
            return 0.0
        return round((new_attended / new_conducted) * 100, 2)

    def recovery_needed(self, current_pct: float) -> int:
        """Calculate classes needed to reach threshold from current %."""
        if current_pct >= self.THRESHOLD:
            return 0
        # Correct math: ceil((0.75 * conducted - attended) / 0.25)
        conducted_after = self.conducted  # approximate from current state
        raw = math.ceil(
            (self._t_frac * conducted_after - self.attended) / (1 - self._t_frac)
        )
        return max(0, raw)

    # ------------------------------------------------------------------
    # Chart
    # ------------------------------------------------------------------

    def plot_simulation(self, n_range: int = 20) -> str:
        """
        Plots attend-more vs bunk-more curves for 1..n_range.
        Returns base64 PNG string.
        """
        ns = np.arange(1, n_range + 1)

        attend_curve = np.array([self.simulate_attend(int(n)) for n in ns])
        bunk_curve   = np.array([self.simulate_bunk(int(n)) for n in ns])

        fig, ax = plt.subplots(figsize=(9, 5))
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#151d30")

        ax.plot(ns, attend_curve, color="#22c55e", linewidth=2.5,
                label="If You Attend N More", marker="o", markersize=4)
        ax.plot(ns, bunk_curve,   color="#ef4444", linewidth=2.5,
                label="If You Bunk N More",   marker="o", markersize=4)

        ax.axhline(y=self.THRESHOLD, color="#facc15", linewidth=1.5,
                   linestyle="--", label="75% Threshold")

        ax.set_xlabel("N (number of classes)", color="#94a3b8")
        ax.set_ylabel("Resulting Attendance %", color="#94a3b8")
        ax.set_title("What-If Attendance Simulator", color="#f8fafc",
                     fontsize=14, fontweight="bold")
        ax.legend(facecolor="#1e293b", edgecolor="none", labelcolor="#e2e8f0")
        ax.grid(True, color="#1e293b", linestyle="--", linewidth=0.5)
        ax.tick_params(colors="#94a3b8")
        for spine in ax.spines.values():
            spine.set_edgecolor("#334155")

        buf = io.BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
        buf.seek(0)
        img_b64 = base64.b64encode(buf.read()).decode("utf-8")
        plt.close(fig)
        return img_b64

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    @property
    def _t_frac(self) -> float:
        return self.THRESHOLD / 100.0
