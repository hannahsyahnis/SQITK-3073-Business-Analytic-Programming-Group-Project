# Phase 1: Project Planning

## Project Title
Sales Performance Analysis and Demand Forecasting Dashboard for an Online Retail Company

## Department
Sales Department

## Problem Statement
The Sales Department holds more than one million raw transaction rows across two
worksheets. The data contains overlapping periods, missing customer IDs,
cancellations and invalid values, so it cannot be used directly for decisions.
Without a consolidated view and a demand forecast, it is difficult for the
department to monitor revenue, identify strong and weak products, understand
customers and markets, and plan sales and inventory.

## Dataset Justification
Online Retail II (UCI Machine Learning Repository, CC BY 4.0) is suitable because:
- It contains real transactions from a UK-based online retailer.
- It covers 1 December 2009 to 9 December 2011.
- It records invoice, product, quantity, price, date, customer and country.
- It has genuine data quality issues that require cleaning with Pandas.
- Its time dimension supports sales forecasting.

## Objectives
1. To clean and process the transaction data using Pandas.
2. To store the processed data in an SQLite3 database.
3. To analyse sales performance by time, product, customer and country,
   including cancellations and returns.
4. To develop and compare sales forecasting models using MAE, RMSE and MAPE.
5. To build an interactive Streamlit dashboard that supports sales,
   inventory and customer decisions.

## Scope
In scope:
- Historical sales analysis for December 2009 to December 2011
- Descriptive analysis and short-term sales forecasting
- Seven-page interactive dashboard

Out of scope:
- Profit analysis (the dataset has no cost data)
- Stock level optimisation (the dataset has no inventory data)
- Real-time transaction processing

## Team Roles
| Member | Name | Role | Responsibility |
|---|---|---|---|
| 1 | | Lead Developer | All coding, database, dashboard, testing, GitHub |
| 2 | | Business Analyst | Problem, objectives, scope, data dictionary |
| 3 | | Insights Analyst | EDA interpretation and recommendations |
| 4 | | Model and QA Documentation | Model explanation and test records |
| 5 | | Report and Presentation Lead | Report, references, slides, script |