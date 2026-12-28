# Way2Agribusiness India Pvt. Ltd. — AI/ML Software Engineer Internship Assignment

A complete, reproducible time-series price forecasting and full-stack serving solution built for the **Way2Agribusiness India Pvt. Ltd.** AI/ML Software Engineer Internship assignment.

---

## Project Structure

```
Way2Agribusiness_Internship_Assignment/
├── input/
│   ├── price_data.csv                 # Original historical monthly price data (2005-01 to 2025-09)
│   ├── price_data.txt                 # Official data dictionary
│   └── Internship_Assignment.pdf      # Original assignment specification
├── notebooks/
│   └── Way2Agribusiness_Internship_Assignment.ipynb   # Primary executed deliverable
├── backend/
│   ├── fastapi_service/               # FastAPI ML inference microservice (port 8001)
│   └── django_app/                    # Django REST + ORM + Audit Log backend (port 8000)
├── frontend/
│   └── nextjs_app/                    # Next.js TypeScript forecast dashboard (port 3000)
├── models/
│   ├── ets_price_forecaster.joblib    # Serialized ETS Holt-Winters model artifact (served via local prototype)
│   └── model_metadata.json            # Model provenance & out-of-sample metrics
├── reports/
│   ├── 01_historical_price_timeseries.png
│   ├── 02_price_distribution.png
│   ├── 03_seasonal_decomposition.png
│   ├── 04_monthly_seasonality_boxplot.png
│   ├── 05_acf_pacf_diff1.png
│   ├── 06_model_comparison_and_test_predictions.png
│   ├── 07_residual_diagnostics.png
│   ├── 08_next_12_months_forecast.png
│   ├── model_comparison_metrics.csv
│   └── forecast_next_12_months.csv
├── requirements.txt
└── README.md
```

---

## Quick Start (Local Demonstration / Prototype)

> **Prototype vs. Production Note:** The included Django (`backend/django_app`), FastAPI (`backend/fastapi_service`), and Next.js (`frontend/nextjs_app`) stack is a **working local demonstration / prototype** configured with SQLite, a development-only secret key fallback, open CORS (`*`), and unauthenticated endpoints for ease of local evaluation. Before production deployment, harden the stack with **PostgreSQL**, **environment-managed secrets** (`DEBUG=False`), **restricted CORS origins**, **authentication/authorization** (JWT/session), **HTTPS/TLS**, and **Gunicorn + Nginx**.

### 1. Install Python Dependencies
```bash
pip install -r requirements.txt
```

### 2. Re-run the Primary Jupyter Notebook (Optional — Already Executed)
```bash
jupyter nbconvert --to notebook --execute --inplace notebooks/Way2Agribusiness_Internship_Assignment.ipynb
```

> **Date Context Note:** The provided `price_data.csv` ends in **September 2025** (`2025-09-01`). Relative to the current date (December 2026), the 12-month forecast (`2025-10-01` to `2026-09-01`) is a **dataset-relative** 12-month horizon following the last available observation. Generating live 2027 forecasts requires ingesting `2025-10`–`2026-12` actuals.

### 3. Start the FastAPI ML Microservice (Terminal 1)
```bash
cd backend/fastapi_service
uvicorn main:app --host 127.0.0.1 --port 8001
```
- Health check: `GET http://127.0.0.1:8001/health`
- Predict endpoint: `POST http://127.0.0.1:8001/api/v1/predict` with `{"horizon_months": 12, "confidence_level": 0.95}`

### 4. Start the Django Backend (Terminal 2)
```bash
cd backend/django_app
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```
- Health check: `GET http://127.0.0.1:8000/api/health/`
- Forecast endpoint (calls FastAPI + logs to SQLite, with local fallback): `POST http://127.0.0.1:8000/api/forecasts/predict/`
- Historical data: `GET http://127.0.0.1:8000/api/forecasts/historical-data/`
- Audit logs: `GET http://127.0.0.1:8000/api/forecasts/logs/`

### 5. Start the Next.js Frontend Dashboard (Terminal 3)
```bash
cd frontend/nextjs_app
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## Submission Reminder
Before sending to Way2Agribusiness (`way2agriintelai@gmail.com` and WhatsApp `+91 9449004956`), remember to include your **Name**, **Phone Number**, **Email ID**, and **Updated Resume**.
