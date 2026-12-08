# Power BI Data Model & DAX Measures Specification

## 1. Star Schema Data Model
Import the 5 CSV tables located in `powerbi/star_schema/` into Power BI Desktop:
- **Fact Table:** `Fact_Transactions` (285,000 rows)
- **Dimension Tables:**
  - `Dim_Channel` (`Channel_Key` 1 -> * `Fact_Transactions[Channel_Key]`)
  - `Dim_Category` (`Category_Key` 1 -> * `Fact_Transactions[Category_Key]`)
  - `Dim_Region` (`Region_Key` 1 -> * `Fact_Transactions[Region_Key]`)
  - `Dim_Time` (`Hour_of_Day` 1 -> * `Fact_Transactions[Hour_of_Day]`)

---

## 2. Core DAX Measures (Create a `_Measures` table)

```dax
Total Transactions = COUNTROWS(Fact_Transactions)

Confirmed Fraud Cases = 
CALCULATE(
    COUNTROWS(Fact_Transactions),
    Fact_Transactions[Class] = 1
)

Fraud Rate % = 
DIVIDE([Confirmed Fraud Cases], [Total Transactions], 0)

Total Transaction Volume ($) = SUM(Fact_Transactions[Amount])

Total Fraud Exposure ($) = 
CALCULATE(
    SUM(Fact_Transactions[Amount]),
    Fact_Transactions[Class] = 1
)

Fraud Loss % of Volume = 
DIVIDE([Total Fraud Exposure ($)], [Total Transaction Volume ($)], 0)

Avg Fraud Ticket Size ($) = 
CALCULATE(
    AVERAGE(Fact_Transactions[Amount]),
    Fact_Transactions[Class] = 1
)

High Risk Alerts = 
CALCULATE(
    COUNTROWS(Fact_Transactions),
    Fact_Transactions[Risk_Level] = "High Risk"
)

High Frequency Burst Frauds = 
CALCULATE(
    COUNTROWS(Fact_Transactions),
    Fact_Transactions[Class] = 1,
    Fact_Transactions[High_Frequency_Burst] = 1
)
```

---

## 3. Recommended 2-Page Dashboard Layout

### Page 1: Executive Fraud Overview
1. **Top KPI Cards:** `Total Transactions` (285K), `Confirmed Fraud Cases`, `Fraud Rate %`, `Total Fraud Exposure ($)`, `High Risk Alerts`
2. **Line & Clustered Column Chart:** `Hour_of_Day` on X-axis, `Total Transactions` (bars) vs. `Fraud Rate %` (line) to highlight late-night vulnerability.
3. **Horizontal Bar Chart:** `Total Fraud Exposure ($)` by `Dim_Channel[Channel]` and `Dim_Category[Category]`.
4. **Filled Map / Bar Chart:** `Fraud Rate %` across `Dim_Region[Region]`.
5. **Slicers:** `Day_Number`, `Risk_Level`, `Amount_Tier`, `Region`.

### Page 2: Anomaly & Behavioral Deep-Dive
1. **Matrix Visual:** `Category` x `Amount_Tier` showing `Confirmed Fraud Cases`, `Avg Fraud Ticket Size ($)`, and `Fraud Loss % of Volume` with conditional background formatting.
2. **Scatter Plot:** `Amount_ZScore` vs. `Composite_Risk_Score` colored by `Risk_Level`.
3. **Drill-Through Investigation Table:** Lists `Transaction_ID`, `Card_ID`, `Amount`, `Seconds_Since_Prev_Txn`, `Composite_Risk_Score`, and `Risk_Level` sorted descending by Risk Score.
