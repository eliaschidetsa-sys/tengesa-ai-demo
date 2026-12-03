
import streamlit as st
import pandas as pd
import plotly.express as px

from database import connect, create_tables, seed_demo_data

st.set_page_config(
    page_title="Inventory | Tengesa AI",
    page_icon="📦",
    layout="wide"
)

create_tables()
seed_demo_data()
st.warning("Public demo: use sample information only. All visitors share this demo data.")

# --------------------------------
# DATABASE FUNCTIONS
# --------------------------------

def get_products():
    conn = connect()

    products = pd.read_sql_query(
        "SELECT * FROM products ORDER BY name",
        conn
    )

    conn.close()
    return products


def add_product(name, buying_price, selling_price, quantity):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO products (
            name, buying_price, selling_price, quantity
        )
        VALUES (?, ?, ?, ?)
    """, (name, buying_price, selling_price, quantity))

    conn.commit()
    conn.close()


def update_product(product_id, name, buying_price, selling_price, quantity):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE products
        SET name = ?,
            buying_price = ?,
            selling_price = ?,
            quantity = ?
        WHERE id = ?
    """, (
        name,
        buying_price,
        selling_price,
        quantity,
        product_id
    ))

    conn.commit()
    conn.close()


# --------------------------------
# PAGE HEADER
# --------------------------------

st.title("📦 Inventory Intelligence")

st.caption(
    "Manage products, monitor stock levels and "
    "understand the value of your inventory."
)

products = get_products()

# --------------------------------
# INVENTORY CALCULATIONS
# --------------------------------

if not products.empty:

    products["buying_price"] = pd.to_numeric(
        products["buying_price"], errors="coerce"
    ).fillna(0)

    products["selling_price"] = pd.to_numeric(
        products["selling_price"], errors="coerce"
    ).fillna(0)

    products["quantity"] = pd.to_numeric(
        products["quantity"], errors="coerce"
    ).fillna(0)

    products["Stock_Cost_Value"] = (
        products["quantity"] * products["buying_price"]
    )

    products["Potential_Sales_Value"] = (
        products["quantity"] * products["selling_price"]
    )

    products["Potential_Profit"] = (
        products["Potential_Sales_Value"]
        - products["Stock_Cost_Value"]
    )

# --------------------------------
# INVENTORY OVERVIEW
# --------------------------------

st.subheader("Inventory Overview")

low_stock_limit = st.number_input(
    "Low-stock alert threshold",
    min_value=1,
    max_value=100,
    value=5,
    step=1
)

if not products.empty:

    total_products = len(products)

    total_units = int(products["quantity"].sum())

    stock_cost = products["Stock_Cost_Value"].sum()

    retail_value = products["Potential_Sales_Value"].sum()

    low_stock_count = len(
        products[products["quantity"] <= low_stock_limit]
    )

    out_of_stock = len(
        products[products["quantity"] <= 0]
    )

else:

    total_products = 0
    total_units = 0
    stock_cost = 0
    retail_value = 0
    low_stock_count = 0
    out_of_stock = 0


c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Products", f"{total_products:,}")
c2.metric("Units in Stock", f"{total_units:,}")
c3.metric("Stock Cost Value", f"${stock_cost:,.2f}")
c4.metric("Low-Stock Products", f"{low_stock_count:,}")

st.divider()

# --------------------------------
# STOCK ALERTS
# --------------------------------

st.subheader("Stock Alerts")

if not products.empty:

    low_stock_products = products[
        products["quantity"] <= low_stock_limit
    ].copy()

    if not low_stock_products.empty:

        for _, product in low_stock_products.iterrows():

            if product["quantity"] <= 0:
                st.error(
                    f"OUT OF STOCK: {product['name']}"
                )
            else:
                st.warning(
                    f"LOW STOCK: {product['name']} — "
                    f"{int(product['quantity'])} units remaining"
                )

    else:
        st.success("All products have sufficient stock.")

else:
    st.info("Add products to activate inventory monitoring.")

st.divider()

# --------------------------------
# INVENTORY ANALYTICS
# --------------------------------

st.subheader("Inventory Analytics")

if not products.empty:

    col1, col2 = st.columns(2)

    with col1:

        fig = px.bar(
            products.sort_values(
                "quantity", ascending=False
            ).head(10),
            x="name",
            y="quantity",
            title="Stock Levels by Product",
            template="plotly_dark",
            labels={
                "name": "Product",
                "quantity": "Available Units"
            }
        )

        fig.update_layout(height=350)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with col2:

        fig = px.bar(
            products.sort_values(
                "Stock_Cost_Value", ascending=False
            ).head(10),
            x="name",
            y="Stock_Cost_Value",
            title="Inventory Value by Product",
            template="plotly_dark",
            labels={
                "name": "Product",
                "Stock_Cost_Value": "Stock Cost Value"
            }
        )

        fig.update_layout(height=350)

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    col1, col2 = st.columns(2)

    col1.metric(
        "Potential Sales Value",
        f"${retail_value:,.2f}"
    )

    col2.metric(
        "Potential Gross Profit",
        f"${(retail_value - stock_cost):,.2f}"
    )

else:
    st.info("Inventory charts will appear after products are added.")

st.divider()

# --------------------------------
# ADD NEW PRODUCT
# --------------------------------

st.subheader("Add New Product")

with st.form("add_product_form"):

    name = st.text_input(
        "Product Name",
        placeholder="e.g. Cooking Oil 2L"
    )

    col1, col2 = st.columns(2)

    with col1:

        buying_price = st.number_input(
            "Buying Price ($)",
            min_value=0.0,
            value=0.0,
            step=0.50
        )

    with col2:

        selling_price = st.number_input(
            "Selling Price ($)",
            min_value=0.0,
            value=0.0,
            step=0.50
        )

    quantity = st.number_input(
        "Initial Stock Quantity",
        min_value=0,
        value=0,
        step=1
    )

    add_submitted = st.form_submit_button(
        "Add Product",
        use_container_width=True
    )

    if add_submitted:

        if not name.strip():
            st.error("Please enter a product name.")

        elif buying_price <= 0 or selling_price <= 0:
            st.error("Buying and selling prices must be greater than zero.")

        elif selling_price < buying_price:
            st.warning(
                "Your selling price is below your buying price. "
                "This product may generate a loss."
            )

        else:

            add_product(
                name.strip(),
                float(buying_price),
                float(selling_price),
                int(quantity)
            )

            st.success(f"{name} added successfully!")
            st.rerun()

st.divider()

# --------------------------------
# UPDATE EXISTING PRODUCT
# --------------------------------

st.subheader("Update Product")

if not products.empty:

    product_options = {
        f"{row['name']} (ID: {row['id']})": row
        for _, row in products.iterrows()
    }

    selected_product_name = st.selectbox(
        "Select a product to update",
        list(product_options.keys())
    )

    selected_product = product_options[selected_product_name]

    with st.form("update_product_form"):

        updated_name = st.text_input(
            "Product Name",
            value=str(selected_product["name"])
        )

        col1, col2 = st.columns(2)

        with col1:

            updated_buying_price = st.number_input(
                "Buying Price ($)",
                min_value=0.0,
                value=float(selected_product["buying_price"]),
                step=0.50
            )

        with col2:

            updated_selling_price = st.number_input(
                "Selling Price ($)",
                min_value=0.0,
                value=float(selected_product["selling_price"]),
                step=0.50
            )

        updated_quantity = st.number_input(
            "Current Stock Quantity",
            min_value=0,
            value=int(selected_product["quantity"]),
            step=1
        )

        update_submitted = st.form_submit_button(
            "Save Product Changes",
            use_container_width=True
        )

        if update_submitted:

            if not updated_name.strip():
                st.error("Product name cannot be empty.")

            elif updated_buying_price <= 0 or updated_selling_price <= 0:
                st.error("Prices must be greater than zero.")

            else:

                update_product(
                    int(selected_product["id"]),
                    updated_name.strip(),
                    float(updated_buying_price),
                    float(updated_selling_price),
                    int(updated_quantity)
                )

                st.success("Product updated successfully!")
                st.rerun()

else:
    st.info("There are no products available to update.")

st.divider()

# --------------------------------
# INVENTORY TABLE
# --------------------------------

st.subheader("Complete Inventory")

if not products.empty:

    search = st.text_input(
        "Search inventory",
        placeholder="Search by product name..."
    )

    filtered_products = products.copy()

    if search:

        filtered_products = filtered_products[
            filtered_products["name"].str.contains(
                search,
                case=False,
                na=False
            )
        ]

    display_columns = [
        "id",
        "name",
        "buying_price",
        "selling_price",
        "quantity",
        "Stock_Cost_Value",
        "Potential_Sales_Value"
    ]

    st.dataframe(
        filtered_products[display_columns],
        use_container_width=True,
        hide_index=True,
        column_config={
            "id": "Product ID",
            "name": "Product",
            "buying_price": st.column_config.NumberColumn(
                "Buying Price",
                format="$%.2f"
            ),
            "selling_price": st.column_config.NumberColumn(
                "Selling Price",
                format="$%.2f"
            ),
            "quantity": "Available Stock",
            "Stock_Cost_Value": st.column_config.NumberColumn(
                "Stock Cost Value",
                format="$%.2f"
            ),
            "Potential_Sales_Value": st.column_config.NumberColumn(
                "Potential Sales Value",
                format="$%.2f"
            )
        }
    )

    st.download_button(
        "Download Inventory CSV",
        data=filtered_products[display_columns].to_csv(
            index=False
        ).encode("utf-8"),
        file_name="tengesa_inventory.csv",
        mime="text/csv"
    )

else:
    st.info("Your inventory is currently empty.")

st.caption("Tengesa AI | Intelligent Inventory Management")
