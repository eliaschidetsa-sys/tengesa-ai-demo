
import streamlit as st
import pandas as pd
import plotly.express as px

from database import connect, create_tables, seed_demo_data

st.set_page_config(
    page_title="Reports | Tengesa AI",
    page_icon="📊",
    layout="wide"
)

create_tables()
seed_demo_data()
st.warning("Public demo: use sample information only. All visitors share this demo data.")

# --------------------------------
# DATABASE
# --------------------------------

def get_report_data():

    conn = connect()

    sales = pd.read_sql_query(
        "SELECT * FROM sales ORDER BY date DESC",
        conn
    )

    expenses = pd.read_sql_query(
        "SELECT * FROM expenses ORDER BY date DESC",
        conn
    )

    products = pd.read_sql_query(
        "SELECT * FROM products ORDER BY name",
        conn
    )

    conn.close()

    return sales, expenses, products


sales, expenses, products = get_report_data()


# --------------------------------
# PAGE HEADER
# --------------------------------

st.title("📊 Business Reports")
st.caption(
    "Understand your financial performance and make "
    "better business decisions using your business data."
)

st.divider()


# --------------------------------
# DATA PREPARATION
# --------------------------------

# --------------------------------
# DATA PREPARATION
# --------------------------------

if not sales.empty:

    sales["date"] = pd.to_datetime(
        sales["date"],
        errors="coerce",
        format="mixed"
    )

    sales = sales.dropna(subset=["date"]).copy()

    sales["buying_price_at_sale"] = (
        pd.to_numeric(
            sales["buying_price_at_sale"],
            errors="coerce"
        ).fillna(0)
    )

    sales["quantity"] = pd.to_numeric(
        sales["quantity"], errors="coerce"
    ).fillna(0)

    sales["total"] = pd.to_numeric(
        sales["total"], errors="coerce"
    ).fillna(0)

    sales["gross_profit"] = (
        sales["total"]
        - sales["quantity"] * sales["buying_price_at_sale"]
    )

    sales["month"] = sales["date"].dt.to_period("M").astype(str)


if not expenses.empty:

    expenses["date"] = pd.to_datetime(
        expenses["date"],
        errors="coerce",
        format="mixed"
    )

    expenses = expenses.dropna(subset=["date"]).copy()

    expenses["amount"] = pd.to_numeric(
        expenses["amount"],
        errors="coerce"
    ).fillna(0)

    expenses["month"] = (
        expenses["date"].dt.to_period("M").astype(str)
    )

# --------------------------------
# FINANCIAL CALCULATIONS
# --------------------------------

total_revenue = (
    sales["total"].sum()
    if not sales.empty else 0
)

total_cost = (
    (
        sales["quantity"]
        * sales["buying_price_at_sale"]
    ).sum()
    if not sales.empty else 0
)

gross_profit = total_revenue - total_cost

total_expenses = (
    expenses["amount"].sum()
    if not expenses.empty else 0
)

net_profit = gross_profit - total_expenses

profit_margin = (
    (net_profit / total_revenue) * 100
    if total_revenue else 0
)

total_transactions = len(sales)

total_units = (
    sales["quantity"].sum()
    if not sales.empty else 0
)


# --------------------------------
# FINANCIAL OVERVIEW
# --------------------------------

st.subheader("Financial Overview")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Revenue",
    f"${total_revenue:,.2f}"
)

c2.metric(
    "Gross Profit",
    f"${gross_profit:,.2f}"
)

c3.metric(
    "Total Expenses",
    f"${total_expenses:,.2f}"
)

c4.metric(
    "Net Profit",
    f"${net_profit:,.2f}"
)

c1, c2, c3 = st.columns(3)

c1.metric(
    "Profit Margin",
    f"{profit_margin:.1f}%"
)

c2.metric(
    "Transactions",
    f"{total_transactions:,}"
)

c3.metric(
    "Units Sold",
    f"{total_units:,}"
)

st.divider()



# --------------------------------
# DATE FILTER
# --------------------------------

# --------------------------------
# DATE FILTER
# --------------------------------

st.subheader("Report Period")

# Convert dates safely
sales_dates = pd.to_datetime(
    sales["date"], errors="coerce", format="mixed"
)

expense_dates = pd.to_datetime(
    expenses["date"], errors="coerce", format="mixed"
)

# Create clean date-only columns
sales["_report_date"] = sales_dates.map(
    lambda x: x.date() if pd.notna(x) else None
)

expenses["_report_date"] = expense_dates.map(
    lambda x: x.date() if pd.notna(x) else None
)

# Collect available dates
all_dates = (
    sales["_report_date"].dropna().tolist()
    + expenses["_report_date"].dropna().tolist()
)

if all_dates:

    min_date = min(all_dates)
    max_date = max(all_dates)

    selected_dates = st.date_input(
        "Select reporting period",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:

        start_date, end_date = selected_dates

        filtered_sales = sales[
            sales["_report_date"].apply(
                lambda x: x is not None and start_date <= x <= end_date
            )
        ].copy()

        filtered_expenses = expenses[
            expenses["_report_date"].apply(
                lambda x: x is not None and start_date <= x <= end_date
            )
        ].copy()

    else:
        filtered_sales = sales.copy()
        filtered_expenses = expenses.copy()

else:

    filtered_sales = sales.copy()
    filtered_expenses = expenses.copy()

    st.info("No financial transactions are available yet.")

# --------------------------------
# PERIOD FINANCIAL SUMMARY
# --------------------------------

period_revenue = (
    filtered_sales["total"].sum()
    if not filtered_sales.empty else 0
)

period_cost = (
    (
        filtered_sales["quantity"]
        * filtered_sales["buying_price_at_sale"]
    ).sum()
    if not filtered_sales.empty else 0
)

period_gross_profit = period_revenue - period_cost

period_expenses = (
    filtered_expenses["amount"].sum()
    if not filtered_expenses.empty else 0
)

period_net_profit = period_gross_profit - period_expenses

st.subheader("Selected Period Performance")

p1, p2, p3 = st.columns(3)

p1.metric("Period Revenue", f"${period_revenue:,.2f}")
p2.metric("Period Expenses", f"${period_expenses:,.2f}")
p3.metric("Period Net Profit", f"${period_net_profit:,.2f}")

st.divider()


# --------------------------------
# REVENUE TREND
# --------------------------------

st.subheader("Revenue Analytics")

if not filtered_sales.empty:

    daily_revenue = (
        filtered_sales
        .groupby(filtered_sales["date"].dt.date)["total"]
        .sum()
        .reset_index()
    )

    daily_revenue.columns = ["Date", "Revenue"]

    fig = px.area(
        daily_revenue,
        x="Date",
        y="Revenue",
        title="Revenue Over Time",
        markers=True,
        template="plotly_dark"
    )

    fig.update_layout(height=380)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

else:
    st.info("No sales data exists for this reporting period.")


# --------------------------------
# MONTHLY PERFORMANCE
# --------------------------------

st.subheader("Monthly Financial Performance")

if not filtered_sales.empty:

    monthly_sales = (
        filtered_sales
        .assign(
            Month=filtered_sales["date"].dt.to_period("M").astype(str)
        )
        .groupby("Month")
        .agg(
            Revenue=("total", "sum"),
            Cost=("buying_price_at_sale", "sum")
        )
        .reset_index()
    )

    monthly_sales["Gross Profit"] = (
        monthly_sales["Revenue"]
        - (
            filtered_sales
            .assign(
                Month=filtered_sales["date"].dt.to_period("M").astype(str),
                Cost=filtered_sales["quantity"] * filtered_sales["buying_price_at_sale"]
            )
            .groupby("Month")["Cost"]
            .sum()
            .reindex(monthly_sales["Month"])
            .values
        )
    )

    if not filtered_expenses.empty:

        monthly_expenses = (
            filtered_expenses
            .assign(
                Month=filtered_expenses["date"].dt.to_period("M").astype(str)
            )
            .groupby("Month")["amount"]
            .sum()
        )

        monthly_sales["Expenses"] = (
            monthly_sales["Month"]
            .map(monthly_expenses)
            .fillna(0)
        )

    else:
        monthly_sales["Expenses"] = 0

    monthly_sales["Net Profit"] = (
        monthly_sales["Gross Profit"]
        - monthly_sales["Expenses"]
    )

    fig = px.bar(
        monthly_sales,
        x="Month",
        y=["Revenue", "Gross Profit", "Net Profit"],
        barmode="group",
        title="Monthly Business Performance",
        template="plotly_dark"
    )

    fig.update_layout(height=400)

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        monthly_sales.round(2),
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("Monthly performance will appear after sales are recorded.")


st.divider()


# --------------------------------
# EXPENSE ANALYSIS
# --------------------------------

st.subheader("Expense Analysis")

if not filtered_expenses.empty:

    expense_summary = (
        filtered_expenses
        .groupby("description")["amount"]
        .sum()
        .reset_index()
        .sort_values("amount", ascending=False)
    )

    col1, col2 = st.columns(2)

    with col1:

        fig = px.pie(
            expense_summary,
            names="description",
            values="amount",
            title="Expense Distribution",
            hole=0.55,
            template="plotly_dark"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        st.dataframe(
            expense_summary,
            use_container_width=True,
            hide_index=True
        )

else:
    st.info("No expenses recorded for this reporting period.")


# --------------------------------
# PRODUCT PERFORMANCE
# --------------------------------

st.subheader("Product Performance")

if not filtered_sales.empty:

    product_performance = (
        filtered_sales
        .groupby("product_id")
        .agg(
            Units_Sold=("quantity", "sum"),
            Revenue=("total", "sum"),
            Gross_Profit=("gross_profit", "sum")
        )
        .reset_index()
    )

    product_performance = product_performance.merge(
        products[["id", "name"]],
        left_on="product_id",
        right_on="id",
        how="left"
    )

    product_performance = product_performance[
        ["name", "Units_Sold", "Revenue", "Gross_Profit"]
    ]

    product_performance = product_performance.sort_values(
        "Revenue",
        ascending=False
    )

    fig = px.bar(
        product_performance.head(10),
        x="Revenue",
        y="name",
        orientation="h",
        title="Top 10 Products by Revenue",
        template="plotly_dark"
    )

    fig.update_layout(
        height=400,
        yaxis={"categoryorder": "total ascending"}
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    st.dataframe(
        product_performance.round(2),
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("Product performance will appear after sales are recorded.")


st.divider()


# --------------------------------
# DOWNLOAD REPORTS
# --------------------------------

st.subheader("Export Business Reports")

col1, col2 = st.columns(2)

with col1:

    if not filtered_sales.empty:

        sales_csv = filtered_sales.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Download Sales Report",
            data=sales_csv,
            file_name="tengesa_sales_report.csv",
            mime="text/csv",
            use_container_width=True
        )

with col2:

    if not filtered_expenses.empty:

        expenses_csv = filtered_expenses.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            "Download Expenses Report",
            data=expenses_csv,
            file_name="tengesa_expenses_report.csv",
            mime="text/csv",
            use_container_width=True
        )

# --------------------------------
# FINANCIAL SUMMARY EXPORT
# --------------------------------

summary = pd.DataFrame({
    "Metric": [
        "Revenue",
        "Cost of Goods Sold",
        "Gross Profit",
        "Operating Expenses",
        "Net Profit",
        "Profit Margin",
        "Transactions",
        "Units Sold"
    ],
    "Value": [
        period_revenue,
        period_cost,
        period_gross_profit,
        period_expenses,
        period_net_profit,
        f"{(period_net_profit / period_revenue * 100) if period_revenue else 0:.2f}%",
        len(filtered_sales),
        filtered_sales["quantity"].sum() if not filtered_sales.empty else 0
    ]
})

st.download_button(
    "Download Financial Summary",
    data=summary.to_csv(index=False).encode("utf-8"),
    file_name="tengesa_financial_summary.csv",
    mime="text/csv",
    use_container_width=True
)

st.caption(
    "Tengesa AI | Intelligent Business Reporting"
)
