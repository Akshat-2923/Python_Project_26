"""
core/forecast_engine.py
ForecastEngine class — generates attendance forecast trajectories.

Demonstrates: OOP, NumPy arrays (np.arange, np.where, vectorised ops),
              Matplotlib charts returned as base64 PNG.
"""

import io
import base64

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


class ForecastEngine:
    """Generates attendance forecast trajectories using NumPy arrays."""

    THRESHOLD = 75.0

    def __init__(self, conducted: int, attended: int, future_classes: int = 30):
        self.conducted = conducted
        self.attended = attended
        self.future_classes = future_classes

    # ------------------------------------------------------------------
    # Trajectory methods (all return np.ndarray)
    # ------------------------------------------------------------------

    def attend_all_trajectory(self) -> np.ndarray:
        """
        Returns array of attendance % if all future classes are attended.
        Uses np.arange and vectorised operations (req #3).
        """
        # Steps: 1, 2, 3, …, future_classes
        steps = np.arange(1, self.future_classes + 1)
        new_attended = self.attended + steps      # attend each class
        new_conducted = self.conducted + steps
        return np.round((new_attended / new_conducted) * 100, 2)

    def bunk_all_trajectory(self) -> np.ndarray:
        """
        Returns array of attendance % if all future classes are skipped.
        Uses np.arange.
        """
        steps = np.arange(1, self.future_classes + 1)
        new_conducted = self.conducted + steps    # only conducted increases
        return np.round((self.attended / new_conducted) * 100, 2)

    def strategic_trajectory(self) -> np.ndarray:
        """
        Attend just enough to stay at 75% each step.
        Uses np.where to decide attend or skip (req #4).
        """
        percentages = np.zeros(self.future_classes)
        curr_attended = float(self.attended)
        curr_conducted = float(self.conducted)

        for i in range(self.future_classes):
            curr_conducted += 1
            # np.where: attend if currently below threshold, else skip
            attend = np.where(
                (curr_attended / curr_conducted) * 100 < self.THRESHOLD,
                1.0, 0.0
            )
            curr_attended += float(attend)
            percentages[i] = np.round((curr_attended / curr_conducted) * 100, 2)

        return percentages

    # ------------------------------------------------------------------
    # Chart
    # ------------------------------------------------------------------

    def plot(self) -> str:
        """
        Plots all 3 trajectories as a Matplotlib line chart.
        Returns base64 PNG string.
        """
        steps = np.arange(1, self.future_classes + 1)

        attend_traj = self.attend_all_trajectory()
        bunk_traj = self.bunk_all_trajectory()
        strategic_traj = self.strategic_trajectory()

        fig, ax = plt.subplots(figsize=(9, 5))
        fig.patch.set_facecolor("#0f172a")
        ax.set_facecolor("#151d30")

        ax.plot(steps, attend_traj,   color="#22c55e", linewidth=2.5,
                label="Attend All", marker="o", markersize=3)
        ax.plot(steps, bunk_traj,     color="#ef4444", linewidth=2.5,
                label="Bunk All",   marker="o", markersize=3)
        ax.plot(steps, strategic_traj, color="#f97316", linewidth=2.5,
                label="Strategic",  marker="o", markersize=3)

        # Threshold line
        ax.axhline(y=self.THRESHOLD, color="#facc15", linewidth=1.5,
                   linestyle="--", label="75% Threshold")

        ax.set_xlabel("Future Classes", color="#94a3b8")
        ax.set_ylabel("Attendance %", color="#94a3b8")
        ax.set_title("Attendance Forecast", color="#f8fafc", fontsize=14, fontweight="bold")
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

    def get_projection_table(self) -> list[dict]:
        """Return projected % at 10, 20, 30-class marks for all 3 trajectories."""
        attend = self.attend_all_trajectory()
        bunk = self.bunk_all_trajectory()
        strat = self.strategic_trajectory()

        marks = [10, 20, 30]
        rows = []
        for m in marks:
            idx = min(m - 1, len(attend) - 1)
            rows.append({
                "classes": m,
                "attend_all": float(attend[idx]),
                "bunk_all": float(bunk[idx]),
                "strategic": float(strat[idx]),
            })
        return rows
