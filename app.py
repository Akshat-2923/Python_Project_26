"""
app.py — AttendWise Flask application.

Demonstrates: Flask (routing, sessions, file upload, flash messages),
              OOP classes, NumPy, Pandas, Matplotlib, File Handling.
"""

import io
import os
import base64
import math
from datetime import datetime, timedelta, date
from collections import defaultdict

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytz
from flask import (
    Flask, render_template, request,
    session, redirect, url_for,
    send_file, flash
)

# ── Core engines ─────────────────────────────────────────────────────
from core.attendance_analyzer import AttendanceAnalyzer
from core.budget_calculator   import BudgetCalculator
from core.priority_engine     import PriorityEngine
from core.health_scorer       import HealthScorer
from core.forecast_engine     import ForecastEngine
from core.what_if_simulator   import WhatIfSimulator
from core.daily_verdict       import DailyVerdictEngine
from core.calendar_manager    import CalendarManager

# ── Utils ─────────────────────────────────────────────────────────────
from utils.file_handler       import PDFHandler, ExcelHandler
from utils.attendance_parser  import AttendanceParser
from utils.timetable_parser   import TimetableParser
from utils.subject_map        import SUBJECT_MAP

# ─────────────────────────────────────────────────────────────────────
# App Configuration
# ─────────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = "attendwise_secret_key_2026"
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Semester calendar constants (mirrored from original calendar_logic.py)
HOLIDAYS = {
    "2026-01-14", "2026-01-26", "2026-03-04",
    "2026-03-20", "2026-03-27", "2026-04-14",
}
WORKING_SATURDAYS = {
    "2026-01-24": "Monday", "2026-01-31": "Wednesday",
    "2026-02-14": "Friday", "2026-02-28": "Wednesday",
    "2026-03-14": "Thursday", "2026-03-28": "Friday",
    "2026-04-11": "Test",    "2026-04-25": "Tuesday",
}
MID_SEM_DAYS = {
    "2026-02-17", "2026-02-18", "2026-02-19", "2026-02-20",
    "2026-03-23", "2026-03-24", "2026-03-25", "2026-03-26", "2026-03-28",
    "2026-04-08", "2026-04-09", "2026-04-10", "2026-04-11",
}

# ─────────────────────────────────────────────────────────────────────
# Helper functions
# ─────────────────────────────────────────────────────────────────────

def get_effective_day(d: date) -> str | None:
    """Return timetable day abbreviation or None for holidays/sundays."""
    ds = d.strftime("%Y-%m-%d")
    if ds in WORKING_SATURDAYS:
        mapped = WORKING_SATURDAYS[ds]
        return None if mapped == "Test" else mapped[:3].lower()
    if d.weekday() == 6:  # Sunday
        return None
    if ds in HOLIDAYS or ds in MID_SEM_DAYS:
        return None
    return d.strftime("%a").lower()


def _build_timetable_df(group: str) -> pd.DataFrame:
    """Load and parse the timetable for the given group."""
    parser = TimetableParser(group)
    parser.load()
    return parser.as_dataframe()


def _session_to_df() -> pd.DataFrame:
    """Deserialise attendance DataFrame stored in Flask session."""
    return pd.read_json(io.StringIO(session["attendance_json"]))


def _df_to_session(df: pd.DataFrame) -> None:
    """Serialise attendance DataFrame into Flask session as JSON."""
    session["attendance_json"] = df.to_json()


def _make_priority_chart(summary_with_priority: pd.DataFrame) -> str:
    """
    Generate a horizontal bar chart of subject vs attendance %.
    Bars colour-coded: Red (Critical < 65%), Orange (Watch), Green (Safe ≥ 80%).
    Returns base64 PNG string (req: priority bar chart + NumPy np.sum).
    """
    df = summary_with_priority.copy()
    subjects  = df["subject"].tolist()
    percents  = df["percentage"].to_numpy()   # numpy array
    priorities = df["priority"].tolist()

    # NumPy sum for count (req #6 partial usage)
    _critical_count = int(np.sum(np.array(priorities) == "Critical"))

    colors = []
    for p in priorities:
        if p == "Critical":
            colors.append("#ef4444")
        elif p == "Safe":
            colors.append("#22c55e")
        else:
            colors.append("#f97316")

    fig, ax = plt.subplots(figsize=(9, max(4, len(subjects) * 0.6)))
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#151d30")

    bars = ax.barh(subjects, percents, color=colors, height=0.6, edgecolor="none")

    # Threshold line
    ax.axvline(x=75, color="#facc15", linewidth=1.5,
               linestyle="--", label="75% Threshold")

    for bar, pct in zip(bars, percents):
        ax.text(
            bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
            f"{pct:.1f}%", va="center", ha="left",
            color="#e2e8f0", fontsize=9
        )

    ax.set_xlabel("Attendance %", color="#94a3b8")
    ax.set_title("Subject Priority Overview", color="#f8fafc",
                 fontsize=13, fontweight="bold")
    ax.legend(facecolor="#1e293b", edgecolor="none", labelcolor="#e2e8f0")
    ax.tick_params(colors="#94a3b8")
    ax.set_xlim(0, 115)
    for spine in ax.spines.values():
        spine.set_edgecolor("#334155")

    buf = io.BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return img_b64


def _make_skip_impact_chart(impact_rows: list[dict]) -> str:
    """
    Bar chart: current % vs after-skip % per subject.
    Returns base64 PNG.
    """
    subjects = [r["subject"][:20] for r in impact_rows]
    current  = np.array([r["current_pct"]  for r in impact_rows])
    after    = np.array([r["after_pct"]    for r in impact_rows])

    x = np.arange(len(subjects))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, max(4, len(subjects) * 0.7)))
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#151d30")

    ax.bar(x - width / 2, current, width, label="Current %",    color="#38bdf8", alpha=0.85)
    ax.bar(x + width / 2, after,   width, label="After Skip %", color="#f87171", alpha=0.85)

    ax.axhline(y=75, color="#facc15", linewidth=1.5, linestyle="--", label="75% Threshold")

    ax.set_xticks(x)
    ax.set_xticklabels(subjects, rotation=35, ha="right", color="#94a3b8", fontsize=8)
    ax.set_ylabel("Attendance %", color="#94a3b8")
    ax.set_title("Skip Impact Analysis", color="#f8fafc",
                 fontsize=13, fontweight="bold")
    ax.legend(facecolor="#1e293b", edgecolor="none", labelcolor="#e2e8f0")
    ax.tick_params(colors="#94a3b8")
    for spine in ax.spines.values():
        spine.set_edgecolor("#334155")

    buf = io.BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", facecolor=fig.get_facecolor())
    buf.seek(0)
    img_b64 = base64.b64encode(buf.read()).decode("utf-8")
    plt.close(fig)
    return img_b64


def _get_today() -> date:
    """Return effective today (next day after 4:35 PM cutoff)."""
    IST = pytz.timezone("Asia/Kolkata")
    now = datetime.now(IST)
    cutoff = now.replace(hour=16, minute=35, second=0, microsecond=0)
    return (now + timedelta(days=1)).date() if now >= cutoff else now.date()


def _require_session():
    """Return (att_df, group, timetable_df) or None if session is missing."""
    if "attendance_json" not in session or "group" not in session:
        return None
    att_df = _session_to_df()
    group  = session["group"]
    tt_df  = _build_timetable_df(group)
    return att_df, group, tt_df


# ─────────────────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────────────────

@app.route("/")
def setup():
    """GET / → file upload + group selection screen."""
    return render_template("setup.html")


@app.route("/upload", methods=["POST"])
def upload():
    """POST /upload → parse file, store in session, redirect to /home."""
    file = request.files.get("attendance_file")
    group = request.form.get("group", "A").upper()

    if not file or file.filename == "":
        flash("Please select an attendance file.", "error")
        return redirect(url_for("setup"))

    filename = file.filename.lower()
    tmp_path = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(tmp_path)

    try:
        if filename.endswith(".pdf"):
            handler = PDFHandler(tmp_path)
            raw_text = handler.read()
            parser = AttendanceParser(raw_text)

        elif filename.endswith(".xlsx"):
            handler = ExcelHandler(tmp_path)
            raw_df = handler.read()
            parser = AttendanceParser(raw_df)

        else:
            flash("Unsupported file type. Upload a PDF or XLSX.", "error")
            return redirect(url_for("setup"))

        att_df = parser.parse()

    except Exception as e:
        flash(f"Could not parse file: {e}", "error")
        return redirect(url_for("setup"))

    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    if att_df.empty:
        flash("No attendance data found in the uploaded file.", "error")
        return redirect(url_for("setup"))

    _df_to_session(att_df)
    session["group"] = group
    session["filename"] = file.filename

    return redirect(url_for("home"))


@app.route("/home")
def home():
    """GET /home → health score, today's bunk plan, priority table + chart."""
    data = _require_session()
    if data is None:
        flash("Please upload your attendance file first.", "warning")
        return redirect(url_for("setup"))

    att_df, group, tt_df = data

    # Build summary via OOP classes
    analyzer = AttendanceAnalyzer(att_df)
    summary  = analyzer.compute_summary()

    pe = PriorityEngine(summary)
    summary_with_priority = pe.classify_all()

    hs = HealthScorer(summary_with_priority)
    health_score = hs.compute_score()
    health_label = hs.get_label(health_score)
    health_cls   = hs.get_color_class(health_score)

    # Calculate totals for the new mini stats row
    total_conducted = int(summary_with_priority['conducted'].sum())
    total_attended = int(summary_with_priority['attended'].sum())
    total_bunk_budget = int(summary_with_priority[summary_with_priority['bunk_budget'] > 0]['bunk_budget'].sum())

    # We will replace the priority chart with an HTML/CSS chart on the frontend later
    priority_chart = None

    # Today's bunk plan
    timetable_parser = TimetableParser(group)
    timetable_parser.load()

    today = _get_today()
    day_short = get_effective_day(today)

    today_verdicts = []
    if day_short:
        verdict_engine = DailyVerdictEngine(analyzer, timetable_parser)
        today_verdicts = verdict_engine.get_verdict_for_day(day_short)

    # Table data
    rows = summary_with_priority.to_dict(orient="records")

    return render_template(
        "home.html",
        health_score=health_score,
        health_label=health_label,
        health_cls=health_cls,
        priority_chart=priority_chart,
        today_verdicts=today_verdicts,
        today=today.strftime("%A, %d %b %Y"),
        rows=rows,
        total_conducted=total_conducted,
        total_attended=total_attended,
        total_bunk_budget=total_bunk_budget,
        filename=session.get("filename", ""),
        group=group,
    )


@app.route("/skip-planner", methods=["GET", "POST"])
def skip_planner():
    """Skip-date-range impact forecast."""
    data = _require_session()
    if data is None:
        flash("Please upload your attendance file first.", "warning")
        return redirect(url_for("setup"))

    att_df, group, tt_df = data

    today = _get_today()
    impact_rows = []
    impact_chart = None
    academic_days = 0
    total_skipped = 0
    subjects_below = 0
    start_date_str = today.strftime("%Y-%m-%d")
    end_date_str   = today.strftime("%Y-%m-%d")

    if request.method == "POST":
        start_date_str = request.form.get("start_date", today.strftime("%Y-%m-%d"))
        end_date_str   = request.form.get("end_date",   today.strftime("%Y-%m-%d"))
        skip_labs      = request.form.get("skip_labs") == "on"

        try:
            start_dt = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end_dt   = datetime.strptime(end_date_str,   "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date format.", "error")
            return redirect(url_for("skip_planner"))

        if start_dt > end_dt:
            flash("Start date cannot be after end date.", "error")
            return redirect(url_for("skip_planner"))

        bunked_classes: dict[str, int] = defaultdict(int)
        current_dt = start_dt

        while current_dt <= end_dt:
            day_short = get_effective_day(current_dt)
            if day_short is not None:
                day_rows = tt_df[
                    tt_df["day"].str.lower() == day_short.lower()
                ]
                if not day_rows.empty:
                    academic_days += 1
                for _, row in day_rows.iterrows():
                    code = row["code"]
                    subj = SUBJECT_MAP.get_name(code).lower()
                    if not skip_labs and "lab" in subj:
                        continue
                    bunked_classes[code] += 1
            current_dt += timedelta(days=1)

        # NumPy sum for total skipped (req #6)
        total_skipped = int(np.sum(list(bunked_classes.values())))

        for code, bunk_count in bunked_classes.items():
            rec = att_df[att_df["code"] == code]
            if rec.empty:
                continue

            attended  = int(rec.iloc[0]["attended"])
            conducted = int(rec.iloc[0]["total"])
            subject   = SUBJECT_MAP.get_name(code)

            current_pct = round((attended / conducted) * 100, 2) if conducted > 0 else 0.0
            new_total   = conducted + bunk_count
            after_pct   = round((attended / new_total) * 100, 2)

            needed = math.ceil((0.75 * new_total - attended) / 0.25) if after_pct < 75 else 0

            impact_rows.append({
                "subject":      subject,
                "current_pct":  current_pct,
                "classes_skipped": bunk_count,
                "after_pct":    after_pct,
                "needed":       needed if needed > 0 else "—",
                "status_cls":   "status-crit" if after_pct < 75 else "status-safe",
                "status_text":  "Below 75%" if after_pct < 75 else "Safe",
            })

        subjects_below = sum(1 for r in impact_rows if r["after_pct"] < 75)

        if impact_rows:
            impact_chart = _make_skip_impact_chart(impact_rows)

    return render_template(
        "skip_planner.html",
        impact_rows=impact_rows,
        impact_chart=impact_chart,
        academic_days=academic_days,
        total_skipped=total_skipped,
        subjects_below=subjects_below,
        start_date=start_date_str,
        end_date=end_date_str,
        today=today.strftime("%Y-%m-%d"),
        group=session.get("group", ""),
    )


@app.route("/day-planner", methods=["GET", "POST"])
def day_planner():
    """Day-by-day attend/skip/holiday toggles for upcoming 7 days."""
    data = _require_session()
    if data is None:
        flash("Please upload your attendance file first.", "warning")
        return redirect(url_for("setup"))

    att_df, group, tt_df = data
    today = _get_today()

    start_date_str = request.form.get("start_date", today.strftime("%Y-%m-%d"))
    end_date_str = request.form.get("end_date", (today + timedelta(days=7)).strftime("%Y-%m-%d"))

    try:
        start_dt = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_dt   = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        start_dt = today
        end_dt   = today + timedelta(days=7)
        start_date_str = start_dt.strftime("%Y-%m-%d")
        end_date_str   = end_dt.strftime("%Y-%m-%d")

    # Validate range server-side
    if start_dt > end_dt:
        end_dt = start_dt
        end_date_str = start_date_str

    max_days = 90
    if (end_dt - start_dt).days > max_days:
        end_dt = start_dt + timedelta(days=max_days)
        end_date_str = end_dt.strftime("%Y-%m-%d")

    decisions = {}
    if request.method == "POST":
        for k, v in request.form.items():
            if k.startswith("decision_"):
                decisions[k[9:]] = v

    upcoming = []
    current_dt = start_dt
    while current_dt <= end_dt:
        ds = current_dt.strftime("%Y-%m-%d")
        day_short = get_effective_day(current_dt)
        subjects = []
        if day_short is not None:
            rows = tt_df[tt_df["day"].str.lower() == day_short.lower()]
            subjects = [SUBJECT_MAP.get_name(r["code"]) for _, r in rows.iterrows()]
            
        upcoming.append({
            "date": ds,
            "label": current_dt.strftime("%a, %d %b"),
            "day_short": day_short,
            "subjects": subjects,
            "selected": decisions.get(ds, "attend")
        })
        current_dt += timedelta(days=1)

    simulation = None
    if request.method == "POST" and len(decisions) > 0:
        # Simulate per-subject impact
        subject_bunks: dict[str, int] = defaultdict(int)
        subject_occurrences: dict[str, int] = defaultdict(int)
        
        for day_info in upcoming:
            day_short = day_info["day_short"]
            ds = day_info["date"]
            if day_short:
                rows = tt_df[tt_df["day"].str.lower() == day_short.lower()]
                for _, r in rows.iterrows():
                    subject_occurrences[r["code"]] += 1
                    if decisions.get(ds, "attend") in ("skip", "holiday"):
                        subject_bunks[r["code"]] += 1

        sim_rows = []
        for _, row in att_df.iterrows():
            code      = str(row["code"])
            attended  = int(row["attended"])
            conducted = int(row["total"])
            bunked    = subject_bunks.get(code, 0)
            occurrences = subject_occurrences.get(code, 0)
            
            future_total = conducted + occurrences
            future_attended = attended + (occurrences - bunked)
            proj_pct = round((future_attended / future_total) * 100, 2) if future_total > 0 else 0.0
            
            sim_rows.append({
                "subject": SUBJECT_MAP.get_name(code),
                "current_pct": round((attended / conducted) * 100, 2) if conducted > 0 else 0.0,
                "projected_pct": proj_pct,
                "status_cls": "status-safe" if proj_pct >= 75 else "status-crit",
            })
        simulation = sim_rows

    return render_template(
        "day_planner.html",
        upcoming=upcoming,
        simulation=simulation,
        group=session.get("group", ""),
        start_date=start_date_str,
        end_date=end_date_str,
    )


@app.route("/what-if", methods=["GET", "POST"])
def what_if():
    """What-if simulator for a selected subject."""
    data = _require_session()
    if data is None:
        flash("Please upload your attendance file first.", "warning")
        return redirect(url_for("setup"))

    att_df, group, _ = data

    # Build subject list for dropdown
    subjects = [SUBJECT_MAP.get_name(str(r["code"])) for _, r in att_df.iterrows()]

    result = None
    chart  = None
    selected_subject = subjects[0] if subjects else ""
    attend_n = 0
    bunk_n = 0

    if request.method == "POST":
        selected_subject = request.form.get("subject", selected_subject)
        attend_n = int(request.form.get("attend_n", 0))
        bunk_n   = int(request.form.get("bunk_n", 0))

        # Find record
        code = SUBJECT_MAP.get_code(selected_subject) or selected_subject
        rec  = att_df[att_df["code"] == code]
        if rec.empty:
            flash("Subject not found in attendance data.", "error")
        else:
            conducted = int(rec.iloc[0]["total"])
            attended  = int(rec.iloc[0]["attended"])

            sim = WhatIfSimulator(conducted, attended)
            proj_pct = sim.simulate_mixed(attend_n, bunk_n)

            status = "Safe" if proj_pct >= 75 else "Below Threshold"
            result = {
                "subject": selected_subject,
                "attend_n": attend_n,
                "bunk_n": bunk_n,
                "proj_pct": proj_pct,
                "status": status,
                "status_cls": "status-safe" if proj_pct >= 75 else "status-crit",
            }
            chart = sim.plot_simulation(n_range=max(attend_n + bunk_n, 20))

    return render_template(
        "what_if.html",
        subjects=subjects,
        selected_subject=selected_subject,
        attend_n=attend_n,
        bunk_n=bunk_n,
        result=result,
        chart=chart,
        group=session.get("group", ""),
    )


@app.route("/forecast")
def forecast():
    """Forecast page — aggregate trajectory across all subjects."""
    data = _require_session()
    if data is None:
        flash("Please upload your attendance file first.", "warning")
        return redirect(url_for("setup"))

    att_df, group, _ = data

    total_conducted = int(att_df["total"].sum())
    total_attended  = int(att_df["attended"].sum())

    engine = ForecastEngine(total_conducted, total_attended, future_classes=30)
    chart  = engine.plot()
    proj_table = engine.get_projection_table()

    return render_template(
        "forecast.html",
        chart=chart,
        proj_table=proj_table,
        total_conducted=total_conducted,
        total_attended=total_attended,
        group=session.get("group", ""),
    )


@app.route("/export-csv")
def export_csv():
    """Stream the current attendance summary as a CSV download."""
    data = _require_session()
    if data is None:
        flash("Please upload your attendance file first.", "warning")
        return redirect(url_for("setup"))

    att_df, group, _ = data
    analyzer = AttendanceAnalyzer(att_df)
    summary  = analyzer.compute_summary()
    pe = PriorityEngine(summary)
    summary_with_priority = pe.classify_all()

    csv_buf = io.StringIO()
    summary_with_priority.to_csv(csv_buf, index=False)
    csv_buf.seek(0)

    return send_file(
        io.BytesIO(csv_buf.read().encode("utf-8")),
        mimetype="text/csv",
        as_attachment=True,
        download_name="attendwise_summary.csv",
    )


@app.route("/reset")
def reset():
    """Clear session and go back to setup."""
    session.clear()
    flash("Session reset. Please upload your attendance file.", "info")
    return redirect(url_for("setup"))


# ─────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app.run(debug=True)
