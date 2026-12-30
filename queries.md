# Domain D: Channels and Spend

## 1. What share of transactions does each channel carry?

```sql
SELECT t.channel,
       COUNT(*) AS transactions,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE (:segment IS NULL OR c.segment = :segment)
GROUP BY t.channel
ORDER BY transactions DESC;
```

## 2. How many transactions are there in each month?

```sql
SELECT SUBSTR(t.txn_date, 1, 7) AS txn_month,
       COUNT(*) AS transactions
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE (:segment IS NULL OR c.segment = :segment)
  AND (:channel IS NULL OR t.channel = :channel)
GROUP BY txn_month
ORDER BY txn_month;
```

## 3. What is the average debit amount in each customer segment?

```sql
SELECT c.segment,
       COUNT(*) AS debit_transactions,
       ROUND(AVG(t.amount_inr), 2) AS avg_debit_inr
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE t.direction = 'Debit'
  AND (:segment IS NULL OR c.segment = :segment)
  AND (:channel IS NULL OR t.channel = :channel)
GROUP BY c.segment
ORDER BY avg_debit_inr DESC;
```

## 4. How many transactions does the selected channel have in each month?

```sql
SELECT SUBSTR(t.txn_date, 1, 7) AS txn_month,
       COUNT(*) AS transactions
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE t.channel = :channel
  AND (:segment IS NULL OR c.segment = :segment)
GROUP BY txn_month
ORDER BY txn_month;
```

## 5. How many transactions does the selected channel have in each segment?

```sql
SELECT c.segment,
       COUNT(*) AS transactions
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE t.channel = :channel
  AND (:segment IS NULL OR c.segment = :segment)
GROUP BY c.segment
ORDER BY transactions DESC;
```

## 6. Which five categories have the highest debit spending?

```sql
SELECT t.merchant_category,
       SUM(t.amount_inr) AS debit_spend_inr
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE t.direction = 'Debit'
  AND (:segment IS NULL OR c.segment = :segment)
  AND (:channel IS NULL OR t.channel = :channel)
GROUP BY t.merchant_category
ORDER BY debit_spend_inr DESC
LIMIT 5;
```

## 7. What are the median and mean debit amounts?

```sql
WITH d AS (
    SELECT t.amount_inr,
           ROW_NUMBER() OVER (ORDER BY t.amount_inr) AS rn,
           COUNT(*) OVER () AS n
    FROM v_transactions t
    JOIN v_customers c ON c.customer_id = t.customer_id
    WHERE t.direction = 'Debit'
      AND (:segment IS NULL OR c.segment = :segment)
      AND (:channel IS NULL OR t.channel = :channel)
)
SELECT ROUND(AVG(CASE WHEN rn IN ((n + 1) / 2, (n + 2) / 2)
                      THEN amount_inr END), 2) AS median_debit_inr,
       ROUND(AVG(amount_inr), 2) AS mean_debit_inr
FROM d;
```

## 8. What is the total debit spending?

```sql
SELECT COALESCE(SUM(t.amount_inr), 0) AS debit_spend_inr
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE t.direction = 'Debit'
  AND (:segment IS NULL OR c.segment = :segment)
  AND (:channel IS NULL OR t.channel = :channel);
```
