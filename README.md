# Tengesa AI public demo

This repository copy is prepared for a public prototype demonstration. It contains synthetic sample records and excludes the local `.env`, SQLite database, virtual environment, and Git history.

## Demo safety

- There is no sign-in or separate data space for each shop. Visitors share the demo database, so use sample information only; do not enter real business, customer, or payment details.
- QR checkout and subscription screens are simulations. No EcoCash payment is sent and no subscription is charged.
- The database is a local SQLite file and no persistent storage service is configured. Do not rely on demo records being retained after a restart or redeploy.
- The CAIMEX API key is not included. To enable AI features on Streamlit Community Cloud, add `CAIMEX_API_KEY`, `CAIMEX_BASE_URL`, and `CAIMEX_MODEL` through the app's Secrets settings. Never put the actual key in this repository.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```
