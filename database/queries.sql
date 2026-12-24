-- Business Analytics SQL Queries for Retail Sales Intelligence Platform
-- Compatible with SQLite 3

-- 1. Executive KPI Summary (valid completed sales)
-- Computes total revenue, distinct orders, identified customers, products, units, and AOV.
SELECT
    ROUND(SUM(Revenue), 2) AS total_revenue,
    COUNT(DISTINCT InvoiceNo) AS total_orders,
    COUNT(DISTINCT CASE WHEN HasCustomerID = 1 THEN CustomerID END) AS total_customers,
    COUNT(DISTINCT StockCode) AS total_products,
    SUM(Quantity) AS total_quantity,
    ROUND(SUM(Revenue) * 1.0 / NULLIF(COUNT(DISTINCT InvoiceNo), 0), 2) AS average_order_value
FROM transactions_clean;

-- 2. Monthly Sales Trend with Month-over-Month Growth (%)
WITH monthly AS (
    SELECT
        YearMonth,
        ROUND(SUM(Revenue), 2) AS revenue,
        COUNT(DISTINCT InvoiceNo) AS orders,
        SUM(Quantity) AS quantity,
        COUNT(DISTINCT CASE WHEN HasCustomerID = 1 THEN CustomerID END) AS customers
    FROM transactions_clean
    GROUP BY YearMonth
)
SELECT
    YearMonth,
    revenue,
    orders,
    quantity,
    customers,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY YearMonth)) * 100.0 /
        NULLIF(LAG(revenue) OVER (ORDER BY YearMonth), 0),
        2
    ) AS mom_growth_pct
FROM monthly
ORDER BY YearMonth;

-- 3. Daily Sales Trend
SELECT
    SaleDate,
    ROUND(SUM(Revenue), 2) AS revenue,
    COUNT(DISTINCT InvoiceNo) AS orders,
    SUM(Quantity) AS quantity
FROM transactions_clean
GROUP BY SaleDate
ORDER BY SaleDate;

-- 4. Yearly Sales Summary
SELECT
    Year,
    ROUND(SUM(Revenue), 2) AS revenue,
    COUNT(DISTINCT InvoiceNo) AS orders,
    SUM(Quantity) AS quantity,
    COUNT(DISTINCT CASE WHEN HasCustomerID = 1 THEN CustomerID END) AS customers
FROM transactions_clean
GROUP BY Year
ORDER BY Year;

-- 5. Top 10 Merchandise Products by Revenue (excluding non-product fees)
SELECT
    StockCode,
    MAX(Description) AS Description,
    ROUND(SUM(Revenue), 2) AS revenue,
    SUM(Quantity) AS quantity_sold,
    COUNT(DISTINCT InvoiceNo) AS order_count,
    ROUND(AVG(UnitPrice), 2) AS avg_unit_price
FROM transactions_clean
WHERE IsNonProductCode = 0
GROUP BY StockCode
ORDER BY revenue DESC
LIMIT 10;

-- 6. Lowest-Performing Merchandise Products by Revenue (excluding non-product fees)
SELECT
    StockCode,
    MAX(Description) AS Description,
    ROUND(SUM(Revenue), 2) AS revenue,
    SUM(Quantity) AS quantity_sold,
    COUNT(DISTINCT InvoiceNo) AS order_count
FROM transactions_clean
WHERE IsNonProductCode = 0
GROUP BY StockCode
ORDER BY revenue ASC
LIMIT 10;

-- 7. Top 10 Cancelled / Returned Products by Return Value
SELECT
    StockCode,
    MAX(Description) AS Description,
    COUNT(DISTINCT InvoiceNo) AS cancelled_invoices,
    SUM(ReturnQuantity) AS returned_quantity,
    ROUND(SUM(ReturnValue), 2) AS return_value
FROM transactions_cancelled
GROUP BY StockCode
ORDER BY return_value DESC
LIMIT 10;

-- 8. Top 10 Identified Customers by Revenue
SELECT
    CustomerID,
    Country,
    COUNT(DISTINCT InvoiceNo) AS order_count,
    SUM(Quantity) AS total_quantity,
    ROUND(SUM(Revenue), 2) AS total_revenue,
    ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT InvoiceNo), 2) AS avg_order_value
FROM transactions_clean
WHERE HasCustomerID = 1
GROUP BY CustomerID, Country
ORDER BY total_revenue DESC
LIMIT 10;

-- 9. Repeat vs One-Time Customers
WITH customer_orders AS (
    SELECT
        CustomerID,
        COUNT(DISTINCT InvoiceNo) AS order_count,
        SUM(Revenue) AS total_revenue
    FROM transactions_clean
    WHERE HasCustomerID = 1
    GROUP BY CustomerID
)
SELECT
    CASE WHEN order_count > 1 THEN 'Repeat Customer' ELSE 'One-Time Customer' END AS customer_type,
    COUNT(*) AS customer_count,
    ROUND(SUM(total_revenue), 2) AS total_revenue,
    ROUND(AVG(total_revenue), 2) AS avg_revenue_per_customer
FROM customer_orders
GROUP BY customer_type;

-- 10. Top 10 Countries by Revenue
SELECT
    Country,
    ROUND(SUM(Revenue), 2) AS total_revenue,
    COUNT(DISTINCT InvoiceNo) AS total_orders,
    COUNT(DISTINCT CASE WHEN HasCustomerID = 1 THEN CustomerID END) AS unique_customers,
    SUM(Quantity) AS total_quantity,
    ROUND(SUM(Revenue) * 100.0 / (SELECT SUM(Revenue) FROM transactions_clean), 2) AS revenue_share_pct
FROM transactions_clean
GROUP BY Country
ORDER BY total_revenue DESC
LIMIT 10;

-- 11. Cancellation Summary by Country
SELECT
    Country,
    COUNT(DISTINCT InvoiceNo) AS cancelled_invoices,
    SUM(ReturnQuantity) AS returned_quantity,
    ROUND(SUM(ReturnValue), 2) AS return_value
FROM transactions_cancelled
GROUP BY Country
ORDER BY return_value DESC
LIMIT 10;

-- 12. Sales by Day of Week
SELECT
    DayOfWeek,
    ROUND(SUM(Revenue), 2) AS total_revenue,
    COUNT(DISTINCT InvoiceNo) AS total_orders
FROM transactions_clean
GROUP BY DayOfWeek
ORDER BY total_revenue DESC;
