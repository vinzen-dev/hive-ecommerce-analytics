-- =====================================================================
-- DSC613 Big Data Analytics Assignment
-- Large-Scale Data Analysis Using Apache Hive and Visualization
-- Name      : VINOD VINCENT
-- Roll No   : 2026EMAI10072
-- Script    : Parts A, B, C and D (queries only; charts are built in viz/)
--
-- Each block starts with a marker line:
--   -- @@ <ID> | <output_file_stem> | <title> | <flags>
-- flags: out    = save the result as outputs/<stem>.csv (scripts/run_hive.py)
--        nodb   = run without "USE ecommerce_analytics;" in front
--        hive   = Hive-only statement (DESCRIBE, EXPLAIN, SET, version)
-- The markers are ordinary SQL comments, so the whole file also runs
-- unchanged with:  beeline -u jdbc:hive2://localhost:10000/ -f this_file.hql
--
-- Business definitions used everywhere:
--   transaction_value = quantity * unit_price
--   Revenue           = SUM(transaction_value) where order_status='Completed'
-- =====================================================================

-- ############################ PART A ################################

-- @@ M1 | M1_hive_version | Hive version | out,nodb,hive
SELECT version();

-- @@ M2 | M2_execution_engine | Execution engine | out,nodb,hive
SET hive.execution.engine;

-- @@ A1 | A1_show_databases | Create database and switch to it | out,nodb
CREATE DATABASE IF NOT EXISTS ecommerce_analytics;
SHOW DATABASES;

-- @@ A2 | A2_create_table | Create raw table (14 columns) | nodb
USE ecommerce_analytics;
DROP TABLE IF EXISTS transactions_raw;
CREATE TABLE IF NOT EXISTS transactions_raw (
  transaction_id    STRING,
  transaction_date  DATE,
  customer_id       STRING,
  customer_age      INT,
  gender            STRING,
  city              STRING,
  product_category  STRING,
  product           STRING,
  quantity          INT,
  unit_price        DECIMAL(10,2),
  payment_method    STRING,
  order_status      STRING,
  customer_rating   INT,
  delivery_days     INT
)
ROW FORMAT DELIMITED
FIELDS TERMINATED BY ','
STORED AS TEXTFILE
TBLPROPERTIES ('skip.header.line.count'='1');

-- @@ A2b | A2_describe_raw | DESCRIBE transactions_raw | out,hive
DESCRIBE transactions_raw;

-- @@ A3 | A3_load | Load the CSV (change the path if needed) |
-- LOCAL means the file is read from the local file system of the machine
-- where HiveServer2 runs (here: inside the Docker container) instead of HDFS.
LOAD DATA LOCAL INPATH '/tmp/ecommerce_transactions.csv'
OVERWRITE INTO TABLE transactions_raw;

-- @@ A4 | A4_first10 | First 10 rows | out
SELECT * FROM transactions_raw LIMIT 10;

-- @@ A5 | A5_row_count | Row count | out
SELECT COUNT(*) AS row_count FROM transactions_raw;

-- @@ A6 | A6_describe_formatted | DESCRIBE FORMATTED | out,hive
DESCRIBE FORMATTED transactions_raw;

-- @@ A7a | A7a_numeric_check | Numeric comparison check | out
SELECT COUNT(*) AS rows_with_unit_price_over_10000
FROM transactions_raw
WHERE unit_price > 10000;

-- @@ A7b | A7b_date_check | Date function check | out
SELECT MIN(transaction_date) AS first_date,
       MAX(transaction_date) AS last_date,
       DATEDIFF(MAX(transaction_date), MIN(transaction_date)) AS span_days
FROM transactions_raw;

-- @@ A7c | A7c_string_check | String function check | out
SELECT DISTINCT product, UPPER(product) AS product_upper, LENGTH(product) AS name_length
FROM transactions_raw
ORDER BY name_length DESC, product
LIMIT 5;

-- ############################ PART B ################################

-- @@ B1 | B1_total_records | Total records | out
SELECT COUNT(*) AS total_records FROM transactions_raw;

-- @@ B2 | B2_missing_values | Missing values per column (NULL, empty or blank) | out
SELECT
  COUNT(*) AS total_rows,
  SUM(CASE WHEN transaction_id   IS NULL OR TRIM(transaction_id)   = '' THEN 1 ELSE 0 END) AS transaction_id,
  SUM(CASE WHEN transaction_date IS NULL THEN 1 ELSE 0 END)                                  AS transaction_date,
  SUM(CASE WHEN customer_id      IS NULL OR TRIM(customer_id)      = '' THEN 1 ELSE 0 END) AS customer_id,
  SUM(CASE WHEN customer_age     IS NULL THEN 1 ELSE 0 END)                                  AS customer_age,
  SUM(CASE WHEN gender           IS NULL OR TRIM(gender)           = '' THEN 1 ELSE 0 END) AS gender,
  SUM(CASE WHEN city             IS NULL OR TRIM(city)             = '' THEN 1 ELSE 0 END) AS city,
  SUM(CASE WHEN product_category IS NULL OR TRIM(product_category) = '' THEN 1 ELSE 0 END) AS product_category,
  SUM(CASE WHEN product          IS NULL OR TRIM(product)          = '' THEN 1 ELSE 0 END) AS product,
  SUM(CASE WHEN quantity         IS NULL THEN 1 ELSE 0 END)                                  AS quantity,
  SUM(CASE WHEN unit_price       IS NULL THEN 1 ELSE 0 END)                                  AS unit_price,
  SUM(CASE WHEN payment_method   IS NULL OR TRIM(payment_method)   = '' THEN 1 ELSE 0 END) AS payment_method,
  SUM(CASE WHEN order_status     IS NULL OR TRIM(order_status)     = '' THEN 1 ELSE 0 END) AS order_status,
  SUM(CASE WHEN customer_rating  IS NULL THEN 1 ELSE 0 END)                                  AS customer_rating,
  SUM(CASE WHEN delivery_days    IS NULL THEN 1 ELSE 0 END)                                  AS delivery_days
FROM transactions_raw;

-- @@ B2b | B2b_missing_by_status | Missing rating / delivery by order status | out
SELECT order_status,
       COUNT(*) AS orders,
       SUM(CASE WHEN customer_rating IS NULL THEN 1 ELSE 0 END) AS missing_rating,
       SUM(CASE WHEN delivery_days   IS NULL THEN 1 ELSE 0 END) AS missing_delivery_days
FROM transactions_raw
GROUP BY order_status
ORDER BY orders DESC;

-- @@ B3 | B3_invalid_counts | Invalid values: count per rule | out
SELECT
  SUM(CASE WHEN customer_age IS NOT NULL AND (customer_age < 18 OR customer_age > 100) THEN 1 ELSE 0 END)   AS age_outside_18_100,
  SUM(CASE WHEN customer_rating IS NOT NULL AND (customer_rating < 1 OR customer_rating > 5) THEN 1 ELSE 0 END) AS rating_outside_1_5,
  SUM(CASE WHEN quantity < 1 THEN 1 ELSE 0 END)                                                             AS quantity_below_1,
  SUM(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END)                                                          AS price_non_positive,
  SUM(CASE WHEN delivery_days < 1 AND order_status <> 'Cancelled' THEN 1 ELSE 0 END)                        AS delivery_days_below_1_delivered
FROM transactions_raw;

-- @@ B3b | B3b_invalid_samples | Invalid values: up to 3 sample rows per rule | out
SELECT rule_name, transaction_id, customer_age, customer_rating, quantity, unit_price, order_status, delivery_days
FROM (
  SELECT rule_name, transaction_id, customer_age, customer_rating, quantity, unit_price, order_status, delivery_days,
         ROW_NUMBER() OVER (PARTITION BY rule_name ORDER BY transaction_id) AS rn
  FROM (
    SELECT 'age_outside_18_100' AS rule_name, transaction_id, customer_age, customer_rating, quantity, unit_price, order_status, delivery_days
    FROM transactions_raw WHERE customer_age IS NOT NULL AND (customer_age < 18 OR customer_age > 100)
    UNION ALL
    SELECT 'rating_outside_1_5', transaction_id, customer_age, customer_rating, quantity, unit_price, order_status, delivery_days
    FROM transactions_raw WHERE customer_rating IS NOT NULL AND (customer_rating < 1 OR customer_rating > 5)
    UNION ALL
    SELECT 'quantity_below_1', transaction_id, customer_age, customer_rating, quantity, unit_price, order_status, delivery_days
    FROM transactions_raw WHERE quantity < 1
    UNION ALL
    SELECT 'price_non_positive', transaction_id, customer_age, customer_rating, quantity, unit_price, order_status, delivery_days
    FROM transactions_raw WHERE unit_price <= 0
    UNION ALL
    SELECT 'delivery_days_below_1_delivered', transaction_id, customer_age, customer_rating, quantity, unit_price, order_status, delivery_days
    FROM transactions_raw WHERE delivery_days < 1 AND order_status <> 'Cancelled'
  ) u
) x
WHERE rn <= 3
ORDER BY rule_name, transaction_id;

-- @@ B4 | B4_distinct_values | Distinct values (brackets expose stray spaces) | out
SELECT column_name, col_value, rows_n
FROM (
  SELECT 'gender' AS column_name, CONCAT('[', gender, ']') AS col_value, COUNT(*) AS rows_n FROM transactions_raw GROUP BY gender
  UNION ALL
  SELECT 'city', CONCAT('[', city, ']'), COUNT(*) FROM transactions_raw GROUP BY city
  UNION ALL
  SELECT 'payment_method', CONCAT('[', payment_method, ']'), COUNT(*) FROM transactions_raw GROUP BY payment_method
  UNION ALL
  SELECT 'order_status', CONCAT('[', order_status, ']'), COUNT(*) FROM transactions_raw GROUP BY order_status
) d
ORDER BY column_name, rows_n DESC, col_value;

-- @@ B4b | B4b_distinct_counts | Number of distinct values per column (raw) | out
SELECT COUNT(DISTINCT gender)         AS gender_values,
       COUNT(DISTINCT city)           AS city_values,
       COUNT(DISTINCT payment_method) AS payment_values,
       COUNT(DISTINCT order_status)   AS status_values
FROM transactions_raw;

-- @@ B5 | B5_unique_customers | Unique customers | out
SELECT COUNT(DISTINCT customer_id) AS unique_customers FROM transactions_raw;

-- @@ B6 | B6_value_stats | min / max / avg transaction_value (all statuses, raw) | out
SELECT MIN(quantity * unit_price)            AS min_transaction_value,
       MAX(quantity * unit_price)            AS max_transaction_value,
       ROUND(AVG(quantity * unit_price), 2)  AS avg_transaction_value
FROM transactions_raw;

-- @@ B7 | B7_rows_affected | B7: rows affected by each cleaning rule | out
SELECT
  SUM(CASE WHEN LOWER(TRIM(gender)) IN ('m','f') THEN 1 ELSE 0 END)                                AS gender_abbreviated,
  SUM(CASE WHEN gender IS NULL OR TRIM(gender) = '' THEN 1 ELSE 0 END)                             AS gender_blank,
  SUM(CASE WHEN TRIM(city) <> '' AND city <> INITCAP(TRIM(city)) THEN 1 ELSE 0 END)                AS city_case_or_spacing,
  SUM(CASE WHEN city IS NULL OR TRIM(city) = '' THEN 1 ELSE 0 END)                                 AS city_blank,
  SUM(CASE WHEN payment_method IS NULL OR TRIM(payment_method) = '' THEN 1 ELSE 0 END)             AS payment_blank,
  SUM(CASE WHEN customer_age IS NULL THEN 1 ELSE 0 END)                                            AS age_blank,
  SUM(CASE WHEN customer_age IS NOT NULL AND (customer_age < 18 OR customer_age > 100) THEN 1 ELSE 0 END) AS age_out_of_range,
  SUM(CASE WHEN customer_rating IS NOT NULL AND (customer_rating < 1 OR customer_rating > 5) THEN 1 ELSE 0 END) AS rating_out_of_range,
  SUM(CASE WHEN customer_rating IS NULL AND order_status = 'Cancelled' THEN 1 ELSE 0 END)          AS rating_blank_cancelled,
  SUM(CASE WHEN customer_rating IS NULL AND order_status <> 'Cancelled' THEN 1 ELSE 0 END)         AS rating_blank_delivered,
  SUM(CASE WHEN delivery_days IS NULL AND order_status = 'Cancelled' THEN 1 ELSE 0 END)            AS delivery_blank_cancelled,
  SUM(CASE WHEN delivery_days IS NULL AND order_status <> 'Cancelled' THEN 1 ELSE 0 END)           AS delivery_blank_delivered,
  SUM(CASE WHEN delivery_days < 1 AND order_status <> 'Cancelled' THEN 1 ELSE 0 END)               AS delivery_below_1_delivered
FROM transactions_raw;

-- @@ B8 | B8_create_clean | Create transactions_clean (ORC table) |
DROP TABLE IF EXISTS transactions_clean;
CREATE TABLE transactions_clean STORED AS ORC AS
SELECT
  TRIM(transaction_id)  AS transaction_id,
  transaction_date,
  TRIM(customer_id)     AS customer_id,
  CASE WHEN customer_age BETWEEN 18 AND 100 THEN customer_age ELSE NULL END AS customer_age,
  CASE WHEN LOWER(TRIM(gender)) IN ('male','m')   THEN 'Male'
       WHEN LOWER(TRIM(gender)) IN ('female','f') THEN 'Female'
       WHEN LOWER(TRIM(gender)) = 'other'         THEN 'Other'
       ELSE 'Unknown' END AS gender,
  CASE WHEN city IS NULL OR TRIM(city) = '' THEN 'Unknown' ELSE INITCAP(TRIM(city)) END AS city,
  TRIM(product_category) AS product_category,
  TRIM(product)          AS product,
  CASE WHEN quantity >= 1 THEN quantity ELSE NULL END AS quantity,
  CASE WHEN unit_price > 0 THEN unit_price ELSE NULL END AS unit_price,
  CASE WHEN LOWER(TRIM(payment_method)) = 'credit card' THEN 'Credit Card'
       WHEN LOWER(TRIM(payment_method)) = 'debit card'  THEN 'Debit Card'
       WHEN LOWER(TRIM(payment_method)) = 'upi'         THEN 'UPI'
       WHEN LOWER(TRIM(payment_method)) = 'cash'        THEN 'Cash'
       WHEN LOWER(TRIM(payment_method)) = 'net banking' THEN 'Net Banking'
       ELSE 'Unknown' END AS payment_method,
  INITCAP(TRIM(order_status)) AS order_status,
  CASE WHEN customer_rating BETWEEN 1 AND 5 THEN customer_rating ELSE NULL END AS customer_rating,
  CASE WHEN LOWER(TRIM(order_status)) <> 'cancelled' AND delivery_days >= 1 THEN delivery_days ELSE NULL END AS delivery_days,
  CAST(quantity * unit_price AS DECIMAL(12,2)) AS transaction_value
FROM transactions_raw;

-- @@ B8b | B8_describe_clean | DESCRIBE transactions_clean | out,hive
DESCRIBE transactions_clean;

-- @@ B9a | B9a_clean_missing | Re-run of B2 on transactions_clean | out
SELECT
  COUNT(*) AS total_rows,
  SUM(CASE WHEN transaction_id   IS NULL OR TRIM(transaction_id)   = '' THEN 1 ELSE 0 END) AS transaction_id,
  SUM(CASE WHEN transaction_date IS NULL THEN 1 ELSE 0 END)                                  AS transaction_date,
  SUM(CASE WHEN customer_id      IS NULL OR TRIM(customer_id)      = '' THEN 1 ELSE 0 END) AS customer_id,
  SUM(CASE WHEN customer_age     IS NULL THEN 1 ELSE 0 END)                                  AS customer_age,
  SUM(CASE WHEN gender           IS NULL OR TRIM(gender)           = '' THEN 1 ELSE 0 END) AS gender,
  SUM(CASE WHEN city             IS NULL OR TRIM(city)             = '' THEN 1 ELSE 0 END) AS city,
  SUM(CASE WHEN product_category IS NULL OR TRIM(product_category) = '' THEN 1 ELSE 0 END) AS product_category,
  SUM(CASE WHEN product          IS NULL OR TRIM(product)          = '' THEN 1 ELSE 0 END) AS product,
  SUM(CASE WHEN quantity         IS NULL THEN 1 ELSE 0 END)                                  AS quantity,
  SUM(CASE WHEN unit_price       IS NULL THEN 1 ELSE 0 END)                                  AS unit_price,
  SUM(CASE WHEN payment_method   IS NULL OR TRIM(payment_method)   = '' THEN 1 ELSE 0 END) AS payment_method,
  SUM(CASE WHEN order_status     IS NULL OR TRIM(order_status)     = '' THEN 1 ELSE 0 END) AS order_status,
  SUM(CASE WHEN customer_rating  IS NULL THEN 1 ELSE 0 END)                                  AS customer_rating,
  SUM(CASE WHEN delivery_days    IS NULL THEN 1 ELSE 0 END)                                  AS delivery_days
FROM transactions_clean;

-- @@ B9b | B9b_clean_invalid | Re-run of B3 on transactions_clean | out
SELECT
  SUM(CASE WHEN customer_age IS NOT NULL AND (customer_age < 18 OR customer_age > 100) THEN 1 ELSE 0 END)   AS age_outside_18_100,
  SUM(CASE WHEN customer_rating IS NOT NULL AND (customer_rating < 1 OR customer_rating > 5) THEN 1 ELSE 0 END) AS rating_outside_1_5,
  SUM(CASE WHEN quantity < 1 THEN 1 ELSE 0 END)                                                             AS quantity_below_1,
  SUM(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END)                                                          AS price_non_positive,
  SUM(CASE WHEN delivery_days < 1 AND order_status <> 'Cancelled' THEN 1 ELSE 0 END)                        AS delivery_days_below_1_delivered
FROM transactions_clean;

-- @@ B9c | B9c_clean_distinct | Re-run of B4 on transactions_clean | out
SELECT column_name, col_value, rows_n
FROM (
  SELECT 'gender' AS column_name, CONCAT('[', gender, ']') AS col_value, COUNT(*) AS rows_n FROM transactions_clean GROUP BY gender
  UNION ALL
  SELECT 'city', CONCAT('[', city, ']'), COUNT(*) FROM transactions_clean GROUP BY city
  UNION ALL
  SELECT 'payment_method', CONCAT('[', payment_method, ']'), COUNT(*) FROM transactions_clean GROUP BY payment_method
  UNION ALL
  SELECT 'order_status', CONCAT('[', order_status, ']'), COUNT(*) FROM transactions_clean GROUP BY order_status
) d
ORDER BY column_name, rows_n DESC, col_value;

-- @@ B9d | B9d_raw_vs_clean | Raw vs clean row count | out
SELECT r.raw_rows, c.clean_rows, r.raw_rows - c.clean_rows AS rows_dropped
FROM (SELECT COUNT(*) AS raw_rows   FROM transactions_raw)   r
CROSS JOIN
     (SELECT COUNT(*) AS clean_rows FROM transactions_clean) c;

-- ############################ PART C ################################
-- All queries use transactions_clean. Revenue = Completed orders only.
-- City rankings leave out rows whose city is 'Unknown' (blank in the source)
-- so that the result has the 14 real cities.

-- @@ C1 | C1_total_revenue | C1 Total revenue | out
SELECT ROUND(SUM(transaction_value), 2) AS total_revenue_inr
FROM transactions_clean
WHERE order_status = 'Completed';

-- @@ C2a | C2a_total_transactions | C2 Total number of transactions | out
SELECT COUNT(*) AS total_transactions FROM transactions_clean;

-- @@ C2b | C2_status_split | C2 Split by order status | out
SELECT order_status,
       COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders
FROM transactions_clean
GROUP BY order_status
ORDER BY orders DESC;

-- @@ C3 | C3_category_revenue | C3 Top 10 categories by revenue | out
SELECT product_category,
       ROUND(SUM(transaction_value), 2) AS revenue_inr,
       ROUND(100.0 * SUM(transaction_value) / SUM(SUM(transaction_value)) OVER (), 2) AS pct_of_revenue
FROM transactions_clean
WHERE order_status = 'Completed'
GROUP BY product_category
ORDER BY revenue_inr DESC
LIMIT 10;

-- @@ C4 | C4_top_products | C4 Top 10 products by revenue | out
SELECT product,
       product_category,
       SUM(quantity) AS units_sold,
       ROUND(SUM(transaction_value), 2) AS revenue_inr
FROM transactions_clean
WHERE order_status = 'Completed'
GROUP BY product, product_category
ORDER BY revenue_inr DESC
LIMIT 10;

-- @@ C5 | C5_monthly_revenue | C5 Monthly revenue trend | out
SELECT DATE_FORMAT(transaction_date, 'yyyy-MM') AS year_month,
       ROUND(SUM(transaction_value), 2) AS revenue_inr
FROM transactions_clean
WHERE order_status = 'Completed'
GROUP BY DATE_FORMAT(transaction_date, 'yyyy-MM')
ORDER BY year_month;

-- @@ C6 | C6_city_revenue | C6 Revenue by city | out
SELECT city,
       ROUND(SUM(transaction_value), 2) AS revenue_inr
FROM transactions_clean
WHERE order_status = 'Completed' AND city <> 'Unknown'
GROUP BY city
ORDER BY revenue_inr DESC;

-- @@ C7 | C7_city_aov | C7 Average order value by city (Completed orders) | out
SELECT city,
       COUNT(*) AS completed_orders,
       ROUND(AVG(transaction_value), 2) AS avg_order_value_inr,
       RANK() OVER (ORDER BY SUM(transaction_value) DESC) AS revenue_rank,
       RANK() OVER (ORDER BY AVG(transaction_value) DESC) AS aov_rank
FROM transactions_clean
WHERE order_status = 'Completed' AND city <> 'Unknown'
GROUP BY city
ORDER BY avg_order_value_inr DESC;

-- @@ C8 | C8_payment_methods | C8 Payment method usage (all orders; missing kept as Unknown) | out
SELECT payment_method,
       COUNT(*) AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders
FROM transactions_clean
GROUP BY payment_method
ORDER BY orders DESC;

-- @@ C9 | C9_cancel_return_pct | C9 Cancelled and returned percentage | out
SELECT COUNT(*) AS total_orders,
       ROUND(100.0 * SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancelled_pct,
       ROUND(100.0 * SUM(CASE WHEN order_status = 'Returned'  THEN 1 ELSE 0 END) / COUNT(*), 2) AS returned_pct,
       ROUND(100.0 * SUM(CASE WHEN order_status IN ('Cancelled','Returned') THEN 1 ELSE 0 END) / COUNT(*), 2) AS combined_pct
FROM transactions_clean;

-- @@ C10 | C10_category_return_rate | C10 Return rate by category (minimum 500 orders) | out
SELECT product_category,
       COUNT(*) AS orders,
       SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
       ROUND(100.0 * SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate_pct
FROM transactions_clean
GROUP BY product_category
HAVING COUNT(*) >= 500
ORDER BY return_rate_pct DESC;

-- @@ C11 | C11_category_ratings | C11 Rating by category (missing ratings ignored) | out
SELECT product_category,
       ROUND(AVG(customer_rating), 2) AS avg_rating,
       MIN(customer_rating) AS min_rating,
       MAX(customer_rating) AS max_rating,
       COUNT(customer_rating) AS rated_orders
FROM transactions_clean
GROUP BY product_category
ORDER BY avg_rating DESC;

-- @@ C12 | C12_city_delivery | C12 Average delivery days by city (Completed + Returned) | out
SELECT city,
       ROUND(AVG(delivery_days), 2) AS avg_delivery_days,
       COUNT(delivery_days) AS delivered_orders
FROM transactions_clean
WHERE order_status IN ('Completed', 'Returned') AND delivery_days IS NOT NULL AND city <> 'Unknown'
GROUP BY city
ORDER BY avg_delivery_days DESC;

-- @@ C13 | C13_slow_cities | C13 Cities slower than the overall average | out
SELECT c.city,
       c.avg_delivery_days,
       o.overall_avg_delivery_days
FROM (
  SELECT city, ROUND(AVG(delivery_days), 2) AS avg_delivery_days
  FROM transactions_clean
  WHERE order_status IN ('Completed', 'Returned') AND delivery_days IS NOT NULL AND city <> 'Unknown'
  GROUP BY city
) c
CROSS JOIN (
  SELECT ROUND(AVG(delivery_days), 2) AS overall_avg_delivery_days
  FROM transactions_clean
  WHERE order_status IN ('Completed', 'Returned') AND delivery_days IS NOT NULL AND city <> 'Unknown'
) o
WHERE c.avg_delivery_days > o.overall_avg_delivery_days
ORDER BY c.avg_delivery_days DESC;

-- @@ C14 | C14_gender | C14 Revenue by gender | out
SELECT gender,
       COUNT(*) AS orders,
       SUM(CASE WHEN order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
       ROUND(SUM(CASE WHEN order_status = 'Completed' THEN transaction_value ELSE 0 END), 2) AS revenue_inr,
       ROUND(100.0 * SUM(CASE WHEN order_status = 'Completed' THEN transaction_value ELSE 0 END)
             / SUM(SUM(CASE WHEN order_status = 'Completed' THEN transaction_value ELSE 0 END)) OVER (), 2) AS pct_of_revenue,
       ROUND(SUM(CASE WHEN order_status = 'Completed' THEN transaction_value ELSE 0 END)
             / SUM(CASE WHEN order_status = 'Completed' THEN 1 ELSE 0 END), 2) AS avg_order_value_inr
FROM transactions_clean
GROUP BY gender
ORDER BY revenue_inr DESC;

-- @@ C15 | C15_age_groups | C15 Purchasing behaviour by age band | out
SELECT band_order,
       age_band,
       COUNT(*) AS orders,
       SUM(CASE WHEN order_status = 'Completed' THEN 1 ELSE 0 END) AS completed_orders,
       ROUND(SUM(CASE WHEN order_status = 'Completed' THEN transaction_value ELSE 0 END), 2) AS revenue_inr,
       ROUND(SUM(CASE WHEN order_status = 'Completed' THEN transaction_value ELSE 0 END)
             / SUM(CASE WHEN order_status = 'Completed' THEN 1 ELSE 0 END), 2) AS avg_order_value_inr
FROM (
  SELECT order_status, transaction_value,
         CASE WHEN customer_age IS NULL THEN 6
              WHEN customer_age <= 24 THEN 1
              WHEN customer_age <= 34 THEN 2
              WHEN customer_age <= 44 THEN 3
              WHEN customer_age <= 54 THEN 4
              ELSE 5 END AS band_order,
         CASE WHEN customer_age IS NULL THEN 'Unknown'
              WHEN customer_age <= 24 THEN '18-24'
              WHEN customer_age <= 34 THEN '25-34'
              WHEN customer_age <= 44 THEN '35-44'
              WHEN customer_age <= 54 THEN '45-54'
              ELSE '55+' END AS age_band
  FROM transactions_clean
) t
GROUP BY band_order, age_band
ORDER BY band_order;

-- @@ C16 | C16_top_customers | C16 Top 10 customers by spend (Completed orders) | out
SELECT customer_id,
       MAX(CASE WHEN city <> 'Unknown' THEN city END) AS city,
       COUNT(*) AS completed_orders,
       ROUND(SUM(transaction_value), 2) AS total_spend_inr
FROM transactions_clean
WHERE order_status = 'Completed'
GROUP BY customer_id
ORDER BY total_spend_inr DESC
LIMIT 10;

-- @@ C17 | C17_rating_vs_sales | C17 Rating vs sales per product | out
WITH rating_summary AS (
  SELECT product,
         ROUND(AVG(customer_rating), 2) AS avg_rating,
         COUNT(customer_rating) AS rated_orders
  FROM transactions_clean
  GROUP BY product
),
sales_summary AS (
  SELECT product,
         MIN(product_category) AS product_category,
         SUM(quantity) AS units_sold,
         ROUND(SUM(transaction_value), 2) AS revenue_inr
  FROM transactions_clean
  WHERE order_status = 'Completed'
  GROUP BY product
)
SELECT s.product, s.product_category, r.avg_rating, r.rated_orders, s.units_sold, s.revenue_inr
FROM sales_summary s
JOIN rating_summary r ON s.product = r.product
ORDER BY r.avg_rating DESC;

-- @@ C17b | C17b_correlation | C17 Correlation of rating with units and revenue (product level) | out
SELECT ROUND(corr(r.avg_rating, s.units_sold), 4)  AS corr_rating_units,
       ROUND(corr(r.avg_rating, s.revenue_inr), 4) AS corr_rating_revenue
FROM (SELECT product, AVG(customer_rating) AS avg_rating
      FROM transactions_clean GROUP BY product) r
JOIN (SELECT product, SUM(quantity) AS units_sold, SUM(transaction_value) AS revenue_inr
      FROM transactions_clean WHERE order_status = 'Completed' GROUP BY product) s
  ON r.product = s.product;

-- @@ C18 | C18_high_volume_low_revenue | C18 High units, below-average revenue | out
SELECT p.product,
       SUM(p.quantity) AS units_sold,
       ROUND(SUM(p.transaction_value), 2) AS revenue_inr,
       ROUND(t.avg_units, 2) AS cutoff_avg_units,
       ROUND(t.avg_revenue, 2) AS cutoff_avg_revenue
FROM transactions_clean p
CROSS JOIN (
  SELECT AVG(units) AS avg_units, AVG(revenue) AS avg_revenue
  FROM (SELECT product, SUM(quantity) AS units, SUM(transaction_value) AS revenue
        FROM transactions_clean WHERE order_status = 'Completed' GROUP BY product) x
) t
WHERE p.order_status = 'Completed'
GROUP BY p.product, t.avg_units, t.avg_revenue
HAVING CAST(SUM(p.quantity) AS DOUBLE) > t.avg_units AND SUM(p.transaction_value) < t.avg_revenue
ORDER BY units_sold DESC;

-- @@ C19 | C19_high_revenue_low_volume | C19 Above-average revenue, below-average units | out
SELECT p.product,
       SUM(p.quantity) AS units_sold,
       ROUND(SUM(p.transaction_value), 2) AS revenue_inr,
       ROUND(t.avg_units, 2) AS cutoff_avg_units,
       ROUND(t.avg_revenue, 2) AS cutoff_avg_revenue
FROM transactions_clean p
CROSS JOIN (
  SELECT AVG(units) AS avg_units, AVG(revenue) AS avg_revenue
  FROM (SELECT product, SUM(quantity) AS units, SUM(transaction_value) AS revenue
        FROM transactions_clean WHERE order_status = 'Completed' GROUP BY product) x
) t
WHERE p.order_status = 'Completed'
GROUP BY p.product, t.avg_units, t.avg_revenue
HAVING SUM(p.transaction_value) > t.avg_revenue AND CAST(SUM(p.quantity) AS DOUBLE) < t.avg_units
ORDER BY revenue_inr DESC;

-- @@ C20a | C20a_best_month | C20 Highest revenue month overall | out
SELECT DATE_FORMAT(transaction_date, 'yyyy-MM') AS year_month,
       ROUND(SUM(transaction_value), 2) AS revenue_inr
FROM transactions_clean
WHERE order_status = 'Completed'
GROUP BY DATE_FORMAT(transaction_date, 'yyyy-MM')
ORDER BY revenue_inr DESC
LIMIT 1;

-- @@ C20b | C20b_best_month_per_year | C20 Highest month within each year | out
SELECT yr, year_month, revenue_inr
FROM (
  SELECT yr, year_month, revenue_inr,
         RANK() OVER (PARTITION BY yr ORDER BY revenue_inr DESC) AS rk
  FROM (
    SELECT YEAR(transaction_date) AS yr,
           DATE_FORMAT(transaction_date, 'yyyy-MM') AS year_month,
           ROUND(SUM(transaction_value), 2) AS revenue_inr
    FROM transactions_clean
    WHERE order_status = 'Completed'
    GROUP BY YEAR(transaction_date), DATE_FORMAT(transaction_date, 'yyyy-MM')
  ) m
) r
WHERE rk = 1
ORDER BY yr;

-- ############################ PART D ################################
-- Charts V1-V5 use the exports of C5, C3, C6, C8 and C2b.
-- V6 uses the export of C10 (return rate by category). D1 (month-over-month change) supports C20.

-- @@ D1 | D1_mom_change | D1 Month-over-month revenue change (supports C20 and V1) | out
SELECT year_month,
       revenue_inr,
       ROUND(100.0 * (revenue_inr - prev_revenue) / prev_revenue, 2) AS mom_change_pct
FROM (
  SELECT year_month, revenue_inr,
         LAG(revenue_inr) OVER (ORDER BY year_month) AS prev_revenue
  FROM (
    SELECT DATE_FORMAT(transaction_date, 'yyyy-MM') AS year_month,
           ROUND(SUM(transaction_value), 2) AS revenue_inr
    FROM transactions_clean
    WHERE order_status = 'Completed'
    GROUP BY DATE_FORMAT(transaction_date, 'yyyy-MM')
  ) m
) t
ORDER BY year_month;

-- ####################### BIG DATA PERSPECTIVE ########################

-- @@ E1 | E1_explain_city_revenue | EXPLAIN plan of the C6 query | out,hive
EXPLAIN
SELECT city, ROUND(SUM(transaction_value), 2) AS revenue_inr
FROM transactions_clean
WHERE order_status = 'Completed' AND city <> 'Unknown'
GROUP BY city
ORDER BY revenue_inr DESC;

-- @@ E2 | E2_explain_join | EXPLAIN plan of the C17 join | out,hive
EXPLAIN
SELECT s.product, r.avg_rating, s.revenue_inr
FROM (SELECT product, SUM(transaction_value) AS revenue_inr
      FROM transactions_clean WHERE order_status = 'Completed' GROUP BY product) s
JOIN (SELECT product, AVG(customer_rating) AS avg_rating
      FROM transactions_clean GROUP BY product) r
  ON s.product = r.product;

-- @@ E3 | E3_describe_formatted_clean | DESCRIBE FORMATTED transactions_clean (ORC) | out,hive
DESCRIBE FORMATTED transactions_clean;
-- End of script
