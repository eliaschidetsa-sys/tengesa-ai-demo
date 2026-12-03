
import pandas as pd
from database import connect
import math


def get_product_performance():
    conn = connect()

    query = """
        SELECT
            p.id,
            p.name,
            COALESCE(SUM(s.quantity), 0) AS units_sold,
            COALESCE(SUM(s.total), 0) AS revenue,
            COALESCE(
                SUM(s.quantity * s.buying_price_at_sale), 0
            ) AS cost,
            COALESCE(
                SUM(
                    s.total -
                    (s.quantity * s.buying_price_at_sale)
                ), 0
            ) AS gross_profit,
            p.quantity AS stock
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id
        GROUP BY p.id, p.name, p.quantity
        ORDER BY units_sold DESC
    """

    data = pd.read_sql_query(query, conn)
    conn.close()

    return data


def get_low_stock():
    conn = connect()

    data = pd.read_sql_query("""
        SELECT name, quantity
        FROM products
        WHERE quantity <= 5
        ORDER BY quantity ASC
    """, conn)

    conn.close()
    return data


def get_business_summary():
    conn = connect()

    sales = pd.read_sql_query("""
        SELECT COALESCE(SUM(total), 0) AS revenue
        FROM sales
    """, conn)

    expenses = pd.read_sql_query("""
        SELECT COALESCE(SUM(amount), 0) AS expenses
        FROM expenses
    """, conn)

    costs = pd.read_sql_query("""
        SELECT COALESCE(
            SUM(quantity * buying_price_at_sale), 0
        ) AS cost
        FROM sales
    """, conn)

    conn.close()

    revenue = float(sales.iloc[0]["revenue"])
    expense = float(expenses.iloc[0]["expenses"])
    cost = float(costs.iloc[0]["cost"])

    gross_profit = revenue - cost
    net_profit = gross_profit - expense

    return {
        "revenue": revenue,
        "cost": cost,
        "expenses": expense,
        "gross_profit": gross_profit,
        "net_profit": net_profit
    }


def get_sales_trend():
    conn = connect()

    data = pd.read_sql_query("""
        SELECT
            DATE(date) AS sale_date,
            SUM(total) AS revenue
        FROM sales
        GROUP BY DATE(date)
        ORDER BY sale_date
    """, conn)

    conn.close()
    return data


def get_stock_forecast():
    conn = connect()

    data = pd.read_sql_query("""
        SELECT
            p.id,
            p.name,
            p.quantity AS current_stock,
            COALESCE(
                SUM(
                    CASE
                        WHEN DATE(s.date) >= DATE('now', '-30 days')
                        THEN s.quantity
                        ELSE 0
                    END
                ), 0
            ) AS units_sold_30_days
        FROM products p
        LEFT JOIN sales s ON p.id = s.product_id
        GROUP BY p.id, p.name, p.quantity
        ORDER BY units_sold_30_days DESC
    """, conn)

    conn.close()

    if data.empty:
        return data

    # Estimate daily sales over the last 30 days
    data["average_daily_sales"] = (
        data["units_sold_30_days"] / 30
    )

    def calculate_days_remaining(row):
        if row["average_daily_sales"] <= 0:
            return None

        return round(
            row["current_stock"] / row["average_daily_sales"], 1
        )

    data["estimated_days_remaining"] = data.apply(
        calculate_days_remaining,
        axis=1
    )

    # Aim to maintain 14 days of stock
    data["target_stock"] = data["average_daily_sales"].apply(
        lambda sales: math.ceil(sales * 14)
    )

    data["recommended_order"] = (
        data["target_stock"] - data["current_stock"]
    ).clip(lower=0)

    def determine_status(row):
        days = row["estimated_days_remaining"]

        if row["average_daily_sales"] <= 0:
            return "Insufficient sales data"

        if days <= 3:
            return "URGENT"

        if days <= 7:
            return "RESTOCK SOON"

        if row["recommended_order"] > 0:
            return "PLAN RESTOCK"

        return "HEALTHY"

    data["stock_status"] = data.apply(
        determine_status,
        axis=1
    )

    return data
