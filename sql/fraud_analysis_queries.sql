-- ============================================================================
-- FINANCIAL FRAUD DETECTION & KPI EXPLORATION QUERIES (MySQL / PostgreSQL)
-- Dataset: 285,000 Financial Transactions
-- ============================================================================

-- 1. Create Staging Table
CREATE TABLE IF NOT EXISTS financial_transactions (
    transaction_id VARCHAR(20) PRIMARY KEY,
    card_id VARCHAR(15),
    time_seconds INT,
    category VARCHAR(50),
    channel VARCHAR(50),
    region VARCHAR(50),
    v1 DECIMAL(10,4),
    v2 DECIMAL(10,4),
    v3 DECIMAL(10,4),
    amount DECIMAL(12,2),
    class INT -- 0 = Legitimate, 1 = Fraudulent
);

-- 2. Executive Fraud KPIs (Total Volume, Fraud Count, Fraud Rate %, Loss Amount)
SELECT 
    COUNT(*) AS total_transactions,
    SUM(class) AS fraudulent_transactions,
    ROUND(SUM(class) * 100.0 / COUNT(*), 4) AS fraud_rate_pct,
    ROUND(SUM(amount), 2) AS total_transaction_value,
    ROUND(SUM(CASE WHEN class = 1 THEN amount ELSE 0 END), 2) AS total_fraud_exposure,
    ROUND(AVG(CASE WHEN class = 1 THEN amount END), 2) AS avg_fraud_ticket_size,
    ROUND(AVG(CASE WHEN class = 0 THEN amount END), 2) AS avg_legit_ticket_size
FROM financial_transactions;

-- 3. High-Risk Channel & Merchant Category Breakdown
SELECT 
    channel,
    category,
    COUNT(*) AS total_txns,
    SUM(class) AS fraud_txns,
    ROUND(SUM(class) * 100.0 / COUNT(*), 3) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN class = 1 THEN amount ELSE 0 END), 2) AS fraud_amount
FROM financial_transactions
GROUP BY channel, category
ORDER BY fraud_amount DESC, fraud_rate_pct DESC;

-- 4. Hourly Fraud Trend & Off-Peak Vulnerability Analysis
SELECT 
    FLOOR((time_seconds % 86400) / 3600) AS hour_of_day,
    COUNT(*) AS total_txns,
    SUM(class) AS fraud_txns,
    ROUND(SUM(class) * 100.0 / COUNT(*), 3) AS hourly_fraud_rate_pct,
    ROUND(SUM(CASE WHEN class = 1 THEN amount ELSE 0 END), 2) AS hourly_fraud_loss
FROM financial_transactions
GROUP BY hour_of_day
ORDER BY hour_of_day;

-- 5. Transaction Frequency / Velocity Anomaly Detection (Window Function)
-- Flags cards executing 3+ transactions within a 10-minute (600s) rolling window
WITH card_velocity AS (
    SELECT 
        transaction_id,
        card_id,
        time_seconds,
        amount,
        class,
        COUNT(*) OVER (
            PARTITION BY card_id 
            ORDER BY time_seconds 
            RANGE BETWEEN 600 PRECEDING AND CURRENT ROW
        ) AS txns_last_10_mins,
        AVG(amount) OVER (PARTITION BY card_id) AS card_avg_amount
    FROM financial_transactions
)
SELECT 
    transaction_id,
    card_id,
    amount,
    ROUND(card_avg_amount, 2) AS card_avg_amount,
    txns_last_10_mins,
    class AS actual_fraud_flag
FROM card_velocity
WHERE txns_last_10_mins >= 3
   OR amount > (card_avg_amount * 4)
ORDER BY txns_last_10_mins DESC, amount DESC;
