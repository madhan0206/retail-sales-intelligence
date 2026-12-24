-- Schema for Retail Sales Intelligence & Business Insights Platform (SQLite)
-- Uses separate tables for valid completed sales and cancelled/returned orders
-- so cancellations are never silently treated as normal sales.

DROP TABLE IF EXISTS transactions_clean;
DROP TABLE IF EXISTS transactions_cancelled;
DROP TABLE IF EXISTS cleaning_audit;

CREATE TABLE transactions_clean (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    InvoiceNo TEXT NOT NULL,
    StockCode TEXT NOT NULL,
    Description TEXT NOT NULL,
    Quantity INTEGER NOT NULL CHECK (Quantity > 0),
    InvoiceDate TEXT NOT NULL,
    SaleDate TEXT NOT NULL,
    UnitPrice REAL NOT NULL CHECK (UnitPrice > 0),
    Revenue REAL NOT NULL,
    CustomerID TEXT,
    HasCustomerID INTEGER NOT NULL CHECK (HasCustomerID IN (0, 1)),
    Country TEXT NOT NULL,
    IsCancelled INTEGER NOT NULL CHECK (IsCancelled = 0),
    IsNonProductCode INTEGER NOT NULL CHECK (IsNonProductCode IN (0, 1)),
    Year INTEGER NOT NULL,
    Month INTEGER NOT NULL,
    YearMonth TEXT NOT NULL,
    Week INTEGER NOT NULL,
    DayOfWeek TEXT NOT NULL,
    Hour INTEGER NOT NULL
);

CREATE TABLE transactions_cancelled (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    InvoiceNo TEXT NOT NULL,
    StockCode TEXT NOT NULL,
    Description TEXT NOT NULL,
    Quantity INTEGER NOT NULL CHECK (Quantity < 0),
    ReturnQuantity INTEGER NOT NULL CHECK (ReturnQuantity > 0),
    InvoiceDate TEXT NOT NULL,
    SaleDate TEXT NOT NULL,
    UnitPrice REAL NOT NULL CHECK (UnitPrice > 0),
    Revenue REAL NOT NULL,
    ReturnValue REAL NOT NULL CHECK (ReturnValue > 0),
    CustomerID TEXT,
    HasCustomerID INTEGER NOT NULL CHECK (HasCustomerID IN (0, 1)),
    Country TEXT NOT NULL,
    IsCancelled INTEGER NOT NULL CHECK (IsCancelled = 1),
    IsNonProductCode INTEGER NOT NULL CHECK (IsNonProductCode IN (0, 1)),
    Year INTEGER NOT NULL,
    Month INTEGER NOT NULL,
    YearMonth TEXT NOT NULL,
    Week INTEGER NOT NULL,
    DayOfWeek TEXT NOT NULL,
    Hour INTEGER NOT NULL
);

CREATE TABLE cleaning_audit (
    metric_name TEXT PRIMARY KEY,
    metric_value TEXT NOT NULL
);

-- Indexes for fast dashboard filtering and grouping
CREATE INDEX IF NOT EXISTS idx_clean_saledate ON transactions_clean(SaleDate);
CREATE INDEX IF NOT EXISTS idx_clean_yearmonth ON transactions_clean(YearMonth);
CREATE INDEX IF NOT EXISTS idx_clean_country ON transactions_clean(Country);
CREATE INDEX IF NOT EXISTS idx_clean_stockcode ON transactions_clean(StockCode);
CREATE INDEX IF NOT EXISTS idx_clean_customerid ON transactions_clean(CustomerID);
CREATE INDEX IF NOT EXISTS idx_clean_invoiceno ON transactions_clean(InvoiceNo);

CREATE INDEX IF NOT EXISTS idx_cancel_saledate ON transactions_cancelled(SaleDate);
CREATE INDEX IF NOT EXISTS idx_cancel_yearmonth ON transactions_cancelled(YearMonth);
CREATE INDEX IF NOT EXISTS idx_cancel_stockcode ON transactions_cancelled(StockCode);
CREATE INDEX IF NOT EXISTS idx_cancel_country ON transactions_cancelled(Country);
