import pandas as pd
import streamlit as st
import plotly.express as px

from datetime import date, timedelta
from io import BytesIO

from database import (
    create_database,
    add_sale,
    get_all_sales,
    get_sales_summary,
    add_product,
    get_all_products,
    get_all_products_with_cost,
    get_inventory_summary,
    update_product_stock,
    update_product_details,
    add_expense,
    get_all_expenses,
    delete_expense
)

# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Smart Business Manager",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded"
)

create_database()

st.markdown("""
<style>
.stApp {
    background: #0B1120;
    color: #F1F5F9;
}

[data-testid="stSidebar"] {
    background: #111827;
    border-right: 1px solid #263247;
}

[data-testid="stSidebar"] * {
    color: #E2E8F0;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

h1, h2, h3 {
    color: #F8FAFC !important;
}

p, label {
    color: #CBD5E1;
}

hr {
    border-color: #263247;
}

[data-testid="stMetric"] {
    background: linear-gradient(145deg, #192A43, #111C2E);
    border: 1px solid #294363;
    padding: 22px 20px;
    border-radius: 16px;
    min-height: 125px;
}

[data-testid="stMetricLabel"] {
    color: #A9BCD3 !important;
    font-weight: 600 !important;
}

[data-testid="stMetricValue"] {
    color: #60A5FA !important;
    font-size: 1.9rem !important;
    font-weight: 750 !important;
}

[data-testid="stPlotlyChart"] {
    background: #111C2E;
    border: 1px solid #263B57;
    border-radius: 16px;
    padding: 12px;
}

[data-testid="stForm"] {
    background: #111C2E;
    padding: 25px;
    border: 1px solid #263B57;
    border-radius: 16px;
}

.stButton button,
.stFormSubmitButton button,
.stDownloadButton button {
    background: #2563EB;
    color: white;
    border-radius: 9px;
    border: none;
    font-weight: 600;
}

.stAlert {
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

def style_chart(fig, height=350):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#111C2E",
        plot_bgcolor="#111C2E",
        font=dict(color="#CBD5E1", size=12),
        height=height,
        margin=dict(l=20, r=20, t=55, b=35),
        title_font=dict(size=17, color="#F8FAFC"),
        xaxis=dict(showgrid=False, zeroline=False),
        yaxis=dict(gridcolor="#263247", zeroline=False)
    )

    return fig

def create_excel_report(dataframe):

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:

        dataframe.to_excel(
            writer,
            sheet_name="Sales Report",
            index=False
        )

        summary_data = pd.DataFrame({
            "Metric": [
                "Total Revenue",
                "Total Orders",
                "Total Units Sold",
                "Unique Products",
                "Unique Customers"
            ],
            "Value": [
                dataframe["Total (₹)"].sum(),
                len(dataframe),
                dataframe["Quantity"].sum(),
                dataframe["Product Name"].nunique(),
                dataframe.loc[
                    dataframe["Customer Name"].notna()
                    & (
                        dataframe["Customer Name"].str.lower()
                        != "walk-in customer"
                    ),
                    "Customer Name"
                ].nunique()
            ]
        })

        summary_data.to_excel(
            writer,
            sheet_name="Summary",
            index=False
        )

        for worksheet in writer.sheets.values():

            worksheet.freeze_panes = "A2"
            worksheet.auto_filter.ref = worksheet.dimensions

            for column_cells in worksheet.columns:

                max_length = max(
                    len(str(cell.value or ""))
                    for cell in column_cells
                )

                column_letter = column_cells[0].column_letter

                worksheet.column_dimensions[
                    column_letter
                ].width = min(max_length + 4, 35)

    output.seek(0)

    return output.getvalue()
# =====================================
# INVENTORY DATAFRAME HELPER
# =====================================
def create_inventory_dataframe(products):

    if not products:

        return pd.DataFrame(columns=[
            "Product ID",
            "Product Name",
            "Available Stock",
            "Selling Price (₹)",
            "Low Stock Level",
            "Inventory Value (₹)",
            "Stock Status"
        ])

    inventory_df = pd.DataFrame(
        products,
        columns=[
            "Product ID",
            "Product Name",
            "Available Stock",
            "Selling Price (₹)",
            "Low Stock Level"
        ]
    )

    inventory_df["Inventory Value (₹)"] = (
        inventory_df["Available Stock"]
        * inventory_df["Selling Price (₹)"]
    )

    inventory_df["Stock Status"] = inventory_df.apply(
        lambda row: (
            "🔴 Out of Stock"
            if row["Available Stock"] == 0
            else (
                "🟠 Low Stock"
                if row["Available Stock"] <= row["Low Stock Level"]
                else "🟢 In Stock"
            )
        ),
        axis=1
    )

    return inventory_df
# =====================================
# CUSTOMER DATAFRAME HELPER
# =====================================
def prepare_customer_data(dataframe):

    customer_df = dataframe.copy()

    if customer_df.empty:
        return customer_df

    if "Customer Name" not in customer_df.columns:
        customer_df["Customer Name"] = "Walk-in Customer"

    if "Customer Phone" not in customer_df.columns:
        customer_df["Customer Phone"] = ""

    customer_df["Customer Name"] = (
        customer_df["Customer Name"]
        .fillna("Walk-in Customer")
        .astype(str)
        .str.strip()
    )
    customer_df["Customer Phone"] = (
        customer_df["Customer Phone"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    customer_df = customer_df[
        (customer_df["Customer Name"] != "")
        & (
            customer_df["Customer Name"].str.lower()
            != "walk-in customer"
        )
    ].copy()

    phone_keys = "phone:" + customer_df["Customer Phone"]

    name_keys = (
        "name:" + customer_df["Customer Name"].str.lower()
    )

    customer_df["Customer Key"] = phone_keys.where(
        customer_df["Customer Phone"] != "",
        name_keys
    )

    return customer_df

sales = get_all_sales()
products = get_all_products()
summary = get_sales_summary()

total_sales, total_orders, total_quantity, total_products = summary

inventory_summary = get_inventory_summary()

product_count, total_stock, inventory_value, low_stock_count = (
    inventory_summary
)

sales_columns = [
    "Sale ID",
    "Product Name",
    "Quantity",
    "Price (₹)",
    "Total (₹)",
    "Sale Date",
    "Customer Name",
    "Customer Phone"
]

if sales:

    sales_df = pd.DataFrame(
        sales,
        columns=sales_columns
    )

    sales_df["Sale Date"] = pd.to_datetime(
        sales_df["Sale Date"],
        errors="coerce"
    ).dt.date

    sales_df["Customer Name"] = (
        sales_df["Customer Name"]
        .fillna("Walk-in Customer")
    )

    sales_df["Customer Phone"] = (
        sales_df["Customer Phone"]
        .fillna("")
    )

else:

    sales_df = pd.DataFrame(columns=sales_columns)

inventory_df = create_inventory_dataframe(products)

st.sidebar.markdown(
    "<h2>🏢 Smart Manager</h2>",
    unsafe_allow_html=True
)

st.sidebar.caption("BUSINESS MANAGEMENT SYSTEM")
st.sidebar.divider()
# =====================================
## INVENTORY NOTIFICATIONS
# =====================================
if not inventory_df.empty:

    out_of_stock_count = len(
        inventory_df[inventory_df["Available Stock"] == 0]
    )

    low_stock_count = len(
        inventory_df[
            (inventory_df["Available Stock"] > 0)
            & (
                inventory_df["Available Stock"]
                <= inventory_df["Low Stock Level"]
            )
        ]
    )

    st.sidebar.markdown("### 🔔 Stock Notifications")

    if out_of_stock_count > 0:
        st.sidebar.error(
            f"🔴 Out of Stock: {out_of_stock_count}"
        )

    if low_stock_count > 0:
        st.sidebar.warning(
            f"🟠 Low Stock: {low_stock_count}"
        )

    if out_of_stock_count == 0 and low_stock_count == 0:
        st.sidebar.success(
            "All stock levels are healthy."
        )

else:
    st.sidebar.info("No inventory notifications.")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Customer Analytics",
        "Inventory Management",
        "Product Profitability Analysis",
        "Expense Management",
        "Add New Sale",
        "Sales History",
        "Export Reports"
    ]
)

st.sidebar.divider()

st.sidebar.markdown("### 👋 Welcome Back!")

st.sidebar.caption(
    "Manage your sales, customers and business performance."
)

st.sidebar.divider()

st.sidebar.caption("Python • Streamlit • SQLite")

if page == "Dashboard":

    st.title("🏢 Smart Business Manager")

    st.caption(
        "BUSINESS INTELLIGENCE & PERFORMANCE OVERVIEW"
    )

    st.divider()

    st.subheader("📅 Filter Sales by Date")

    today = date.today()

    filter_option = st.selectbox(
        "Select Date Range",
        [
            "All Time",
            "Today",
            "Last 7 Days",
            "This Month",
            "Custom Date Range"
        ]
    )

    if filter_option == "Today":
        start_date = today
        end_date = today

    elif filter_option == "Last 7 Days":
        start_date = today - timedelta(days=6)
        end_date = today

    elif filter_option == "This Month":
        start_date = today.replace(day=1)
        end_date = today

    elif filter_option == "Custom Date Range":

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "Start Date",
                value=today - timedelta(days=30),
                key="start_date"
            )

        with col2:
            end_date = st.date_input(
                "End Date",
                value=today,
                key="end_date"
            )

    else:
        start_date = None
        end_date = None

    if (
        filter_option == "Custom Date Range"
        and start_date > end_date
    ):

        st.error("Start date cannot be after end date.")
        filtered_df = sales_df.iloc[0:0].copy()

    elif sales_df.empty:
        filtered_df = sales_df.copy()

    elif filter_option == "All Time":
        filtered_df = sales_df.copy()

    else:

        filtered_df = sales_df[
            (sales_df["Sale Date"] >= start_date)
            & (sales_df["Sale Date"] <= end_date)
        ].copy()

    st.divider()

    st.subheader("📈 Business Overview")

    filtered_revenue = filtered_df["Total (₹)"].sum()
    filtered_orders = len(filtered_df)
    filtered_quantity = filtered_df["Quantity"].sum()
    filtered_products = filtered_df["Product Name"].nunique()

    revenue_display = (
        f"₹{filtered_revenue / 100000:.2f}L"
        if filtered_revenue >= 100000
        else f"₹{filtered_revenue:,.0f}"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("💰 Total Revenue", revenue_display)
    col2.metric("🛒 Total Orders", f"{filtered_orders:,}")
    col3.metric("📦 Units Sold", f"{filtered_quantity:,}")
    col4.metric("🏷️ Products Sold", f"{filtered_products:,}")

    st.divider()

    st.subheader("🧠 Smart Business Insights")

    if not filtered_df.empty:

        average_order = filtered_revenue / filtered_orders

        product_sales = (
            filtered_df.groupby("Product Name")["Total (₹)"]
            .sum()
            .reset_index()
            .sort_values("Total (₹)", ascending=False)
        )

        quantity_sales = (
            filtered_df.groupby("Product Name")["Quantity"]
            .sum()
            .reset_index()
            .sort_values("Quantity", ascending=False)
        )

        best_selling_product = quantity_sales.iloc[0]["Product Name"]
        highest_revenue_product = product_sales.iloc[0]["Product Name"]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Average Order Value",
            f"₹{average_order:,.2f}"
        )

        col2.metric(
            "Best-Selling Product",
            str(best_selling_product)
        )

        col3.metric(
            "Highest Revenue Product",
            str(highest_revenue_product)
        )

        st.info(
            f"Your best-selling product is **{best_selling_product}**. "
            f"It has sold {int(quantity_sales.iloc[0]['Quantity'])} units. "
            f"**{highest_revenue_product}** generates the highest revenue "
            f"at ₹{product_sales.iloc[0]['Total (₹)']:,.2f}."
        )

    else:

        product_sales = pd.DataFrame(
            columns=["Product Name", "Total (₹)"]
        )

        quantity_sales = pd.DataFrame(
            columns=["Product Name", "Quantity"]
        )

        st.info("No sales found for the selected date range.")

    st.divider()

    # SALES PERFORMANCE CHARTS

    st.subheader("📊 Sales Performance")

    if not filtered_df.empty:

        col1, col2 = st.columns(2, gap="large")

        with col1:

            st.markdown("#### 💰 Revenue by Product")

            fig1 = px.bar(
                product_sales,
                x="Product Name",
                y="Total (₹)",
                text_auto=".2s",
                color="Total (₹)",
                color_continuous_scale="Blues"
            )

            fig1.update_layout(coloraxis_showscale=False)

            st.plotly_chart(
                style_chart(fig1),
                use_container_width=True
            )

        with col2:

            st.markdown("#### 📦 Quantity by Product")

            fig2 = px.pie(
                quantity_sales,
                names="Product Name",
                values="Quantity",
                hole=0.62,
                color_discrete_sequence=[
                    "#3B82F6",
                    "#06B6D4",
                    "#8B5CF6",
                    "#10B981",
                    "#F59E0B",
                    "#EC4899"
                ]
            )

            fig2.update_traces(
                textposition="inside",
                textinfo="percent+label"
            )

            st.plotly_chart(
                style_chart(fig2),
                use_container_width=True
            )

        st.markdown("#### 📅 Daily Revenue Trend")

        daily_sales = (
            filtered_df.groupby("Sale Date")["Total (₹)"]
            .sum()
            .reset_index()
            .sort_values("Sale Date")
        )

        fig3 = px.area(
            daily_sales,
            x="Sale Date",
            y="Total (₹)"
        )

        fig3.update_traces(
            line=dict(color="#38BDF8", width=3),
            fillcolor="rgba(56,189,248,0.13)"
        )

        st.plotly_chart(
            style_chart(fig3, 380),
            use_container_width=True
        )

        st.markdown("#### 🏆 Top Performing Products")

        top_products = product_sales.head(5).copy()

        top_products.columns = [
            "Product Name",
            "Total Revenue (₹)"
        ]

        top_products["Total Revenue (₹)"] = (
            top_products["Total Revenue (₹)"]
            .map(lambda x: f"₹{x:,.2f}")
        )

        st.dataframe(
            top_products,
            use_container_width=True,
            hide_index=True
        )
    # =====================================
    # MONTHLY SALES TREND ANALYSIS
    # =====================================
    st.divider()

    st.subheader("📅 Monthly Sales Trend Analysis")

    st.caption(
        "ANALYZE MONTHLY REVENUE, ORDERS AND BUSINESS GROWTH"
    )

    if not filtered_df.empty:

        monthly_df = filtered_df.copy()

        monthly_df["Sale Date"] = pd.to_datetime(
            monthly_df["Sale Date"],
            errors="coerce"
        )

        monthly_df = monthly_df.dropna(
            subset=["Sale Date"]
        )

        if not monthly_df.empty:

            monthly_df["Month"] = (
                monthly_df["Sale Date"].dt.to_period("M")
            )

            monthly_summary = (
                monthly_df.groupby("Month")
                .agg(
                    Revenue=("Total (₹)", "sum"),
                    Orders=("Sale ID", "count"),
                    Units_Sold=("Quantity", "sum")
                )
            )

            month_range = pd.period_range(
                start=monthly_df["Month"].min(),
                end=monthly_df["Month"].max(),
                freq="M"
            )

            monthly_summary = monthly_summary.reindex(
                month_range,
                fill_value=0
            )

            monthly_summary.index.name = "Month"
            monthly_summary = monthly_summary.reset_index()

            monthly_summary["Month Name"] = (
                monthly_summary["Month"].dt.strftime("%b %Y")
            )

            previous_revenue = monthly_summary["Revenue"].shift(1)

            monthly_summary["Growth (%)"] = (
                (
                    monthly_summary["Revenue"] - previous_revenue
                )
                / previous_revenue.replace(0, float("nan"))
            ) * 100

            best_month = monthly_summary.loc[
                monthly_summary["Revenue"].idxmax()
            ]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "📅 Months Analyzed",
                len(monthly_summary)
            )

            col2.metric(
                "🏆 Best Performing Month",
                best_month["Month Name"]
            )

            col3.metric(
                "💰 Highest Monthly Revenue",
                f"₹{best_month['Revenue']:,.2f}"
            )

            st.divider()

            st.markdown("#### 💰 Monthly Revenue")

            fig_monthly_revenue = px.bar(
                monthly_summary,
                x="Month Name",
                y="Revenue",
                text_auto=".2s",
                color="Revenue",
                color_continuous_scale="Blues",
                labels={
                    "Month Name": "Month",
                    "Revenue": "Revenue (₹)"
                }
            )

            fig_monthly_revenue.update_layout(
                coloraxis_showscale=False
            )

            st.plotly_chart(
                style_chart(fig_monthly_revenue),
                use_container_width=True
            )

            st.markdown("#### 🛒 Monthly Orders Trend")

            fig_monthly_orders = px.line(
                monthly_summary,
                x="Month Name",
                y="Orders",
                markers=True,
                text="Orders",
                labels={
                    "Month Name": "Month",
                    "Orders": "Number of Orders"
                }
            )

            fig_monthly_orders.update_traces(
                line=dict(color="#38BDF8", width=3),
                marker=dict(size=9)
            )

            st.plotly_chart(
                style_chart(fig_monthly_orders),
                use_container_width=True
            )

            st.markdown(
                "#### 📈 Month-over-Month Revenue Growth"
            )

            growth_df = monthly_summary[
                ["Month Name", "Revenue", "Growth (%)"]
            ].copy()

            growth_df["Growth (%)"] = (
                growth_df["Growth (%)"].map(
                    lambda value: (
                        "N/A"
                        if pd.isna(value)
                        else f"{value:+.2f}%"
                    )
                )
            )

            growth_df = growth_df.rename(
                columns={
                    "Month Name": "Month",
                    "Revenue": "Revenue (₹)"
                }
            )

            st.dataframe(
                growth_df,
                use_container_width=True,
                hide_index=True
            )

            st.markdown("#### 📋 Monthly Performance Summary")

            display_monthly = monthly_summary[
                [
                    "Month Name",
                    "Revenue",
                    "Orders",
                    "Units_Sold"
                ]
            ].copy()

            display_monthly.columns = [
                "Month",
                "Revenue (₹)",
                "Total Orders",
                "Units Sold"
            ]

            st.dataframe(
                display_monthly,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info(
                "No valid sales dates available for monthly analysis."
            )

    else:

        st.info(
            "Add sales records to view monthly sales trends."
        )
    # =====================================
    #  INVENTORY PERFORMANCE
    # =====================================
    st.divider()

    st.subheader("📦 Inventory Performance")

    st.caption(
        "MONITOR STOCK LEVELS, INVENTORY VALUE AND RESTOCKING NEEDS"
    )

    product_count, total_stock, inventory_value, low_stock_count = (
        get_inventory_summary()
    )

    out_of_stock_count = (
        len(
            inventory_df[
                inventory_df["Available Stock"] == 0
            ]
        )
        if not inventory_df.empty else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("🏷️ Total Products", product_count)
    col2.metric("📦 Available Units", f"{total_stock:,}")
    col3.metric("💰 Inventory Value", f"₹{inventory_value:,.0f}")
    col4.metric("⚠️ Low Stock Items", low_stock_count)

    if out_of_stock_count > 0:
        st.error(
            f"🔴 Attention: {out_of_stock_count} product(s) are out of stock."
        )

    if inventory_df.empty:

        st.info(
            "No inventory data available. Add products in Inventory Management."
        )

    else:

        col1, col2 = st.columns(2, gap="large")

        with col1:

            st.markdown("#### 📊 Available Stock by Product")

            stock_chart_df = inventory_df.sort_values(
                "Available Stock",
                ascending=False
            )

            fig_stock = px.bar(
                stock_chart_df,
                x="Product Name",
                y="Available Stock",
                text="Available Stock",
                color="Available Stock",
                color_continuous_scale="Blues"
            )

            fig_stock.update_layout(
                coloraxis_showscale=False,
                xaxis_title="Product",
                yaxis_title="Available Units"
            )

            st.plotly_chart(
                style_chart(fig_stock),
                use_container_width=True
            )

        with col2:

            st.markdown("#### 💰 Inventory Value by Product")

            value_chart_df = inventory_df.sort_values(
                "Inventory Value (₹)",
                ascending=False
            )

            fig_value = px.bar(
                value_chart_df,
                x="Product Name",
                y="Inventory Value (₹)",
                text_auto=".2s",
                color="Inventory Value (₹)",
                color_continuous_scale="Teal"
            )

            fig_value.update_layout(
                coloraxis_showscale=False,
                xaxis_title="Product",
                yaxis_title="Inventory Value (₹)"
            )

            st.plotly_chart(
                style_chart(fig_value),
                use_container_width=True
            )

        st.markdown("#### 🚨 Stock Alerts")

        low_stock_products = inventory_df[
            (inventory_df["Available Stock"] > 0)
            & (
                inventory_df["Available Stock"]
                <= inventory_df["Low Stock Level"]
            )
        ]

        out_of_stock_products = inventory_df[
            inventory_df["Available Stock"] == 0
        ]

        if not out_of_stock_products.empty:

            st.error(
                f"{len(out_of_stock_products)} product(s) are out of stock."
            )

            st.dataframe(
                out_of_stock_products[
                    [
                        "Product Name",
                        "Available Stock",
                        "Low Stock Level",
                        "Stock Status"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        if not low_stock_products.empty:

            st.warning(
                f"{len(low_stock_products)} product(s) are running low."
            )

            st.dataframe(
                low_stock_products[
                    [
                        "Product Name",
                        "Available Stock",
                        "Low Stock Level",
                        "Stock Status"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        if (
            low_stock_products.empty
            and out_of_stock_products.empty
        ):

            st.success(
                "All products have healthy stock levels. Great job!"
            )

        st.markdown("#### 📋 Complete Inventory Overview")

        st.dataframe(
            inventory_df[
                [
                    "Product Name",
                    "Available Stock",
                    "Selling Price (₹)",
                    "Inventory Value (₹)",
                    "Low Stock Level",
                    "Stock Status"
                ]
            ],
            use_container_width=True,
            hide_index=True
        )
    # =====================================
    #  NET PROFIT ANALYSIS
    # =====================================
    st.divider()

    st.subheader("💹 Net Profit Analysis")

    st.caption(
        "UNDERSTAND REVENUE, PRODUCT COSTS, EXPENSES AND ESTIMATED PROFIT"
    )

    products_with_cost = get_all_products_with_cost()

    cost_df = pd.DataFrame(
        products_with_cost,
        columns=[
            "ID",
            "Product Name",
            "Stock",
            "Selling Price",
            "Low Stock Level",
            "Cost Price"
        ]
    )

    cost_df["Cost Price"] = pd.to_numeric(
        cost_df["Cost Price"],
        errors="coerce"
    )

    cost_mapping = dict(
        zip(cost_df["Product Name"], cost_df["Cost Price"])
    )

    profit_sales = filtered_df.copy()

    if not profit_sales.empty:

        profit_sales["Quantity"] = pd.to_numeric(
            profit_sales["Quantity"],
            errors="coerce"
        ).fillna(0)

        profit_sales["Total (₹)"] = pd.to_numeric(
            profit_sales["Total (₹)"],
            errors="coerce"
        ).fillna(0)

        product_profit = profit_sales.groupby(
            "Product Name"
        ).agg(
            Units_Sold=("Quantity", "sum"),
            Revenue=("Total (₹)", "sum")
        ).reset_index()

        product_profit["Cost Price"] = (
            product_profit["Product Name"].map(cost_mapping)
        )

        product_profit["Cost Available"] = (
            product_profit["Cost Price"].notna()
            & (product_profit["Cost Price"] > 0)
        )

        product_profit["Estimated COGS"] = (
            product_profit["Units_Sold"]
            * product_profit["Cost Price"]
        )

        estimated_cogs = product_profit.loc[
            product_profit["Cost Available"],
            "Estimated COGS"
        ].sum()

        missing_cost_products = product_profit[
            ~product_profit["Cost Available"]
        ].copy()

        missing_cost_revenue = missing_cost_products[
            "Revenue"
        ].sum()

    else:

        estimated_cogs = 0

        missing_cost_products = pd.DataFrame()

        missing_cost_revenue = 0

    # Calculate revenue
    total_revenue_profit = (
        profit_sales["Total (₹)"].sum()
        if not profit_sales.empty else 0
    )

    expenses = get_all_expenses()

    expense_columns = [
        "Expense ID",
        "Expense Name",
        "Category",
        "Amount",
        "Expense Date",
        "Description"
    ]

    expense_df = pd.DataFrame(
        expenses,
        columns=expense_columns
    )

    if not expense_df.empty:

        expense_df["Amount"] = pd.to_numeric(
            expense_df["Amount"],
            errors="coerce"
        ).fillna(0)

        expense_df["Expense Date"] = pd.to_datetime(
            expense_df["Expense Date"],
            errors="coerce"
        ).dt.date

        expense_df = expense_df.dropna(
            subset=["Expense Date"]
        )

        if filter_option != "All Time":

            expense_df = expense_df[
                (expense_df["Expense Date"] >= start_date)
                & (expense_df["Expense Date"] <= end_date)
            ].copy()

        total_business_expenses = expense_df["Amount"].sum()

    else:

        total_business_expenses = 0

    # Calculate estimated net profit
    estimated_net_profit = (
        total_revenue_profit
        - estimated_cogs
        - total_business_expenses
    )

    estimated_net_margin = (
        estimated_net_profit / total_revenue_profit * 100
        if total_revenue_profit > 0 else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "💰 Total Revenue",
        f"₹{total_revenue_profit:,.2f}"
    )

    col2.metric(
        "📦 Estimated COGS",
        f"₹{estimated_cogs:,.2f}"
    )

    col3.metric(
        "💸 Total Expenses",
        f"₹{total_business_expenses:,.2f}"
    )

    col4.metric(
        "📈 Estimated Net Profit",
        f"₹{estimated_net_profit:,.2f}"
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Net Profit Margin",
        f"{estimated_net_margin:.2f}%"
    )

    col2.metric(
        "Products Missing Cost Price",
        len(missing_cost_products)
    )
   
    if not missing_cost_products.empty:

        st.warning(
            f"{len(missing_cost_products)} sold product(s) have missing "
            "or zero cost prices. Their COGS is excluded, so estimated "
            "net profit may be overstated. Update their cost prices "
            "in Inventory Management."
        )

    # PROFIT COMPARISON CHART
    st.subheader("📊 Revenue vs Costs vs Net Profit")

    comparison_df = pd.DataFrame({
        "Metric": [
            "Revenue",
            "Estimated COGS",
            "Operating Expenses",
            "Estimated Net Profit"
        ],
        "Amount": [
            total_revenue_profit,
            estimated_cogs,
            total_business_expenses,
            estimated_net_profit
        ]
    })

    fig_profit = px.bar(
        comparison_df,
        x="Metric",
        y="Amount",
        color="Metric",
        text_auto=".2s",
        title="Business Financial Performance",
        labels={
            "Metric": "Financial Metric",
            "Amount": "Amount (₹)"
        }
    )

    fig_profit.update_layout(
        height=420,
        showlegend=False
    )

    st.plotly_chart(
        style_chart(fig_profit),
        use_container_width=True
    )

    st.subheader("📋 Financial Summary")

    financial_summary = pd.DataFrame({
        "Financial Metric": [
            "Total Revenue",
            "Estimated Cost of Goods Sold",
            "Operating Expenses",
            "Estimated Net Profit",
            "Estimated Net Profit Margin"
        ],
        "Amount": [
            f"₹{total_revenue_profit:,.2f}",
            f"₹{estimated_cogs:,.2f}",
            f"₹{total_business_expenses:,.2f}",
            f"₹{estimated_net_profit:,.2f}",
            f"{estimated_net_margin:.2f}%"
        ]
    })

    st.dataframe(
        financial_summary,
        use_container_width=True,
        hide_index=True
    )
    # =====================================
    # BUSINESS PERFORMANCE SUMMARY
    # =====================================
    st.divider()

    st.subheader("📌 Business Performance Summary")

    st.caption(
        "EXECUTIVE SNAPSHOT OF SALES, PRODUCTS AND FINANCIAL PERFORMANCE"
    )

    business_summary_df = filtered_df.copy()

    if not business_summary_df.empty:

        business_summary_df["Quantity"] = pd.to_numeric(
            business_summary_df["Quantity"],
            errors="coerce"
        ).fillna(0)

        business_summary_df["Total (₹)"] = pd.to_numeric(
            business_summary_df["Total (₹)"],
            errors="coerce"
        ).fillna(0)
       
        summary_orders = len(business_summary_df)

        summary_units = business_summary_df["Quantity"].sum()

        summary_revenue = business_summary_df["Total (₹)"].sum()

        summary_aov = (
            summary_revenue / summary_orders
            if summary_orders > 0 else 0
        )

        # Product performance
        business_product_summary = (
            business_summary_df.groupby("Product Name")
            .agg(
                Revenue=("Total (₹)", "sum"),
                Units_Sold=("Quantity", "sum")
            )
            .reset_index()
        )

        top_revenue_product = business_product_summary.sort_values(
            "Revenue",
            ascending=False
        ).iloc[0]

        top_quantity_product = business_product_summary.sort_values(
            "Units_Sold",
            ascending=False
        ).iloc[0]

        # SALES PERFORMANCE CARDS
        st.markdown("#### 📊 Sales Performance Snapshot")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "🛒 Total Orders",
            f"{summary_orders:,}"
        )

        col2.metric(
            "📦 Units Sold",
            f"{summary_units:,.0f}"
        )

        col3.metric(
            "💳 Average Order Value",
            f"₹{summary_aov:,.2f}"
        )

        st.divider()

        # PRODUCT PERFORMANCE
        st.markdown("#### 🏆 Product Performance Highlights")

        col1, col2 = st.columns(2)

        col1.metric(
            "💰 Highest Revenue Product",
            str(top_revenue_product["Product Name"]),
            f"₹{top_revenue_product['Revenue']:,.2f} revenue"
        )

        col2.metric(
            "📦 Best-Selling Product",
            str(top_quantity_product["Product Name"]),
            f"{int(top_quantity_product['Units_Sold'])} units sold"
        )

        st.divider()
     
        st.markdown("#### 🧠 Executive Business Insight")

        if estimated_net_profit > 0:
            profit_status = "positive estimated profit"
        elif estimated_net_profit < 0:
            profit_status = "an estimated business loss"
        else:
            profit_status = "break-even performance"

        st.info(
            f"During the selected period, your business recorded "
            f"**{summary_orders:,} orders** and sold "
            f"**{summary_units:,.0f} units**, generating revenue of "
            f"**₹{summary_revenue:,.2f}**. "
            f"Your estimated net profit is "
            f"**₹{estimated_net_profit:,.2f}**, representing a "
            f"net profit margin of **{estimated_net_margin:.2f}%**. "
            f"Your business currently shows {profit_status}."
        )

        if len(missing_cost_products) == 0:

            st.success(
                "All sold products have valid cost prices. "
                "COGS includes all products in this selected period."
            )

        else:

            st.warning(
                f"{len(missing_cost_products)} sold product(s) still "
                "have missing cost prices. Financial results may "
                "overstate estimated profit."
            )

    else:

        st.info(
            "No sales records found for this date range. "
            "Add sales to generate your Business Performance Summary."
        )

    st.caption(
        "Note: COGS uses current product cost prices for historical sales. "
        "Net profit is an estimate, not an audited accounting figure. "
        "Expenses are filtered using their recorded expense dates."
    )
# =====================================
#  CUSTOMER ANALYTICS
# =====================================
elif page == "Customer Analytics":

    st.title("👥 Customer Analytics")

    st.caption(
        "UNDERSTAND CUSTOMER BEHAVIOUR, REVENUE AND LOYALTY"
    )

    st.divider()

    if sales_df.empty:

        st.info("Record sales to start analyzing customers.")

    else:

        customer_df = prepare_customer_data(sales_df)

        if customer_df.empty:

            st.info(
                "No identified customer records found yet. "
                "Add customer details when recording your next sale."
            )

        else:
            customer_summary = (
                customer_df.groupby("Customer Key")
                .agg(
                    Customer=("Customer Name", "first"),
                    Phone=("Customer Phone", "first"),
                    Orders=("Sale ID", "count"),
                    Revenue=("Total (₹)", "sum"),
                    Units=("Quantity", "sum"),
                    First_Purchase=("Sale Date", "min"),
                    Last_Purchase=("Sale Date", "max")
                )
                .reset_index()
            )

            customer_summary["Customer Type"] = (
                customer_summary["Orders"].apply(
                    lambda count: (
                        "Repeat Customer"
                        if count > 1
                        else "New Customer"
                    )
                )
            )

            unique_customers = len(customer_summary)

            repeat_customers = len(
                customer_summary[
                    customer_summary["Customer Type"]
                    == "Repeat Customer"
                ]
            )

            new_customers = len(
                customer_summary[
                    customer_summary["Customer Type"]
                    == "New Customer"
                ]
            )

            customer_revenue = customer_summary["Revenue"].sum()

            repeat_rate = (
                repeat_customers / unique_customers * 100
                if unique_customers > 0 else 0
            )
            st.subheader("📈 Customer Overview")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "👥 Unique Customers",
                unique_customers
            )

            col2.metric(
                "🔁 Repeat Customers",
                repeat_customers
            )

            col3.metric(
                "🆕 New Customers",
                new_customers
            )

            col4.metric(
                "📊 Repeat Customer Rate",
                f"{repeat_rate:.1f}%"
            )

            st.divider()
            st.subheader("💰 Customer Revenue Insights")

            average_customer_revenue = (
                customer_revenue / unique_customers
                if unique_customers > 0 else 0
            )

            top_customer = customer_summary.sort_values(
                "Revenue",
                ascending=False
            ).iloc[0]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Total Customer Revenue",
                f"₹{customer_revenue:,.2f}"
            )

            col2.metric(
                "Average Revenue per Customer",
                f"₹{average_customer_revenue:,.2f}"
            )

            col3.metric(
                "🏆 Top Customer",
                str(top_customer["Customer"])
            )

            st.info(
                f"**{top_customer['Customer']}** is your highest-value "
                f"customer, generating ₹{top_customer['Revenue']:,.2f} "
                f"from {int(top_customer['Orders'])} orders."
            )

            st.divider()
            

            st.subheader("🏆 Top Customers by Revenue")

            top_customers = customer_summary.sort_values(
                "Revenue",
                ascending=False
            ).head(10)

            fig_customer_revenue = px.bar(
                top_customers,
                x="Customer",
                y="Revenue",
                text_auto=".2s",
                color="Revenue",
                color_continuous_scale="Blues",
                labels={
                    "Customer": "Customer",
                    "Revenue": "Revenue (₹)"
                }
            )

            fig_customer_revenue.update_layout(
                coloraxis_showscale=False
            )

            st.plotly_chart(
                style_chart(fig_customer_revenue, 400),
                use_container_width=True
            )

            st.divider()
        

            st.subheader("🛒 Customer Purchase Frequency")

            frequency_df = customer_summary.sort_values(
                "Orders",
                ascending=False
            ).head(10)

            fig_frequency = px.bar(
                frequency_df,
                x="Customer",
                y="Orders",
                text="Orders",
                color="Orders",
                color_continuous_scale="Teal",
                labels={
                    "Customer": "Customer",
                    "Orders": "Number of Orders"
                }
            )

            fig_frequency.update_layout(
                coloraxis_showscale=False
            )

            st.plotly_chart(
                style_chart(fig_frequency, 380),
                use_container_width=True
            )

            st.divider()

            st.subheader("🔁 New vs. Repeat Customers")

            type_counts = (
                customer_summary["Customer Type"]
                .value_counts()
                .rename_axis("Customer Type")
                .reset_index(name="Customers")
            )

            col1, col2 = st.columns(2, gap="large")

            with col1:

                fig_customer_type = px.pie(
                    type_counts,
                    names="Customer Type",
                    values="Customers",
                    hole=0.6,
                    color_discrete_sequence=[
                        "#3B82F6",
                        "#10B981"
                    ]
                )

                fig_customer_type.update_traces(
                    textposition="inside",
                    textinfo="percent+label"
                )

                st.plotly_chart(
                    style_chart(fig_customer_type),
                    use_container_width=True
                )

            with col2:

                st.markdown("#### Customer Type Summary")

                st.dataframe(
                    type_counts,
                    use_container_width=True,
                    hide_index=True
                )

                st.metric(
                    "Repeat Customer Rate",
                    f"{repeat_rate:.2f}%"
                )

            st.divider()

            st.subheader("📋 Customer Performance Table")

            display_customers = customer_summary[
                [
                    "Customer",
                    "Phone",
                    "Orders",
                    "Units",
                    "Revenue",
                    "Customer Type",
                    "First_Purchase",
                    "Last_Purchase"
                ]
            ].copy()

            display_customers.columns = [
                "Customer Name",
                "Phone Number",
                "Total Orders",
                "Units Purchased",
                "Total Revenue (₹)",
                "Customer Type",
                "First Purchase",
                "Last Purchase"
            ]

            display_customers = display_customers.sort_values(
                "Total Revenue (₹)",
                ascending=False
            )

            st.dataframe(
                display_customers,
                use_container_width=True,
                hide_index=True
            )

            st.caption(
                "Customer analytics exclude walk-in transactions. "
                "Customers are matched using phone number when available, "
                "otherwise by customer name."
            )
# =====================================
# INVENTORY MANAGEMENT
# =====================================
elif page == "Inventory Management":

    st.title("📦 Inventory Management")

    st.caption(
        "TRACK PRODUCTS, AVAILABLE STOCK AND INVENTORY VALUE"
    )

    st.divider()

    product_count, total_stock, inventory_value, low_stock_count = (
        get_inventory_summary()
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("🏷️ Total Products", product_count)
    col2.metric("📦 Available Units", total_stock)
    col3.metric("💰 Inventory Value", f"₹{inventory_value:,.2f}")
    col4.metric("⚠️ Low Stock Items", low_stock_count)

    st.divider()

    col1, col2 = st.columns(2, gap="large")

    with col1:

        st.subheader("➕ Add New Product")

        with st.form("add_product_form"):

            new_product_name = st.text_input(
                "Product Name",
                placeholder="Example: Notebook"
            )

            initial_quantity = st.number_input(
                "Initial Stock Quantity",
                min_value=0,
                max_value=100000,
                value=10,
                step=1
            )

            product_price = st.number_input(
                "Selling Price per Item (₹)",
                min_value=0.0,
                value=100.0,
                step=10.0
            )

            cost_price = st.number_input(
                "Cost Price per Item (₹)",
                min_value=0.0,
                value=50.0,
                step=10.0
            )

            low_stock_level = st.number_input(
                "Low Stock Alert Level",
                min_value=0,
                max_value=100000,
                value=5,
                step=1
            )

            add_product_button = st.form_submit_button(
                "➕ Add Product",
                use_container_width=True
            )

            if add_product_button:

                if new_product_name.strip():

                    success, message = add_product(
                        new_product_name.strip(),
                        int(initial_quantity),
                        float(product_price),
                        int(low_stock_level),
                        float(cost_price)
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

                else:
                    st.error("Please enter a product name.")

    with col2:

        st.subheader("📥 Restock Product")

        products = get_all_products()

        if products:

            with st.form("restock_form"):

                product_options = {
                    f"{p[1]} (Current stock: {p[2]})": p[0]
                    for p in products
                }

                selected_restock_product = st.selectbox(
                    "Select Product",
                    list(product_options.keys())
                )

                restock_quantity = st.number_input(
                    "Additional Stock Quantity",
                    min_value=1,
                    max_value=100000,
                    value=10,
                    step=1
                )

                restock_button = st.form_submit_button(
                    "📥 Update Stock",
                    use_container_width=True
                )

                if restock_button:

                    selected_id = product_options[
                        selected_restock_product
                    ]

                    success, message = update_product_stock(
                        selected_id,
                        int(restock_quantity)
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

        else:

            st.info(
                "Add your first product to start managing inventory."
            )

    st.divider()

    st.subheader("✏️ Edit Product Details")

    edit_products = get_all_products_with_cost()

    if edit_products:

        edit_product_options = {
            f"{p[1]} (ID: {p[0]})": p
            for p in edit_products
        }

        selected_edit_label = st.selectbox(
            "Select Product to Edit",
            list(edit_product_options.keys()),
            key="edit_product_select"
        )

        selected_edit_product = edit_product_options[
            selected_edit_label
        ]

        with st.form("edit_product_form"):

            edited_product_name = st.text_input(
                "Product Name",
                value=selected_edit_product[1]
            )

            edited_price = st.number_input(
                "Selling Price (₹)",
                min_value=0.0,
                value=float(selected_edit_product[3]),
                step=10.0
            )

            edited_cost_price = st.number_input(
                "Cost Price per Item (₹)",
                min_value=0.0,
                value=float(selected_edit_product[5] or 0.0),
                step=10.0
            )

            edited_low_stock = st.number_input(
                "Low Stock Alert Level",
                min_value=0,
                max_value=100000,
                value=int(selected_edit_product[4]),
                step=1
            )

            save_edit_button = st.form_submit_button(
                "💾 Save Product Changes",
                use_container_width=True
            )

            if save_edit_button:

                if edited_product_name.strip():

                    success, message = update_product_details(
                        selected_edit_product[0],
                        edited_product_name.strip(),
                        float(edited_price),
                        int(edited_low_stock),
                        float(edited_cost_price)
                    )

                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)

                else:
                    st.error("Product name cannot be empty.")

    else:

        st.info(
            "Add a product before editing its details."
        )

    # PRODUCT SEARCH AND FILTERING

    st.divider()

    st.subheader("📋 Current Inventory")

    products = get_all_products_with_cost()

    if products:
        inventory_df = pd.DataFrame(
            products,
            columns=[
                "Product ID",
                "Product Name",
                "Available Stock",
                "Selling Price (₹)",
                "Low Stock Level",
                "Cost Price (₹)"
            ]
        )

        inventory_df["Inventory Value (₹)"] = (
            inventory_df["Available Stock"]
            * inventory_df["Selling Price (₹)"]
        )

        inventory_df["Stock Status"] = inventory_df.apply(
            lambda row: (
                "🔴 Out of Stock"
                if row["Available Stock"] == 0
                else (
                    "🟠 Low Stock"
                    if row["Available Stock"] <= row["Low Stock Level"]
                    else "🟢 In Stock"
                )
            ),
            axis=1
        )
    else:
        inventory_df = create_inventory_dataframe([])

    if not inventory_df.empty:

        st.markdown("#### 🔎 Search and Filter Products")

        col1, col2, col3 = st.columns(3)

        with col1:

            search_query = st.text_input(
                "Search Product",
                placeholder="Enter product name...",
                key="inventory_search"
            )

        with col2:

            stock_filter = st.selectbox(
                "Filter by Stock Status",
                [
                    "All",
                    "In Stock",
                    "Low Stock",
                    "Out of Stock"
                ],
                key="inventory_stock_filter"
            )

        with col3:

            sort_option = st.selectbox(
                "Sort Products",
                [
                    "Product Name",
                    "Highest Stock",
                    "Lowest Stock",
                    "Highest Value"
                ],
                key="inventory_sort"
            )

        filtered_inventory = inventory_df.copy()

        if search_query.strip():

            filtered_inventory = filtered_inventory[
                filtered_inventory["Product Name"].str.contains(
                    search_query.strip(),
                    case=False,
                    na=False,
                    regex=False
                )
            ]

        if stock_filter == "In Stock":

            filtered_inventory = filtered_inventory[
                filtered_inventory["Stock Status"] == "🟢 In Stock"
            ]

        elif stock_filter == "Low Stock":

            filtered_inventory = filtered_inventory[
                filtered_inventory["Stock Status"] == "🟠 Low Stock"
            ]

        elif stock_filter == "Out of Stock":

            filtered_inventory = filtered_inventory[
                filtered_inventory["Stock Status"] == "🔴 Out of Stock"
            ]

        if sort_option == "Product Name":

            filtered_inventory = filtered_inventory.sort_values(
                "Product Name",
                ascending=True
            )

        elif sort_option == "Highest Stock":

            filtered_inventory = filtered_inventory.sort_values(
                "Available Stock",
                ascending=False
            )

        elif sort_option == "Lowest Stock":

            filtered_inventory = filtered_inventory.sort_values(
                "Available Stock",
                ascending=True
            )

        elif sort_option == "Highest Value":

            filtered_inventory = filtered_inventory.sort_values(
                "Inventory Value (₹)",
                ascending=False
            )

        st.caption(
            f"Showing {len(filtered_inventory)} of "
            f"{len(inventory_df)} products"
        )

        if not filtered_inventory.empty:

            st.dataframe(
                filtered_inventory[
                    [
                        "Product Name",
                        "Available Stock",
                        "Selling Price (₹)",
                        "Cost Price (₹)",
                        "Inventory Value (₹)",
                        "Low Stock Level",
                        "Stock Status"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

        else:

            st.warning(
                "No products match your search or filter."
            )

        low_stock_products = inventory_df[
            inventory_df["Available Stock"]
            <= inventory_df["Low Stock Level"]
        ]

        if not low_stock_products.empty:

            st.divider()

            st.subheader("⚠️ Low Stock Alerts")

            st.warning(
                f"{len(low_stock_products)} product(s) need attention."
            )

            st.dataframe(
                low_stock_products[
                    [
                        "Product Name",
                        "Available Stock",
                        "Low Stock Level",
                        "Stock Status"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

    else:

        st.info(
            "Your inventory is empty. Add your first product above."
        )
# =====================================
# ADD NEW SALE
# =====================================
elif page == "Product Profitability Analysis":

    st.title("💰 Product Profitability Analysis")
    st.caption("Understand revenue, estimated costs, and profit for each product.")

    products_with_cost = get_all_products_with_cost()

    cost_df = pd.DataFrame(
        products_with_cost,
        columns=[
            "ID",
            "Product Name",
            "Stock",
            "Selling Price",
            "Low Stock Level",
            "Cost Price"
        ]
    )

    cost_df["Cost Price"] = pd.to_numeric(
        cost_df["Cost Price"], errors="coerce"
    )

    cost_mapping = dict(
        zip(cost_df["Product Name"], cost_df["Cost Price"])
    )

    if sales_df.empty:
        st.info("No sales data available for profitability analysis.")

    else:
        profitability_df = sales_df.copy()

        profitability_df["Quantity"] = pd.to_numeric(
            profitability_df["Quantity"], errors="coerce"
        ).fillna(0)

        profitability_df["Total (₹)"] = pd.to_numeric(
            profitability_df["Total (₹)"], errors="coerce"
        ).fillna(0)

        summary = profitability_df.groupby(
            "Product Name"
        ).agg(
            Units_Sold=("Quantity", "sum"),
            Revenue=("Total (₹)", "sum")
        ).reset_index()

        summary["Cost Price"] = summary["Product Name"].map(
            cost_mapping
        )

        summary["Cost Available"] = (
            summary["Cost Price"].notna()
            & (summary["Cost Price"] > 0)
        )

        summary["Estimated Cost"] = (
            summary["Units_Sold"] * summary["Cost Price"]
        )

        summary.loc[
            ~summary["Cost Available"], "Estimated Cost"
        ] = None

        summary["Estimated Profit"] = (
            summary["Revenue"] - summary["Estimated Cost"]
        )

        summary["Profit Margin (%)"] = (
            summary["Estimated Profit"]
            / summary["Revenue"].replace(0, float("nan"))
        ) * 100

        valid_summary = summary[
            summary["Cost Available"]
        ].copy()

        missing_summary = summary[
            ~summary["Cost Available"]
        ].copy()

        total_revenue = summary["Revenue"].sum()
        estimated_cost = valid_summary["Estimated Cost"].sum()
        estimated_profit = valid_summary["Estimated Profit"].sum()
        valid_revenue = valid_summary["Revenue"].sum()

        estimated_margin = (
            (estimated_profit / valid_revenue) * 100
            if valid_revenue > 0 else 0
        )

        st.divider()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Total Revenue", f"₹{total_revenue:,.2f}")
        col2.metric("Estimated COGS", f"₹{estimated_cost:,.2f}")
        col3.metric("Estimated Gross Profit", f"₹{estimated_profit:,.2f}")
        col4.metric("Estimated Gross Margin", f"{estimated_margin:.2f}%")

        st.divider()

        if not missing_summary.empty:
            st.warning(
                f"{len(missing_summary)} product(s) have missing or zero "
                "cost prices. Their profit is excluded from the estimated "
                "profit and margin calculations."
            )

        st.subheader("📊 Product-wise Gross Profit")

        if not valid_summary.empty:

            profit_chart = valid_summary.sort_values(
                "Estimated Profit", ascending=False
            )

            fig = px.bar(
                profit_chart,
                x="Product Name",
                y="Estimated Profit",
                color="Estimated Profit",
                color_continuous_scale="Teal",
                title="Estimated Gross Profit by Product",
                labels={
                    "Estimated Profit": "Estimated Profit (₹)",
                    "Product Name": "Product"
                }
            )

            fig.update_layout(
                height=420,
                xaxis_title="Product",
                yaxis_title="Estimated Profit (₹)"
            )

            st.plotly_chart(
                style_chart(fig),
                use_container_width=True
            )

            st.subheader("📋 Profitability Details")

            display_df = valid_summary[
                [
                    "Product Name",
                    "Units_Sold",
                    "Revenue",
                    "Cost Price",
                    "Estimated Cost",
                    "Estimated Profit",
                    "Profit Margin (%)"
                ]
            ].copy()

            display_df.columns = [
                "Product Name",
                "Units Sold",
                "Revenue (₹)",
                "Cost Price (₹)",
                "Estimated Cost (₹)",
                "Estimated Profit (₹)",
                "Profit Margin (%)"
            ]

            st.dataframe(
                display_df.sort_values(
                    "Estimated Profit (₹)", ascending=False
                ).round(2),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info(
                "Add valid cost prices to your products to see "
                "profitability charts and details."
            )

        if not missing_summary.empty:
            st.subheader("⚠️ Products with Missing Cost Prices")

            st.dataframe(
                missing_summary[
                    ["Product Name", "Units_Sold", "Revenue", "Cost Price"]
                ].rename(columns={
                    "Units_Sold": "Units Sold",
                    "Revenue": "Revenue (₹)",
                    "Cost Price": "Cost Price (₹)"
                }),
                use_container_width=True,
                hide_index=True
            )

        st.caption(
            "Note: Profit calculations use current product cost prices "
            "for historical sales. They are estimates, not exact historical "
            "profits. Update missing cost prices in Inventory Management."
        )


elif page == "Expense Management":

    st.title("💰 Expense Management")
    st.caption("Track and manage your business expenses.")
    # =====================================
    # ADD NEW EXPENSE
    # =====================================
    st.subheader("➕ Add New Expense")

    with st.form("add_expense_form"):

        col1, col2 = st.columns(2)

        with col1:
            expense_name = st.text_input(
                "Expense Name",
                placeholder="e.g. Office Rent"
            )

            category = st.selectbox(
                "Expense Category",
                [
                    "Rent",
                    "Salary",
                    "Electricity",
                    "Marketing",
                    "Transport",
                    "Maintenance",
                    "Internet",
                    "Other"
                ]
            )

        with col2:
            amount = st.number_input(
                "Expense Amount (₹)",
                min_value=0.0,
                step=100.0
            )

            expense_date = st.date_input(
                "Expense Date",
                value=date.today()
            )

        description = st.text_area(
            "Description (Optional)",
            placeholder="Add expense details..."
        )

        submitted = st.form_submit_button(
            "Save Expense",
            use_container_width=True
        )

        if submitted:

            if not expense_name.strip():
                st.error("Please enter an expense name.")

            elif amount <= 0:
                st.error("Expense amount must be greater than zero.")

            else:
                success, message = add_expense(
                    expense_name.strip(),
                    category,
                    amount,
                    expense_date.strftime("%Y-%m-%d"),
                    description.strip()
                )

                if success:
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    st.divider()
    st.subheader("📊 Expense Overview")

    expenses = get_all_expenses()

    if expenses:

        expense_df = pd.DataFrame(
            expenses,
            columns=[
                "Expense ID",
                "Expense Name",
                "Category",
                "Amount",
                "Expense Date",
                "Description"
            ]
        )

        expense_df["Amount"] = pd.to_numeric(
            expense_df["Amount"],
            errors="coerce"
        ).fillna(0)

        total_expenses = expense_df["Amount"].sum()
        total_records = len(expense_df)
        average_expense = expense_df["Amount"].mean()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Expenses",
            f"₹{total_expenses:,.2f}"
        )

        col2.metric(
            "Expense Records",
            f"{total_records:,}"
        )

        col3.metric(
            "Average Expense",
            f"₹{average_expense:,.2f}"
        )

        st.divider()
       
        st.subheader("📈 Expenses by Category")

        category_summary = expense_df.groupby(
            "Category"
        )["Amount"].sum().reset_index()

        fig = px.bar(
            category_summary,
            x="Category",
            y="Amount",
            color="Category",
            title="Business Expenses by Category",
            labels={
                "Amount": "Expense Amount (₹)"
            }
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        st.subheader("📋 Expense History")

        display_expenses = expense_df.drop(
            columns=["Expense ID"]
        ).copy()

        display_expenses.columns = [
            "Expense Name",
            "Category",
            "Amount (₹)",
            "Expense Date",
            "Description"
        ]

        st.dataframe(
            display_expenses,
            use_container_width=True,
            hide_index=True
        )

        st.subheader("🗑️ Delete Expense")

        expense_options = {
            f"{row['Expense Name']} | ₹{row['Amount']:,.2f} | "
            f"{row['Expense Date']} | ID: {row['Expense ID']}":
            int(row["Expense ID"])
            for _, row in expense_df.iterrows()
        }

        selected_expense = st.selectbox(
            "Select an expense to delete",
            list(expense_options.keys())
        )

        if st.button("Delete Selected Expense", type="secondary"):

            success, message = delete_expense(
                expense_options[selected_expense]
            )

            if success:
                st.success(message)
                st.rerun()
            else:
                st.error(message)

    else:
        st.info(
            "No expenses recorded yet. Add your first expense above!"
        )

elif page == "Add New Sale":

    st.title("🛒 Add New Sale")

    st.caption(
        "RECORD SALES, CUSTOMER DETAILS AND AUTOMATICALLY UPDATE INVENTORY"
    )

    st.divider()

    products = get_all_products()

    if products:

        available_products = [
            p for p in products if p[2] > 0
        ]

        if available_products:

            product_options = {
                p[1]: p for p in available_products
            }

            selected_product_name = st.selectbox(
                "Select Product",
                list(product_options.keys())
            )

            selected_product = product_options[
                selected_product_name
            ]

            available_stock = selected_product[2]
            saved_price = float(selected_product[3])

            st.info(
                f"Available stock: **{available_stock} units**"
            )

            with st.form("sales_form"):

                st.markdown("### 👤 Customer Information")

                customer_name = st.text_input(
                    "Customer Name",
                    placeholder="Enter customer name (optional)"
                )

                customer_phone = st.text_input(
                    "Customer Phone Number",
                    placeholder="Enter phone number (optional)"
                )

                st.caption(
                    "Leave both fields blank for a walk-in customer."
                )

                st.divider()

                col1, col2 = st.columns(2)

                with col1:

                    quantity = st.number_input(
                        "Quantity",
                        min_value=1,
                        max_value=int(available_stock),
                        value=1,
                        step=1
                    )

                with col2:

                    price = st.number_input(
                        "Selling Price per Item (₹)",
                        min_value=0.0,
                        value=saved_price,
                        step=10.0
                    )

                sale_date = st.date_input(
                    "Sale Date",
                    value=date.today()
                )

                total = quantity * price

                st.info(
                    f"Total Sale Amount: ₹{total:,.2f}"
                )

                submitted = st.form_submit_button(
                    "➕ Record Sale",
                    use_container_width=True
                )

                if submitted:

                    clean_customer_name = (
                        customer_name.strip()
                        if customer_name.strip()
                        else "Walk-in Customer"
                    )

                    clean_customer_phone = (
                        customer_phone.strip()
                        if customer_phone.strip()
                        else None
                    )

                    if (
                        clean_customer_phone
                        and not clean_customer_phone.isdigit()
                    ):

                        st.error(
                            "Phone number should contain digits only."
                        )

                    elif (
                        clean_customer_phone
                        and len(clean_customer_phone) < 10
                    ):

                        st.error(
                            "Please enter a valid phone number."
                        )

                    else:

                        success, message = add_sale(
                            selected_product_name,
                            int(quantity),
                            float(price),
                            float(total),
                            sale_date.isoformat(),
                            clean_customer_name,
                            clean_customer_phone
                        )

                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(message)

        else:

            st.warning(
                "All your products are out of stock. "
                "Please restock a product before recording a sale."
            )

            st.info(
                "Go to Inventory Management to add or restock products."
            )

    else:

        st.warning(
            "No products are available in your inventory yet."
        )

        st.info(
            "Go to Inventory Management and add your first product."
        )

elif page == "Sales History":

    st.title("📋 Sales History")

    st.caption(
        "VIEW AND MONITOR BUSINESS TRANSACTIONS"
    )

    st.divider()

    sales = get_all_sales()

    if sales:

        sales_df = pd.DataFrame(
            sales,
            columns=sales_columns
        )

        sales_df["Sale Date"] = pd.to_datetime(
            sales_df["Sale Date"],
            errors="coerce"
        ).dt.date

        sales_df["Customer Name"] = (
            sales_df["Customer Name"]
            .fillna("Walk-in Customer")
        )

        sales_df["Customer Phone"] = (
            sales_df["Customer Phone"]
            .fillna("")
        )

        st.dataframe(
            sales_df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Records",
            len(sales_df)
        )

        col2.metric(
            "Total Revenue",
            f"₹{sales_df['Total (₹)'].sum():,.2f}"
        )

        identified_customers = prepare_customer_data(sales_df)

        col3.metric(
            "Unique Customers",
            identified_customers["Customer Key"].nunique()
        )

    else:

        st.info(
            "No sales records found. Add your first sale!"
        )

elif page == "Export Reports":

    st.title("📥 Export Sales Reports")

    st.caption(
        "DOWNLOAD YOUR BUSINESS DATA FOR FURTHER ANALYSIS"
    )

    st.divider()

    sales = get_all_sales()

    if sales:

        sales_df = pd.DataFrame(
            sales,
            columns=sales_columns
        )

        sales_df["Sale Date"] = pd.to_datetime(
            sales_df["Sale Date"],
            errors="coerce"
        ).dt.date

        sales_df["Customer Name"] = (
            sales_df["Customer Name"]
            .fillna("Walk-in Customer")
        )

        sales_df["Customer Phone"] = (
            sales_df["Customer Phone"]
            .fillna("")
        )

        st.subheader("Choose Export Date Range")

        export_option = st.selectbox(
            "Select Report Period",
            [
                "All Time",
                "Today",
                "Last 7 Days",
                "This Month",
                "Custom Date Range"
            ],
            key="export_filter"
        )

        today = date.today()

        if export_option == "Today":

            start_date = today
            end_date = today

        elif export_option == "Last 7 Days":

            start_date = today - timedelta(days=6)
            end_date = today

        elif export_option == "This Month":

            start_date = today.replace(day=1)
            end_date = today

        elif export_option == "Custom Date Range":

            col1, col2 = st.columns(2)

            with col1:

                start_date = st.date_input(
                    "Start Date",
                    value=today - timedelta(days=30),
                    key="export_start"
                )

            with col2:

                end_date = st.date_input(
                    "End Date",
                    value=today,
                    key="export_end"
                )

        else:

            start_date = None
            end_date = None

        if (
            export_option == "Custom Date Range"
            and start_date > end_date
        ):

            st.error(
                "Start date cannot be after end date."
            )

            export_df = sales_df.iloc[0:0].copy()

        elif export_option == "All Time":

            export_df = sales_df.copy()

        else:

            export_df = sales_df[
                (sales_df["Sale Date"] >= start_date)
                & (sales_df["Sale Date"] <= end_date)
            ].copy()

        st.divider()

        st.subheader("📊 Report Summary")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Records",
            len(export_df)
        )

        col2.metric(
            "Total Revenue",
            f"₹{export_df['Total (₹)'].sum():,.2f}"
        )

        col3.metric(
            "Units Sold",
            int(export_df["Quantity"].sum())
        )

        st.divider()

        st.subheader("⬇️ Download Your Report")

        if not export_df.empty:

            csv_data = export_df.to_csv(
                index=False
            ).encode("utf-8-sig")

            excel_data = create_excel_report(export_df)

            col1, col2 = st.columns(2)

            with col1:

                st.download_button(
                    label="📗 Download Excel Report",
                    data=excel_data,
                    file_name="Smart_Business_Sales_Report.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

            with col2:

                st.download_button(
                    label="📄 Download CSV Report",
                    data=csv_data,
                    file_name="Smart_Business_Sales_Report.csv",
                    mime="text/csv",
                    use_container_width=True
                )

            st.markdown("#### Report Preview")

            st.dataframe(
                export_df,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.warning(
                "No sales records found for this report period."
            )

    else:

        st.info(
            "No sales records available. Add sales before exporting reports."
        )
st.divider()

st.caption(
    "© Smart Business Manager | Python | Streamlit | SQLite "
    "| BY AKANKSHA PAWAR"
)