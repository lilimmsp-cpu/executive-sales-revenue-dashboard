# Executive Sales & Revenue Analytics Dashboard

An interactive executive dashboard for a B2B IT / SaaS company, built with **Streamlit** and **Plotly**.
It gives leadership a one-screen view of revenue, profitability and deal economics for FY 2026,
with year-over-year comparison against FY 2025.

> All figures are **synthetic** and generated inside `app.py` with a fixed random seed — no real company data is used.

## Features

| Area | What it shows |
|------|---------------|
| **Sidebar filters** | Region, Product Category, and a *Target Profit Margin (%)* slider |
| **KPI cards** | Total Revenue, Net Profit, Profit Margin, Avg. Deal Size — each with YoY change and a monthly sparkline |
| **Revenue & Profit Trends** | Monthly revenue bars + net profit line; monthly margin vs. the target; quick highlights |
| **Regional & Product Breakdown** | Revenue by product (colored by whether it meets the target margin), regional revenue share donut, Region × Product summary table |
| **Data & Export** | Filtered monthly table (region × product) with margin bars and a one-click **CSV report** download |

**Dataset:** 2 years × 12 months × 4 regions (North America, Europe, UK, Asia-Pacific) ×
4 product categories (SaaS Subscriptions, Enterprise Licenses, Consulting Services, Cloud Add-ons).
Columns: Deals, Revenue, Costs, Net Profit. The model includes regional mix, product-specific deal sizes
and margins, quarter-end and Q4 seasonality, and ~19% YoY growth.

## Quick start (Windows)

Double-click **`run_app.bat`** — it creates a virtual environment on first run, installs dependencies
and opens the dashboard in your browser.

Or manually:

```powershell
python -m venv venv
venv\Scripts\pip install -r requirements.txt
venv\Scripts\streamlit run app.py
```

Requires Python 3.10+ (tested on 3.12, Streamlit 1.67, Plotly 7.2).

## Project structure

```
app.py                       # the whole dashboard (data generation, charts, layout)
.streamlit/config.toml       # light blue-green theme
sample_data/                 # exported copy of the synthetic dataset (CSV)
requirements.txt
run_app.bat
```

## Using your own data

Replace `generate_sales_data()` in `app.py` with a loader that returns a DataFrame with the columns
`Date, Year, Month, Quarter, Region, Product Category, Deals, Revenue, Costs, Net Profit`
(for example `pd.read_csv(...)` or a database query). Everything else updates automatically.
