# HealthAI — Personal Health Records & Wellness Insights

A local-first Flask application for organising personal health profiles, recording measurements over time, reviewing descriptive trends and exporting PDF records. It is designed as a polished academic software project, not a clinical product.

## Features
- Patient/profile directory with generated record IDs and search
- Measurement timeline: height, weight, blood pressure, glucose, sleep, activity and notes
- BMI calculation and contextual adult reference wording (not a diagnosis)
- Aggregate descriptive analytics based on records actually entered
- PDF export for each profile, including the measurement history
- SQLite persistence; no cloud account or external API required
- Responsive, restrained editorial-style interface

## Run on macOS
Requires Python 3.10+.

```bash
cd ~/Downloads/HealthAI_Publishing
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5001

## Data and privacy
The database is created as `healthai.sqlite3` in this project directory. It is local to the computer running the app. This is not encrypted storage, does not include authentication, backups, audit trails, role-based access or production-grade privacy controls. Do not deploy publicly or store identifiable real patient information without adding appropriate security, consent, legal and operational safeguards.

## Important limitations
HealthAI is an educational wellness-record application. It does not diagnose, predict disease, triage emergencies or recommend treatment. BMI is calculated as weight (kg) / height (m)² and is only a screening measure. Adult BMI categories are not appropriate for children and adolescents. The current release intentionally does not fabricate an AI disease prediction from synthetic data. For a defensible AI component in an academic submission, integrate a properly licensed, documented dataset, define a specific research question, validate the model on held-out data, report limitations and keep model output separate from clinical decisions.

## Project structure
```
HealthAI_Publishing/
├── app.py
├── requirements.txt
├── healthai.sqlite3       # created on first run
├── templates/
└── static/
```


## Recent update: timestamped measurements and wellness summaries
- Each new measurement now records the local date and time (not date only).
- Patient records show timestamps in the timeline and PDF export. Existing date-only entries remain readable.
- Each patient page and PDF includes a concise, rule-based wellness summary, practical areas to focus on, and guidance to seek professional care when a reading warrants review.
- The summary is based only on the latest recorded measurement; missing values are not assumed to be normal. It is informational and not a diagnosis.
