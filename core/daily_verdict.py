"""
core/daily_verdict.py
DailyVerdictEngine class — per-class bunk/attend verdict for a given day.

Demonstrates: OOP (composition — uses AttendanceAnalyzer + TimetableParser).
"""

from utils.subject_map import SUBJECT_MAP


class DailyVerdictEngine:
    """Generates per-class bunk/attend verdicts for a given day."""

    THRESHOLD = 75.0

    def __init__(self, analyzer, timetable):
        """
        Parameters
        ----------
        analyzer  : AttendanceAnalyzer  (already compute_summary()'d)
        timetable : TimetableParser     (already load()'d)
        """
        self.analyzer = analyzer
        self.timetable = timetable

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def get_verdict_for_day(self, day: str) -> list[dict]:
        """
        Returns list of dicts:
        { subject, time, code, verdict: 'Attend' | 'Can Skip', reason }

        Parameters
        ----------
        day : str   e.g. 'Mon', 'Tue', …
        """
        classes = self.timetable.get_classes_for_day(day)
        verdicts = []
        bunk_counter: dict[str, int] = {}

        for cls in classes:
            code = cls["code"]
            time = cls.get("time", "")
            subject = SUBJECT_MAP.get_name(code)

            bunk_counter[code] = bunk_counter.get(code, 0) + 1

            # Find attendance data
            summary = self.analyzer.summary
            if summary is None:
                summary = self.analyzer.compute_summary()

            row = summary[summary["code"] == code]
            if row.empty:
                verdicts.append({
                    "subject": subject,
                    "time": time,
                    "code": code,
                    "verdict": "Attend",
                    "reason": "No attendance data — safe to attend."
                })
                continue

            attended  = int(row.iloc[0]["attended"])
            conducted = int(row.iloc[0]["conducted"])
            bunked_so_far = bunk_counter[code]

            # Simulate: what if we bunk this class?
            projected_total   = conducted + bunked_so_far
            projected_percent = (
                round((attended / projected_total) * 100, 2)
                if projected_total > 0 else 0.0
            )

            if projected_percent >= 80:
                verdict = "Can Skip"
                reason  = f"Attendance drops to {projected_percent}% — still safe."
            elif projected_percent >= self.THRESHOLD:
                verdict = "Risky"
                reason  = f"Caution: skipping drops you to {projected_percent}%."
            else:
                verdict = "Attend"
                reason  = f"Must attend! Skipping drops you to {projected_percent}%."

            verdicts.append({
                "subject": subject,
                "time": time,
                "code": code,
                "verdict": verdict,
                "reason": reason,
            })

        return verdicts
