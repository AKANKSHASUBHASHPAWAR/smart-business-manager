import pandas as pd
import streamlit as st
import plotly.express as px

from database import get_all_sales


# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Customer Segmentation",
    page_icon="👥",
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

def style_chart(fig, height=380):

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
    '<div class="main-title">👥 Customer Segmentation</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Understand customer value, spending behaviour and purchase frequency.</div>',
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
).copy()

if df.empty:
    st.warning("No valid sales records available.")
    st.stop()


df["Customer Name"] = (
    df["Customer Name"]
    .fillna("")
    .astype(str)
    .str.strip()
)

df["Customer Phone"] = (
    df["Customer Phone"]
    .fillna("")
    .astype(str)
    .str.strip()
)


# =====================================
# IDENTIFY CUSTOMERS
# =====================================

df["Normalized Name"] = (
    df["Customer Name"]
    .str.lower()
    .str.replace(r"\s+", " ", regex=True)
    .str.strip()
)

df["Normalized Phone"] = (
    df["Customer Phone"]
    .str.replace(r"\D", "", regex=True)
)

walk_in_names = [
    "",
    "walk-in customer",
    "walk in customer"
]

df = df[
    ~df["Normalized Name"].isin(walk_in_names)
].copy()

if df.empty:
    st.warning(
        "No identifiable customer records found. "
        "Add sales with customer names or phone numbers first."
    )
    st.stop()


# Use phone number as the customer identity when available.
# Otherwise, use the normalized customer name.

df["Customer Key"] = df.apply(
    lambda row: (
        "PHONE_" + row["Normalized Phone"]
        if row["Normalized Phone"]
        else "NAME_" + row["Normalized Name"]
    ),
    axis=1
)


# =====================================
# DATE FILTER
# =====================================

st.markdown(
    '<div class="section-heading">📅 Filter Customer Data</div>',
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
    st.warning("No customer sales found for the selected date range.")
    st.stop()


st.divider()


# =====================================
# CUSTOMER SUMMARY
# =====================================

filtered_df = filtered_df.sort_values("Sale Date")

customer_data = (
    filtered_df.groupby("Customer Key")
    .agg(
        Customer=("Customer Name", "last"),
        Total_Spending=("Total", "sum"),
        Total_Orders=("Sale ID", "nunique"),
        Units_Purchased=("Quantity", "sum"),
        Last_Purchase=("Sale Date", "max")
    )
    .reset_index()
)


customer_data["Average_Order_Value"] = (
    customer_data["Total_Spending"]
    / customer_data["Total_Orders"].replace(0, 1)
)


# =====================================
# CUSTOMER SEGMENTATION
# =====================================

# Customers are ranked by total spending.
# Top 25% = High Value
# Middle 50% = Medium Value
# Bottom 25% = Low Value

customer_data["Spending_Percentile"] = (
    customer_data["Total_Spending"]
    .rank(method="average", pct=True)
)

customer_data["Segment"] = customer_data[
    "Spending_Percentile"
].apply(
    lambda value:
        "High Value" if value >= 0.75
        else "Medium Value" if value >= 0.25
        else "Low Value"
)


customer_data = customer_data.sort_values(
    "Total_Spending",
    ascending=False
).reset_index(drop=True)


# =====================================
# KPI CALCULATIONS
# =====================================

total_customers = len(customer_data)

total_customer_revenue = customer_data[
    "Total_Spending"
].sum()

average_customer_spending = (
    total_customer_revenue / total_customers
    if total_customers > 0 else 0
)

repeat_customers = (
    customer_data["Total_Orders"] > 1
).sum()

high_value_customers = (
    customer_data["Segment"] == "High Value"
).sum()

medium_value_customers = (
    customer_data["Segment"] == "Medium Value"
).sum()

low_value_customers = (
    customer_data["Segment"] == "Low Value"
).sum()


# =====================================
# CUSTOMER KPI DASHBOARD
# =====================================

st.markdown(
    '<div class="section-heading">📊 Customer Overview</div>',
    unsafe_allow_html=True
)

col1, col2, col3, col4 = st.columns(4)

with col1:
    display_kpi(
        "👥",
        "Total Customers",
        f"{total_customers:,}"
    )

with col2:
    display_kpi(
        "💰",
        "Customer Revenue",
        f"₹{total_customer_revenue:,.0f}"
    )

with col3:
    display_kpi(
        "🛍️",
        "Repeat Customers",
        f"{repeat_customers:,}"
    )

with col4:
    display_kpi(
        "💳",
        "Average Customer Spending",
        f"₹{average_customer_spending:,.0f}"
    )


st.divider()


# =====================================
# CUSTOMER SEGMENT CARDS
# =====================================

st.markdown(
    '<div class="section-heading">🎯 Customer Value Segments</div>',
    unsafe_allow_html=True
)

col1, col2, col3 = st.columns(3)

with col1:
    display_kpi(
        "💎",
        "High-Value Customers",
        f"{high_value_customers:,}"
    )

with col2:
    display_kpi(
        "⭐",
        "Medium-Value Customers",
        f"{medium_value_customers:,}"
    )

with col3:
    display_kpi(
        "🌱",
        "Low-Value Customers",
        f"{low_value_customers:,}"
    )


st.caption(
    "Segmentation is based on customer spending rank within the selected date range. "
    "It is a rule-based analysis, not a machine-learning prediction."
)


st.divider()


# =====================================
# CUSTOMER SEGMENTATION CHART
# =====================================

st.markdown(
    '<div class="section-heading">📈 Customer Segment Distribution</div>',
    unsafe_allow_html=True
)

segment_summary = (
    customer_data.groupby("Segment")
    .agg(
        Customers=("Customer Key", "count"),
        Revenue=("Total_Spending", "sum")
    )
    .reset_index()
)

segment_order = [
    "High Value",
    "Medium Value",
    "Low Value"
]

segment_summary["Segment"] = pd.Categorical(
    segment_summary["Segment"],
    categories=segment_order,
    ordered=True
)

segment_summary = segment_summary.sort_values("Segment")


col1, col2 = st.columns(2)

with col1:

    segment_pie = px.pie(
        segment_summary,
        names="Segment",
        values="Customers",
        hole=0.55,
        title="Customers by Value Segment"
    )

    segment_pie.update_traces(
        textinfo="percent+label",
        textfont_size=12
    )

    st.plotly_chart(
        style_chart(segment_pie, 380),
        use_container_width=True
    )


with col2:

    segment_bar = px.bar(
        segment_summary,
        x="Segment",
        y="Revenue",
        text="Revenue",
        title="Revenue by Customer Segment"
    )

    segment_bar.update_traces(
        texttemplate="₹%{text:,.0f}",
        textposition="outside"
    )

    segment_bar.update_layout(
        xaxis_title="Customer Segment",
        yaxis_title="Revenue (₹)"
    )

    st.plotly_chart(
        style_chart(segment_bar, 380),
        use_container_width=True
    )


st.divider()


# =====================================
# TOP CUSTOMERS BY SPENDING
# =====================================

st.markdown(
    '<div class="section-heading">🏆 Top Customers by Spending</div>',
    unsafe_allow_html=True
)

top_customers = customer_data.head(10).copy()

top_chart = px.bar(
    top_customers.sort_values("Total_Spending"),
    x="Total_Spending",
    y="Customer",
    orientation="h",
    text="Total_Spending",
    color="Segment",
    title="Top 10 Customers by Total Spending"
)

top_chart.update_traces(
    texttemplate="₹%{text:,.0f}",
    textposition="outside"
)

top_chart.update_layout(
    xaxis_title="Total Spending (₹)",
    yaxis_title="Customer"
)

st.plotly_chart(
    style_chart(top_chart, 450),
    use_container_width=True
)


st.divider()


# =====================================
# PURCHASE FREQUENCY ANALYSIS
# =====================================

st.markdown(
    '<div class="section-heading">🔁 Customer Purchase Frequency</div>',
    unsafe_allow_html=True
)

frequency_data = (
    customer_data["Total_Orders"]
    .value_counts()
    .sort_index()
    .reset_index()
)

frequency_data.columns = [
    "Number of Orders",
    "Number of Customers"
]

frequency_chart = px.bar(
    frequency_data,
    x="Number of Orders",
    y="Number of Customers",
    text="Number of Customers",
    title="Customers by Number of Orders"
)

frequency_chart.update_traces(
    textposition="outside"
)

frequency_chart.update_layout(
    xaxis_title="Number of Orders",
    yaxis_title="Number of Customers"
)

st.plotly_chart(
    style_chart(frequency_chart, 400),
    use_container_width=True
)


st.divider()


# =====================================
# CUSTOMER SPENDING DISTRIBUTION
# =====================================

st.markdown(
    '<div class="section-heading">💰 Customer Spending Analysis</div>',
    unsafe_allow_html=True
)

spending_chart = px.histogram(
    customer_data,
    x="Total_Spending",
    nbins=15,
    title="Distribution of Customer Spending"
)

spending_chart.update_layout(
    xaxis_title="Total Customer Spending (₹)",
    yaxis_title="Number of Customers"
)

st.plotly_chart(
    style_chart(spending_chart, 400),
    use_container_width=True
)


st.divider()


# =====================================
# CUSTOMER RANKING TABLE
# =====================================

st.markdown(
    '<div class="section-heading">📋 Detailed Customer Ranking</div>',
    unsafe_allow_html=True
)

display_customers = customer_data.copy()

display_customers.insert(
    0,
    "Rank",
    range(1, len(display_customers) + 1)
)

display_customers = display_customers[
    [
        "Rank",
        "Customer",
        "Segment",
        "Total_Spending",
        "Total_Orders",
        "Units_Purchased",
        "Average_Order_Value",
        "Last_Purchase"
    ]
]

display_customers.columns = [
    "Rank",
    "Customer Name",
    "Customer Segment",
    "Total Spending (₹)",
    "Total Orders",
    "Units Purchased",
    "Average Order Value (₹)",
    "Last Purchase"
]

display_customers["Last Purchase"] = (
    display_customers["Last Purchase"].dt.strftime("%d %b %Y")
)

st.dataframe(
    display_customers,
    use_container_width=True,
    hide_index=True
)


st.divider()


# =====================================
# SMART CUSTOMER INSIGHTS
# =====================================

st.markdown(
    '<div class="section-heading">💡 Smart Customer Insights</div>',
    unsafe_allow_html=True
)

best_customer = customer_data.iloc[0]

st.success(
    f"🏆 {best_customer['Customer']} is your highest-spending customer "
    f"with total spending of ₹{best_customer['Total_Spending']:,.2f}."
)

if total_customers > 0:

    repeat_percentage = (
        repeat_customers / total_customers
    ) * 100

    st.info(
        f"🔁 {repeat_percentage:.1f}% of identifiable customers "
        f"made more than one purchase in the selected period."
    )

high_value_revenue = customer_data.loc[
    customer_data["Segment"] == "High Value",
    "Total_Spending"
].sum()

high_value_revenue_percentage = (
    high_value_revenue / total_customer_revenue * 100
    if total_customer_revenue > 0 else 0
)

st.info(
    f"💎 High-value customers contribute "
    f"{high_value_revenue_percentage:.1f}% of identifiable customer revenue."
)

if low_value_customers > 0:

    st.warning(
        f"🌱 You have {low_value_customers} low-value customers. "
        "Consider targeted offers or follow-up communication "
        "to encourage repeat purchases."
    )

else:

    st.success(
        "All identified customers are in the medium or high spending segments."
    )

st.caption(
    "Note: Results depend on the selected date range and the customer details "
    "entered when recording sales. Customers without identifiable details "
    "are excluded."
)
