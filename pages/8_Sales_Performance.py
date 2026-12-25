import pandas as pd
import streamlit as st
import plotly.express as px

from database import get_all_sales


# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Sales Performance",
    page_icon="📊",
    layout="wide"
)


# =====================================
# CUSTOM STYLING
# =====================================

st.markdown("""
<style>

.stApp {
    background-color: #0b1120;
}

.main-title {
    font-size: 34px;
    font-weight: 800;
    color: #f8fafc;
}

.subtitle {
    color: #94a3b8;
    font-size: 15px;
    margin-bottom: 20px;
}

.kpi-card {
    background: linear-gradient(135deg, #172554, #111827);
    padding: 20px;
    border-radius: 15px;
    border: 1px solid #263b63;
    min-height: 135px;
}

.kpi-icon {
    font-size: 25px;
}

.kpi-label {
    color: #a5b4cc;
    font-size: 13px;
    margin-top: 8px;
}

.kpi-value {
    color: #ffffff;
    font-size: 25px;
    font-weight: 800;
    margin-top: 7px;
}

.section-heading {
    font-size: 21px;
    font-weight: 750;
    color: #f8fafc;
    margin-top: 15px;
    margin-bottom: 12px;
}

</style>
""", unsafe_allow_html=True)


# =====================================
# KPI CARD FUNCTION
# =====================================

def display_kpi(icon, label, value):

    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-icon">{icon}</div>
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
    </div>
    """, unsafe_allow_html=True)


# =====================================
# CHART STYLING
# =====================================

def style_chart(fig, height=400):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0b1120",
        plot_bgcolor="#111827",
        height=height,
        margin=dict(l=20, r=20, t=65, b=35),
        font=dict(
            family="Arial",
            color="#cbd5e1",
            size=12
        ),
        title=dict(
            font=dict(size=18, color="#f8fafc"),
            x=0.02
        ),
        xaxis=dict(showgrid=False),
        yaxis=dict(
            gridcolor="#273449",
            zeroline=False
        ),
        hoverlabel=dict(
            bgcolor="#172033",
            font_size=13,
            font_color="white"
        )
    )

    return fig


# =====================================
# PAGE HEADER
# =====================================

st.markdown(
    '<div class="main-title">📊 Sales Performance Analysis</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Understand product performance, revenue trends and business growth.</div>',
    unsafe_allow_html=True
)

st.divider()


# =====================================
# LOAD SALES DATA
# =====================================

sales = get_all_sales()

if not sales:
    st.warning("No sales data available. Please add sales first.")
    st.stop()


df = pd.DataFrame(
    sales,
    columns=[
        "Sale ID",
        "Product Name",
        "Quantity",
        "Price",
        "Total",
        "Sale Date",
        "Customer Name",
        "Customer Phone"
    ]
)


# =====================================
# DATA CLEANING
# =====================================

df["Sale Date"] = pd.to_datetime(
    df["Sale Date"],
    errors="coerce"
)

df["Total"] = pd.to_numeric(
    df["Total"],
    errors="coerce"
)

df["Quantity"] = pd.to_numeric(
    df["Quantity"],
    errors="coerce"
)

df = df.dropna(
    subset=["Sale Date", "Total", "Quantity"]
)

if df.empty:
    st.warning("No valid sales records available.")
    st.stop()


# =====================================
# DATE FILTER
# =====================================

st.markdown(
    '<div class="section-heading">📅 Filter Sales Data</div>',
    unsafe_allow_html=True
)

min_date = df["Sale Date"].min().date()
max_date = df["Sale Date"].max().date()

date_range = st.date_input(
    "Select date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:

    start_date, end_date = date_range

    filtered_df = df[
        (df["Sale Date"].dt.date >= start_date)
        & (df["Sale Date"].dt.date <= end_date)
    ].copy()

else:
    st.info("Please select both a start date and an end date.")
    st.stop()


if filtered_df.empty:
    st.warning("No sales found for the selected date range.")
    st.stop()


st.divider()


# =====================================
# KPI CALCULATIONS
# =====================================

total_revenue = filtered_df["Total"].sum()

total_orders = filtered_df["Sale ID"].nunique()

total_units = filtered_df["Quantity"].sum()

average_order_value = (
    total_revenue / total_orders
    if total_orders > 0 else 0
)


# =====================================
# KPI DASHBOARD
# =====================================

st.markdown(
    '<div class="section-heading">📈 Business Performance Overview</div>',
    unsafe_allow_html=True
)

col1, col2, col3, col4 = st.columns(4)

with col1:
    display_kpi(
        "💰",
        "Total Revenue",
        f"₹{total_revenue:,.0f}"
    )

with col2:
    display_kpi(
        "🛒",
        "Total Orders",
        f"{total_orders:,}"
    )

with col3:
    display_kpi(
        "📦",
        "Units Sold",
        f"{total_units:,.0f}"
    )

with col4:
    display_kpi(
        "💳",
        "Average Order Value",
        f"₹{average_order_value:,.0f}"
    )


st.divider()


# =====================================
# PRODUCT PERFORMANCE
# =====================================

st.markdown(
    '<div class="section-heading">🏆 Product Performance Ranking</div>',
    unsafe_allow_html=True
)

product_performance = (
    filtered_df.groupby("Product Name")
    .agg(
        Total_Revenue=("Total", "sum"),
        Units_Sold=("Quantity", "sum"),
        Total_Orders=("Sale ID", "nunique")
    )
    .reset_index()
    .sort_values("Total_Revenue", ascending=False)
)

if not product_performance.empty:

    best_product = product_performance.iloc[0]

    lowest_product = product_performance.iloc[-1]

    col1, col2 = st.columns(2)

    with col1:
        st.success(
            f"🏆 Highest Revenue Product: "
            f"**{best_product['Product Name']}** "
            f"(₹{best_product['Total_Revenue']:,.2f})"
        )

    with col2:
        st.info(
            f"📉 Lowest Revenue Product: "
            f"**{lowest_product['Product Name']}** "
            f"(₹{lowest_product['Total_Revenue']:,.2f})"
        )


# =====================================
# TOP PRODUCT REVENUE CHART
# =====================================

top_products = product_performance.head(10)

product_chart = px.bar(
    top_products.sort_values("Total_Revenue"),
    x="Total_Revenue",
    y="Product Name",
    orientation="h",
    text="Total_Revenue",
    title="Top 10 Products by Revenue"
)

product_chart.update_traces(
    texttemplate="₹%{text:,.0f}",
    textposition="outside"
)

product_chart.update_layout(
    xaxis_title="Revenue (₹)",
    yaxis_title="Product",
    showlegend=False
)

st.plotly_chart(
    style_chart(product_chart, 450),
    use_container_width=True
)


# =====================================
# PRODUCT UNITS CHART
# =====================================

units_chart = px.bar(
    product_performance.sort_values(
        "Units_Sold",
        ascending=False
    ).head(10),
    x="Product Name",
    y="Units_Sold",
    text="Units_Sold",
    title="Top 10 Products by Units Sold"
)

units_chart.update_traces(
    textposition="outside"
)

units_chart.update_layout(
    xaxis_title="Product",
    yaxis_title="Units Sold"
)

st.plotly_chart(
    style_chart(units_chart, 400),
    use_container_width=True
)


# =====================================
# REVENUE TREND ANALYSIS
# =====================================

st.divider()

st.markdown(
    '<div class="section-heading">📅 Revenue Trend Analysis</div>',
    unsafe_allow_html=True
)

trend_option = st.selectbox(
    "Select analysis period",
    ["Daily", "Weekly", "Monthly"]
)

trend_df = filtered_df.copy()

if trend_option == "Daily":

    trend_df["Period"] = (
        trend_df["Sale Date"].dt.strftime("%d %b %Y")
    )

    trend_df["Sort_Date"] = (
        trend_df["Sale Date"].dt.normalize()
    )

elif trend_option == "Weekly":

    trend_df["Sort_Date"] = (
        trend_df["Sale Date"].dt.to_period("W").dt.start_time
    )

    trend_df["Period"] = (
        trend_df["Sort_Date"].dt.strftime("Week of %d %b %Y")
    )

else:

    trend_df["Sort_Date"] = (
        trend_df["Sale Date"].dt.to_period("M").dt.start_time
    )

    trend_df["Period"] = (
        trend_df["Sort_Date"].dt.strftime("%b %Y")
    )


revenue_trend = (
    trend_df.groupby(["Sort_Date", "Period"])
    .agg(
        Revenue=("Total", "sum"),
        Orders=("Sale ID", "nunique"),
        Units=("Quantity", "sum")
    )
    .reset_index()
    .sort_values("Sort_Date")
)


# =====================================
# REVENUE TREND CHART
# =====================================

trend_chart = px.line(
    revenue_trend,
    x="Period",
    y="Revenue",
    markers=True,
    text="Revenue",
    title=f"{trend_option} Revenue Trend"
)

trend_chart.update_traces(
    line=dict(width=3),
    marker=dict(size=9),
    texttemplate="₹%{text:,.0f}",
    textposition="top center"
)

trend_chart.update_layout(
    xaxis_title=trend_option,
    yaxis_title="Revenue (₹)"
)

st.plotly_chart(
    style_chart(trend_chart, 420),
    use_container_width=True
)


# =====================================
# ORDERS AND UNITS COMPARISON
# =====================================

col1, col2 = st.columns(2)

with col1:

    orders_chart = px.bar(
        revenue_trend,
        x="Period",
        y="Orders",
        text="Orders",
        title=f"{trend_option} Order Comparison"
    )

    orders_chart.update_traces(
        textposition="outside"
    )

    st.plotly_chart(
        style_chart(orders_chart, 350),
        use_container_width=True
    )


with col2:

    quantity_chart = px.bar(
        revenue_trend,
        x="Period",
        y="Units",
        text="Units",
        title=f"{trend_option} Units Sold"
    )

    quantity_chart.update_traces(
        textposition="outside"
    )

    st.plotly_chart(
        style_chart(quantity_chart, 350),
        use_container_width=True
    )


# =====================================
# REVENUE GROWTH ANALYSIS
# =====================================

st.divider()

st.markdown(
    '<div class="section-heading">📈 Revenue Growth Analysis</div>',
    unsafe_allow_html=True
)

growth_df = revenue_trend.copy()

growth_df["Revenue Growth (%)"] = (
    growth_df["Revenue"].pct_change() * 100
)

growth_df["Revenue Growth (%)"] = (
    growth_df["Revenue Growth (%)"].replace(
        [float("inf"), float("-inf")],
        pd.NA
    )
)

growth_df["Revenue Growth (%)"] = (
    growth_df["Revenue Growth (%)"].fillna(0)
)

growth_chart = px.bar(
    growth_df,
    x="Period",
    y="Revenue Growth (%)",
    text="Revenue Growth (%)",
    title="Period-over-Period Revenue Growth"
)

growth_chart.update_traces(
    texttemplate="%{text:.1f}%",
    textposition="outside"
)

growth_chart.add_hline(
    y=0,
    line_dash="dash",
    line_width=1
)

growth_chart.update_layout(
    xaxis_title="Period",
    yaxis_title="Revenue Growth (%)"
)

st.plotly_chart(
    style_chart(growth_chart, 400),
    use_container_width=True
)


# =====================================
# PRODUCT PERFORMANCE TABLE
# =====================================

st.markdown(
    '<div class="section-heading">📋 Detailed Product Performance</div>',
    unsafe_allow_html=True
)

display_products = product_performance.copy()

display_products.columns = [
    "Product Name",
    "Total Revenue (₹)",
    "Units Sold",
    "Total Orders"
]

st.dataframe(
    display_products,
    use_container_width=True,
    hide_index=True
)


# =====================================
# BUSINESS INSIGHTS
# =====================================

st.divider()

st.markdown(
    '<div class="section-heading">💡 Smart Business Insights</div>',
    unsafe_allow_html=True
)

st.info(
    f"Your business generated ₹{total_revenue:,.2f} "
    f"from {total_orders} orders in the selected period."
)

st.success(
    f"{best_product['Product Name']} is your highest "
    f"revenue-generating product."
)

if len(revenue_trend) >= 2:

    previous_revenue = revenue_trend["Revenue"].iloc[-2]
    latest_revenue = revenue_trend["Revenue"].iloc[-1]

    if previous_revenue > 0:

        growth = (
            (latest_revenue - previous_revenue)
            / previous_revenue
        ) * 100

        if growth > 0:
            st.success(
                f"Revenue increased by {growth:.2f}% "
                f"compared with the previous period."
            )

        elif growth < 0:
            st.warning(
                f"Revenue decreased by {abs(growth):.2f}% "
                f"compared with the previous period."
            )

        else:
            st.info("Revenue remained unchanged.")

    else:
        st.info(
            "The previous period had zero revenue, "
            "so percentage growth cannot be calculated."
        )

else:
    st.info(
        "More than one period is needed to calculate "
        "revenue growth."
    )
