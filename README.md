# Financial Fraud Detection Analysis & Power BI Dashboard

An end-to-end data analytics and anomaly-detection project analyzing **285,000+ financial transactions** using **Python (Pandas, NumPy, SciPy, Scikit-Learn)**, **SQL**, and **Power BI**.

## Business Problem
Financial institutions face high losses from card-not-present fraud, rapid burst-velocity attacks, and abnormal spending spikes. This project isolates high-risk behavioral patterns across channels, merchant categories, and time windows, then delivers a Star Schema data model for interactive KPI monitoring in Power BI.

## Tech Stack
- **Python:** `pandas`, `numpy`, `scipy`, `scikit-learn` (Data validation, feature engineering, statistical testing, Isolation Forest anomaly scoring)
- **SQL:** Window functions (`RANGE BETWEEN`), CTEs, and aggregation queries for transaction velocity and channel risk profiling
- **Power BI:** Star Schema data modeling (`1 Fact + 4 Dimensions`), custom DAX KPI measures, and interactive drill-through reporting

## Project Structure
```text
Financial_Fraud_Detection_Project/
├── data/
│   └── financial_transactions_285k.csv      # 285,000 transaction records
├── sql/
│   └── fraud_analysis_queries.sql           # SQL KPI & rolling-window velocity queries
├── src/
│   └── fraud_detection_pipeline.py          # End-to-end ETL, statistical & ML pipeline
├── powerbi/
│   ├── PowerBI_DAX_and_Model_Guide.md       # Star schema relationships & DAX formulas
│   └── star_schema/                         # Exported Fact & Dimension CSVs for Power BI
├── requirements.txt
└── README.md
```

## Key Analytical Findings
- **Off-Peak Vulnerability:** Fraud incidence spikes significantly during late-night hours (`00:00 – 05:00`) compared to daytime baseline traffic.
- **Channel & Category Concentration:** `Online / Card-Not-Present` transactions in `Electronics` and `Retail & E-Commerce` account for the majority of total fraud exposure.
- **Velocity & Ticket-Size Anomalies:** Mann-Whitney U testing confirms statistically significant differences ($p < 0.001$) between fraudulent and legitimate transaction amounts, alongside rapid repeat-card bursts (`<= 300 seconds`).

## How to Run Locally
1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the Python analytics and anomaly-detection pipeline:
   ```bash
   python src/fraud_detection_pipeline.py
   ```
3. Open **Power BI Desktop**, import the CSVs from `powerbi/star_schema/`, connect the Star Schema keys, and add the DAX measures from `powerbi/PowerBI_DAX_and_Model_Guide.md`.
