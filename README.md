# PM Bot v3.1 — Full Local ML Dashboard

This package rebuilds the uploaded PM Bot v3 behavior as a fully local/offline dashboard.
It preserves the 8 original areas:

1. Overall Summary
2. ServiceNow Insights
3. Nexthink Insights
4. Problem Forecast
5. PM Bot Chat
6. Kanban Board
7. Adoption Monitor
8. Integrations

No Claude/API key is required. Chat answers use local CSV data + a local TF-IDF retrieval model + local risk classifier.

## Setup

```bash
cd ppm_bot_v3_1_final_local_ml
python3 -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Generate 3-month dataset and train local ML

```bash
python src/generate_dataset.py
python src/train_models.py
python test_local_ml.py
```

## Run dashboard

```bash
streamlit run app.py
```

Open: http://localhost:8501

## Important files

- `data/pm_bot_90day_dataset.csv` — generated 3-month ServiceNow + Nexthink-style dataset
- `models/pm_bot_retrieval.joblib` — local retrieval model
- `models/pm_bot_risk_classifier.joblib` — local risk classifier
- `config/config.yaml` — categories, thresholds, kanban stages, integration modes
- `original/` — uploaded original HTML, portable ZIP, infrastructure checklist

## Validation prompts

Try these in PM Bot Chat:

- Why are VPN incidents increasing this month?
- Why are Teams incidents increasing?
- Show disk I/O bottleneck issues
- Which incidents are PRB candidates?
- Forecast next 14 days
- Show SLA breach risk
- Why are Nexthink Remote Actions failing?

Expected: VPN questions return VPN rows, Teams returns Teams rows, Disk returns Disk rows. It should not repeat the same unrelated answers.
