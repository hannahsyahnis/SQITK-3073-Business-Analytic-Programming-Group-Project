# Sales Performance Analysis and Demand Forecasting Dashboard

SQITK 3073 Business Analytic Programming, Group Project.
Online retail company, Sales Department. Dataset: Online Retail II (UCI Machine Learning Repository, CC BY 4.0).

## What the project does
Cleans two years of transaction data with Pandas, stores it in SQLite3, analyses sales,
compares forecasting models (Naive, Seasonal Naive, Moving Average, Linear Regression,
Holt damped trend), and presents the results in a 7-page Streamlit and Plotly dashboard.
Exchange rates from the Frankfurter API support the international sales view.

## Requirements
Python 3.11 or newer (tested on 3.15). Internet is needed for installing libraries and for Phase 8.

## How to run (Windows PowerShell)
1. Download the dataset from https://archive.ics.uci.edu/dataset/502/online+retail+ii
   and place `online_retail_II.xlsx` in `data/raw/`.
2. Create folders and the virtual environment:
   ```
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   mkdir data\processed, database, docs
   ```
3. Run the scripts in this order (the first one takes several minutes):
   ```
   python src\phase2_data_understanding.py
   python src\phase3_data_cleaning.py
   python src\phase4_database.py
   python src\phase5_eda.py
   python src\phase6_forecasting.py
   python src\phase7_prepare.py
   python src\phase8_api.py
   ```
4. Test the project:
   ```
   python tests\test_project.py
   ```
5. Start the dashboard:
   ```
   python -m streamlit run app.py
   ```

## Project structure
| Path | Content |
|---|---|
| `app.py` | Dashboard entry point and navigation |
| `pages/` | The 7 dashboard pages |
| `src/` | Data processing, database, EDA, forecasting and API scripts |
| `tests/` | Automated system tests |
| `docs/` | Data dictionary, summaries, ERD, charts, test results |
| `data/`, `database/` | Generated locally; not stored in GitHub because of file size |

## Key definitions
- Gross sales: product sales with status "Sale".
- Net sales: gross sales minus cancellations and returns.
- Postage, fees and adjustments are excluded. Profit cannot be analysed because the dataset has no cost data.

## Limitations
December 2011 is incomplete (data ends 9 December). Only two years of history are available,
so seasonal conclusions and forecasts are limited.
git clone https://github.com/hannahsyahnis/SQITK-3073-Business-Analytic-Programming-Group-Project.git
cd SQITK-3073-Business-Analytic-Programming-Group-Project