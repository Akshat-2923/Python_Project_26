# AttendWise 🎓

**Smart Attendance Analytics & Bunk Planning System** — refactored from Streamlit to Flask.

---

## Academic Concepts Demonstrated

| Concept                                                      | Location                                                                                  |
| ------------------------------------------------------------ | ----------------------------------------------------------------------------------------- |
| **Basic Python** (functions, control flow, data structures)  | All modules                                                                               |
| **File Handling** (PDF, XLSX, CSV via classed readers)       | `utils/file_handler.py`                                                                   |
| **OOP** (classes, inheritance, encapsulation)                | All `core/` and `utils/` classes                                                          |
| **NumPy** (7+ distinct usages)                               | `core/budget_calculator.py`, `core/forecast_engine.py`, `core/health_scorer.py`, `app.py` |
| **Pandas** (DataFrames for all data manipulation)            | `core/attendance_analyzer.py`, `utils/attendance_parser.py`                               |
| **Matplotlib** (4 chart types, base64 PNG delivery)          | `core/forecast_engine.py`, `core/what_if_simulator.py`, `app.py`                          |
| **Flask** (routing, sessions, file upload, Jinja2 templates) | `app.py`, `templates/`                                                                    |

---

## Project Structure

```
ATTENDWISE/
├── static/
│   ├── css/styles.css          ← dark premium theme
│   ├── js/main.js              ← UX enhancements
│   └── images/logo.png
├── templates/
│   ├── base.html               ← shared layout + navbar
│   ├── setup.html              ← file upload + group selection
│   ├── home.html               ← dashboard
│   ├── skip_planner.html       ← date-range skip impact
│   ├── day_planner.html        ← day-by-day toggles
│   ├── what_if.html            ← what-if simulator
│   └── forecast.html           ← forecast chart
├── core/
│   ├── attendance_analyzer.py  ← AttendanceAnalyzer
│   ├── budget_calculator.py    ← BudgetCalculator (NumPy)
│   ├── calendar_manager.py     ← CalendarManager
│   ├── daily_verdict.py        ← DailyVerdictEngine
│   ├── forecast_engine.py      ← ForecastEngine (NumPy + Matplotlib)
│   ├── health_scorer.py        ← HealthScorer (np.average)
│   ├── priority_engine.py      ← PriorityEngine
│   └── what_if_simulator.py    ← WhatIfSimulator (Matplotlib)
├── utils/
│   ├── file_handler.py         ← FileHandler + PDFHandler, ExcelHandler, CSVHandler
│   ├── attendance_parser.py    ← AttendanceParser
│   ├── timetable_parser.py     ← TimetableParser
│   └── subject_map.py          ← SubjectMapper
├── data/
│   ├── timetable_group_A.xlsx
│   ├── timetable_group_B.xlsx
│   └── saturday_teaching_days.csv
├── app.py                      ← Flask application (all routes)
└── requirements.txt
```

---

## Setup & Running

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Flask app

```bash
python app.py
```

The app starts at **http://127.0.0.1:5000**.

---

## Routes

| Method   | Route           | Description                                        |
| -------- | --------------- | -------------------------------------------------- |
| GET      | `/`             | Setup: file upload + group selection               |
| POST     | `/upload`       | Parse attendance, store in session                 |
| GET      | `/home`         | Dashboard: health score, bunk plan, priority table |
| GET/POST | `/skip-planner` | Skip date range + impact forecast                  |
| GET/POST | `/day-planner`  | Day-by-day attend/skip/holiday simulation          |
| GET/POST | `/what-if`      | Subject what-if simulator                          |
| GET      | `/forecast`     | 30-class attendance forecast chart                 |
| GET      | `/export-csv`   | Download attendance summary as CSV                 |
| GET      | `/reset`        | Clear session, return to setup                     |

---

## Accepted File Formats

- **PDF** — official attendance report (course code + numbers format)
- **XLSX** — Excel export with columns: `Course Code`, `Eligible Delivered`, `Eligible Attended`, `Eligible Percentage`

---

## NumPy Usage Map

1. `BudgetCalculator.bunk_budget()` → `np.floor(...)`
2. `BudgetCalculator.recovery_classes()` → `np.ceil(...)`
3. `ForecastEngine.attend_all_trajectory()` → `np.arange()` + vectorised ops
4. `ForecastEngine.strategic_trajectory()` → `np.where()`
5. `HealthScorer.compute_score()` → `np.average(weights=...)`
6. `app.py` skip planner → `np.sum()`
7. `AttendanceAnalyzer.compute_summary()` → `np.round()`

---

## Matplotlib Charts

1. **Priority Bar Chart** — horizontal bars colour-coded by priority tier
2. **Forecast Chart** — 3-trajectory line chart (Attend All / Bunk All / Strategic)
3. **What-If Chart** — attend-more vs bunk-more curves
4. **Skip Impact Chart** — current % vs after-skip % per subject

All charts are generated server-side, encoded as base64 PNG, and embedded directly in HTML via `<img src="data:image/png;base64,...">`.
