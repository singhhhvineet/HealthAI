# HealthAI — Personal Health Records & Wellness Insights

## Abstract
HealthAI is a local-first web application for organising personal health profiles and recording basic wellness measurements over time. It provides a searchable profile directory, chronological measurement records, descriptive summaries and downloadable PDF reports. The project focuses on continuity and clarity of information rather than unsupported automated diagnosis.

## Problem statement
Health measurements are often stored in disconnected notes or spreadsheets, making it difficult to review changes over time or prepare a concise record. A lightweight application can structure these records and make them easier to inspect and share with an appropriate professional.

## Objectives
1. Create and manage personal profiles.
2. Record dated measurements with optional fields.
3. Calculate BMI consistently from height and weight.
4. Present actual saved records in a timeline and aggregate view.
5. Export a readable PDF summary.
6. communicate limitations and responsible-use requirements clearly.

## Technology
- Python and Flask for server-side routes
- SQLite for local persistence
- HTML, CSS and JavaScript for the responsive interface
- ReportLab for PDF generation

## Data model
`patients` stores profile metadata. `readings` stores dated measurements linked to a patient through a foreign key. Each reading preserves the values entered and the BMI calculation at the time of recording.

## Workflow
1. Create a profile.
2. Open the profile and add a dated measurement.
3. Review the measurement history.
4. Export the profile's PDF record.
5. Review aggregate descriptive counts and BMI entries in Insights.

## Calculation
BMI = weight in kilograms / (height in metres × height in metres). The interface labels broad adult reference ranges only for adults. BMI is not a diagnosis and should not be interpreted alone.

## Validation
The application validates required profile details, height, weight and optional measurement ranges before storing a reading. Missing optional values are stored as blank rather than being invented. PDF output is generated from the selected profile and its saved records.

## Limitations and future work
This release is not a medical device and does not provide disease prediction or clinical decision support. Local SQLite storage is not encrypted and the app has no authentication, access controls, audit logging or backup workflow. Before real-world deployment, implement authentication, encryption at rest and in transit, consent, access controls, retention/deletion policies, secure backups, audit trails, security testing and applicable legal review. A future AI research module should use a documented and appropriately licensed dataset, clinically meaningful target definition, train/validation/test separation, calibration and fairness evaluation, external validation where possible, and clear human oversight.

## Conclusion
HealthAI demonstrates how a web application can structure health-related records, calculate a basic screening metric, show longitudinal entries and produce portable reports. Its value is reliable organisation and transparent presentation of entered information, not automated medical judgement.
