
import streamlit as st
import pandas as pd
import plotly.express as px

from database import connect, create_tables, seed_demo_data

st.set_page_config(
    page_title="Sales | Tengesa AI",
    page_icon="💰",
    layout="wide"
)

create_tables()
seed_demo_data()
st.warning("Public demo: use sample information only. All visitors share this demo data.")

# -----------------------------
# DATABASE
# -----------------------------

def get_sales_data():
    conn = connect()

    sales = pd.read_sql_query(
        "SELECT * FROM sales ORDER BY date DESC",
        conn
    )

    products = pd.read_sql_query(
        "SELECT * FROM products ORDER BY name",
        conn
    )

    conn.close()

    return sales, products


def record_sale(product_id, quantity, unit_price, buying_price):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT quantity, name FROM products WHERE id = ?",
        (product_id,)
    )

    product = cursor.fetchone()

    if product is None:
        conn.close()
        return False, "Product not found."

    stock, product_name = product

    if quantity > stock:
        conn.close()
        return False, "Insufficient stock."

    total = quantity * unit_price

    cursor.execute("""
        INSERT INTO sales (
            product_id,
            quantity,
            unit_price,
            total,
            buying_price_at_sale
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        product_id,
        quantity,
        unit_price,
        total,
        buying_price
    ))

    cursor.execute("""
        UPDATE products
        SET quantity = quantity - ?
        WHERE id = ?
    """, (quantity, product_id))

    conn.commit()
    conn.close()

    return True, f"Sale recorded: {product_name}"


# -----------------------------
# PAGE HEADER
# -----------------------------

st.title("💰 Sales Intelligence")
st.caption(
    "Monitor revenue, analyse sales performance "
    "and manage business transactions."
)

sales, products = get_sales_data()

# -----------------------------
# SALES CALCULATIONS
# -----------------------------

if not sales.empty:

    sales["date"] = pd.to_datetime(
        sales["date"],
        errors="coerce"
    )

    sales = sales.dropna(subset=["date"])

    sales["profit"] = (
        sales["total"]
        - sales["quantity"] * sales["buying_price_at_sale"].fillna(0)
    )

    revenue = sales["total"].sum()
    profit = sales["profit"].sum()
    transactions = len(sales)
    units_sold = sales["quantity"].sum()

    average_sale = (
        revenue / transactions if transactions else 0
    )

else:
    revenue = 0
    profit = 0
    transactions = 0
    units_sold = 0
    average_sale = 0


# -----------------------------
# KPI SECTION
# -----------------------------

st.subheader("Business Performance")

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Revenue", f"${revenue:,.2f}")
c2.metric("Gross Profit", f"${profit:,.2f}")
c3.metric("Transactions", f"{transactions:,}")
c4.metric("Units Sold", f"{units_sold:,}")

st.divider()


# -----------------------------
# REVENUE ANALYTICS
# -----------------------------

st.subheader("Revenue Analytics")

if not sales.empty:

    daily = (
        sales.groupby(sales["date"].dt.date)["total"]
        .sum()
        .reset_index()
    )

    daily.columns = ["Date", "Revenue"]

    col1, col2 = st.columns([2, 1])

    with col1:

        fig = px.area(
            daily,
            x="Date",
            y="Revenue",
            title="Daily Revenue Trend",
            markers=True,
            template="plotly_dark"
        )

        fig.update_layout(height=350)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        st.metric("Average Sale", f"${average_sale:,.2f}")

        margin = (
            profit / revenue * 100 if revenue else 0
        )

        st.metric("Gross Margin", f"{margin:.1f}%")

        st.metric("Gross Profit", f"${profit:,.2f}")

else:
    st.info("Record your first sale to activate sales analytics.")


st.divider()


# -----------------------------
# PRODUCT PERFORMANCE
# -----------------------------

st.subheader("Product Performance")

if not sales.empty:

    conn = connect()

    performance = pd.read_sql_query("""
        SELECT
            p.name,
            SUM(s.quantity) AS units_sold,
            SUM(s.total) AS revenue
        FROM sales s
        JOIN products p ON s.product_id = p.id
        GROUP BY p.id, p.name
        ORDER BY revenue DESC
    """, conn)

    conn.close()

    if not performance.empty:

        col1, col2 = st.columns(2)

        with col1:

            fig = px.bar(
                performance.head(10),
                x="revenue",
                y="name",
                orientation="h",
                title="Top Products by Revenue",
                template="plotly_dark"
            )

            fig.update_layout(
                height=350,
                yaxis={"categoryorder": "total ascending"}
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with col2:

            st.dataframe(
                performance,
                use_container_width=True,
                hide_index=True
            )

else:
    st.info("Product performance will appear here after sales are recorded.")


st.divider()


# -----------------------------
# RECORD SALE
# -----------------------------

st.subheader("Record a New Sale")

if products.empty:

    st.warning("Add products to your inventory first.")

else:

    available = products[products["quantity"] > 0]

    if available.empty:

        st.warning("No products currently have available stock.")

    else:

        with st.form("sales_form"):

            selected_name = st.selectbox(
                "Select Product",
                available["name"].tolist()
            )

            selected = available[
                available["name"] == selected_name
            ].iloc[0]

            col1, col2 = st.columns(2)

            with col1:

                st.write(
                    f"Available stock: {int(selected['quantity'])}"
                )

                quantity = st.number_input(
                    "Quantity",
                    min_value=1,
                    max_value=int(selected["quantity"]),
                    value=1
                )

            with col2:

                unit_price = st.number_input(
                    "Selling Price per Unit",
                    min_value=0.01,
                    value=float(selected["selling_price"]),
                    step=0.50
                )

            st.info(
                f"Total Sale: ${quantity * unit_price:,.2f}"
            )

            submitted = st.form_submit_button(
                "Record Sale",
                use_container_width=True
            )

            if submitted:

                success, message = record_sale(
                    int(selected["id"]),
                    int(quantity),
                    float(unit_price),
                    float(selected["buying_price"])
                )

                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)


st.divider()


# -----------------------------
# TRANSACTION HISTORY
# -----------------------------

st.subheader("Transaction History")

if not sales.empty:

    conn = connect()

    history = pd.read_sql_query("""
        SELECT
            s.id AS Sale_ID,
            p.name AS Product,
            s.quantity AS Quantity,
            s.unit_price AS Unit_Price,
            s.total AS Total,
            s.date AS Date
        FROM sales s
        JOIN products p ON s.product_id = p.id
        ORDER BY s.date DESC
    """, conn)

    conn.close()

    search = st.text_input("Search by product name")

    if search:
        history = history[
            history["Product"].str.contains(
                search,
                case=False,
                na=False
            )
        ]

    st.dataframe(
        history,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download Sales History",
        history.to_csv(index=False).encode("utf-8"),
        "tengesa_sales_history.csv",
        "text/csv"
    )

else:
    st.info("No sales transactions have been recorded yet.")
