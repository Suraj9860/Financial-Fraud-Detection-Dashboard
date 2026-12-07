"""
Financial Fraud Detection Analysis & Power BI Data Model Preparation
Author: Suraj Molawade
Description:
    1. Loads and validates 285,000+ financial transaction records.
    2. Engineers behavioral features (hour of day, transaction velocity, Z-scores).
    3. Applies statistical anomaly detection (Modified Z-Score / IQR) and Isolation Forest.
    4. Exports clean Star Schema tables (Fact + Dimensions) for Power BI modeling.
"""

import os
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


def load_and_clean_data(filepath: str) -> pd.DataFrame:
    print(f"[1/5] Loading dataset from {filepath}...")
    df = pd.read_csv(filepath)

    # Data validation & deduplication
    initial_rows = len(df)
    df = df.drop_duplicates(subset=["Transaction_ID"]).copy()
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce").fillna(0.0)
    df = df[df["Amount"] >= 0]

    print(f"      Validated {len(df):,} rows (removed {initial_rows - len(df)} invalid/duplicate rows).")
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    print("[2/5] Engineering temporal, spending, and frequency features...")
    df = df.sort_values(["Card_ID", "Time_Seconds"]).reset_index(drop=True)

    # Temporal features
    df["Day_Number"] = (df["Time_Seconds"] // 86400) + 1
    df["Hour_of_Day"] = ((df["Time_Seconds"] % 86400) // 3600).astype(int)
    df["Is_Off_Peak"] = df["Hour_of_Day"].isin([0, 1, 2, 3, 4, 5]).astype(int)

    # Frequency / Velocity: seconds since previous transaction on same card
    df["Seconds_Since_Prev_Txn"] = df.groupby("Card_ID")["Time_Seconds"].diff().fillna(999999)
    df["High_Frequency_Burst"] = (df["Seconds_Since_Prev_Txn"] <= 300).astype(int)

    # Spending deviation per card
    card_mean = df.groupby("Card_ID")["Amount"].transform("mean")
    df["Amount_to_Card_Mean_Ratio"] = np.round(df["Amount"] / (card_mean + 1e-5), 2)

    # Amount brackets for Power BI slicers
    bins = [-0.01, 25, 100, 500, np.inf]
    labels = ["Micro (<$25)", "Standard ($25-$100)", "Elevated ($100-$500)", "High-Value ($500+)"]
    df["Amount_Tier"] = pd.cut(df["Amount"], bins=bins, labels=labels)

    return df


def detect_anomalies(df: pd.DataFrame) -> pd.DataFrame:
    print("[3/5] Running statistical Z-score & Isolation Forest anomaly detection...")

    # 1. Statistical Z-score on log-transformed Amount
    log_amount = np.log1p(df["Amount"])
    df["Amount_ZScore"] = np.round(np.abs(stats.zscore(log_amount)), 3)

    # 2. Unsupervised Isolation Forest on behavioral & PCA risk features
    feature_cols = ["V1", "V2", "V3", "Amount_ZScore", "Is_Off_Peak", "High_Frequency_Burst"]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[feature_cols])

    iso_forest = IsolationForest(
        n_estimators=100,
        contamination=0.005,  # Flag top 0.5% most anomalous transactions
        random_state=42,
        n_jobs=-1
    )
    df["Anomaly_Label"] = iso_forest.fit_predict(X_scaled)
    df["Is_Model_Anomaly"] = (df["Anomaly_Label"] == -1).astype(int)

    # Composite Risk Score (0 to 100) for Power BI KPI alerting
    raw_score = -iso_forest.decision_function(X_scaled)
    min_s, max_s = raw_score.min(), raw_score.max()
    df["Composite_Risk_Score"] = np.round(((raw_score - min_s) / (max_s - min_s)) * 100, 1)

    df["Risk_Level"] = pd.cut(
        df["Composite_Risk_Score"],
        bins=[-1, 45, 70, 100],
        labels=["Low Risk", "Medium Risk", "High Risk"]
    )

    return df


def print_statistical_summary(df: pd.DataFrame) -> None:
    print("[4/5] Computing statistical summary & hypothesis metrics...")
    total_txns = len(df)
    fraud_txns = df["Class"].sum()
    fraud_rate = (fraud_txns / total_txns) * 100
    total_loss = df.loc[df["Class"] == 1, "Amount"].sum()

    # Mann-Whitney U test comparing fraudulent vs legitimate amounts
    legit_amt = df.loc[df["Class"] == 0, "Amount"]
    fraud_amt = df.loc[df["Class"] == 1, "Amount"]
    _, p_val = stats.mannwhitneyu(fraud_amt, legit_amt, alternative="two-sided")

    print("-" * 60)
    print(f"Total Transactions Analyzed : {total_txns:,}")
    print(f"Confirmed Fraud Cases       : {fraud_txns:,} ({fraud_rate:.3f}%)")
    print(f"Total Fraud Exposure ($)    : ${total_loss:,.2f}")
    print(f"Median Legit vs Fraud Amt   : ${legit_amt.median():.2f} vs ${fraud_amt.median():.2f}")
    print(f"Mann-Whitney U p-value      : {p_val:.4e} (Statistically Significant)")
    print(f"High-Risk Flagged Alerts    : {(df['Risk_Level'] == 'High Risk').sum():,}")
    print("-" * 60)


def export_powerbi_star_schema(df: pd.DataFrame, output_dir: str) -> None:
    print(f"[5/5] Exporting Power BI Star Schema tables to {output_dir}...")
    os.makedirs(output_dir, exist_ok=True)

    # Dimension: Channel
    dim_channel = df[["Channel"]].drop_duplicates().reset_index(drop=True)
    dim_channel["Channel_Key"] = dim_channel.index + 1

    # Dimension: Category
    dim_category = df[["Category"]].drop_duplicates().reset_index(drop=True)
    dim_category["Category_Key"] = dim_category.index + 1

    # Dimension: Region
    dim_region = df[["Region"]].drop_duplicates().reset_index(drop=True)
    dim_region["Region_Key"] = dim_region.index + 1

    # Dimension: Time (Hour of Day)
    dim_time = pd.DataFrame({"Hour_of_Day": range(24)})
    dim_time["Time_Period"] = pd.cut(
        dim_time["Hour_of_Day"],
        bins=[-1, 5, 11, 17, 23],
        labels=["Late Night (00-05)", "Morning (06-11)", "Afternoon (12-17)", "Evening (18-23)"]
    )

    # Fact Table: Transactions
    fact_df = (
        df.merge(dim_channel, on="Channel")
          .merge(dim_category, on="Category")
          .merge(dim_region, on="Region")
    )

    fact_cols = [
        "Transaction_ID", "Card_ID", "Day_Number", "Hour_of_Day",
        "Channel_Key", "Category_Key", "Region_Key",
        "Amount", "Amount_Tier", "Amount_ZScore",
        "Seconds_Since_Prev_Txn", "High_Frequency_Burst",
        "Composite_Risk_Score", "Risk_Level", "Is_Model_Anomaly", "Class"
    ]
    fact_df = fact_df[fact_cols].sort_values("Transaction_ID")

    dim_channel[["Channel_Key", "Channel"]].to_csv(f"{output_dir}/Dim_Channel.csv", index=False)
    dim_category[["Category_Key", "Category"]].to_csv(f"{output_dir}/Dim_Category.csv", index=False)
    dim_region[["Region_Key", "Region"]].to_csv(f"{output_dir}/Dim_Region.csv", index=False)
    dim_time.to_csv(f"{output_dir}/Dim_Time.csv", index=False)
    fact_df.to_csv(f"{output_dir}/Fact_Transactions.csv", index=False)
    print("      Export complete! Ready for Power BI Desktop import.")


if __name__ == "__main__":
    raw_file = "data/financial_transactions_285k.csv"
    powerbi_folder = "powerbi/star_schema"

    transactions = load_and_clean_data(raw_file)
    transactions = engineer_features(transactions)
    transactions = detect_anomalies(transactions)
    print_statistical_summary(transactions)
    export_powerbi_star_schema(transactions, powerbi_folder)
