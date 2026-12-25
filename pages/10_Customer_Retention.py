import pandas as pd
import streamlit as st
import plotly.express as px

from datetime import date
from database import get_all_sales


# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Customer Retention",
    page_icon="🔄",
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
    '<div class="main-title">🔄 Customer Retention Analysis</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Measure repeat purchases, customer activity and retention opportunities.</div>',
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

df = df.dropna(
    subset=["Sale Date", "Total"]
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

df = df[
    ~df["Normalized Name"].isin(
        ["", "walk-in customer", "walk in customer"]
    )
].copy()

if df.empty:
    st.warning(
        "No identifiable customers found. "
        "Please record sales with customer details."
    )
    st.stop()


# =====================================
# CUSTOMER IDENTIFICATION
# =====================================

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
    '<div class="section-heading">📅 Filter Analysis Period</div>',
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
    st.warning("No customer purchases found in this period.")
    st.stop()


st.divider()


# =====================================
# CUSTOMER ACTIVITY SETTINGS
# =====================================

st.markdown(
    '<div class="section-heading">⚙️ Customer Activity Settings</div>',
    unsafe_allow_html=True
)

col1, col2 = st.columns(2)

with col1:
    active_days = st.number_input(
        "Active customer: purchased within (days)",
        min_value=1,
        max_value=365,
        value=30
    )

with col2:
    at_risk_days = st.number_input(
        "At-risk customer: purchased within (days)",
        min_value=int(active_days) + 1,
        max_value=730,
        value=max(60, int(active_days) + 1)
    )


# =====================================
# CUSTOMER SUMMARY
# =====================================

customer_data = (
    filtered_df.sort_values("Sale Date")
    .groupby("Customer Key")
    .agg(
        Customer=("Customer Name", "last"),
        Total_Orders=("Sale ID", "nunique"),
        Total_Spending=("Total", "sum"),
        First_Purchase=("Sale Date", "min"),
        Last_Purchase=("Sale Date", "max")
    )
    .reset_index()
)


# =====================================
# REPEAT CUSTOMER CLASSIFICATION
# =====================================

customer_data["Customer Type"] = customer_data[
    "Total_Orders"
].apply(
    lambda orders:
        "Repeat Customer" if orders > 1
        else "One-Time Customer"
)


# =====================================
# DAYS SINCE LAST PURCHASE
# =====================================

analysis_date = pd.Timestamp(date.today())

customer_data["Days Since Last Purchase"] = (
    analysis_date - customer_data["Last_Purchase"].dt.normalize()
).dt.days.clip(lower=0)


# =====================================
# CUSTOMER ACTIVITY STATUS
# =====================================

def classify_activity(days):

    if days <= active_days:
        return "Active"

    elif days <= at_risk_days:
        return "At Risk"

    else:
        return "Inactive"


customer_data["Activity Status"] = (
    customer_data["Days Since Last Purchase"]
    .apply(classify_activity)
)


# =====================================
# CUSTOMER KPI CALCULATIONS
# =====================================

total_customers = len(customer_data)

repeat_customers = (
    customer_data["Customer Type"] == "Repeat Customer"
).sum()

one_time_customers = (
    customer_data["Customer Type"] == "One-Time Customer"
).sum()

retention_rate = (
    repeat_customers / total_customers * 100
    if total_customers > 0 else 0
)

active_customers = (
    customer_data["Activity Status"] == "Active"
).sum()

at_risk_customers = (
    customer_data["Activity Status"] == "At Risk"
).sum()

inactive_customers = (
    customer_data["Activity Status"] == "Inactive"
).sum()


# =====================================
# CUSTOMER KPI DASHBOARD
# =====================================

st.markdown(
    '<div class="section-heading">📊 Customer Retention Overview</div>',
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
        "🔁",
        "Repeat Customers",
        f"{repeat_customers:,}"
    )

with col3:
    display_kpi(
        "📈",
        "Repeat Customer Rate",
        f"{retention_rate:.1f}%"
    )

with col4:
    display_kpi(
        "🛍️",
        "One-Time Customers",
        f"{one_time_customers:,}"
    )


st.divider()


# =====================================
# CUSTOMER ACTIVITY KPI CARDS
# =====================================

st.markdown(
    '<div class="section-heading">⚡ Customer Activity Overview</div>',
    unsafe_allow_html=True
)

col1, col2, col3 = st.columns(3)

with col1:
    display_kpi(
        "🟢",
        "Active Customers",
        f"{active_customers:,}"
    )

with col2:
    display_kpi(
        "🟠",
        "At-Risk Customers",
        f"{at_risk_customers:,}"
    )

with col3:
    display_kpi(
        "🔴",
        "Inactive Customers",
        f"{inactive_customers:,}"
    )


st.caption(
    "Activity status is based on days since the last purchase, "
    "using the thresholds selected above."
)


st.divider()


# =====================================
# REPEAT VS ONE-TIME ANALYSIS
# =====================================

st.markdown(
    '<div class="section-heading">🔁 Repeat vs. One-Time Customers</div>',
    unsafe_allow_html=True
)

type_summary = (
    customer_data["Customer Type"]
    .value_counts()
    .reset_index()
)

type_summary.columns = [
    "Customer Type",
    "Customers"
]

col1, col2 = st.columns(2)

with col1:

    type_pie = px.pie(
        type_summary,
        names="Customer Type",
        values="Customers",
        hole=0.55,
        title="Customer Purchase Behaviour"
    )

    type_pie.update_traces(
        textinfo="percent+label"
    )

    st.plotly_chart(
        style_chart(type_pie, 380),
        use_container_width=True
    )


with col2:

    type_bar = px.bar(
        type_summary,
        x="Customer Type",
        y="Customers",
        text="Customers",
        title="Customer Type Comparison"
    )

    type_bar.update_traces(
        textposition="outside"
    )

    st.plotly_chart(
        style_chart(type_bar, 380),
        use_container_width=True
    )


st.divider()


# =====================================
# CUSTOMER ACTIVITY DISTRIBUTION
# =====================================

st.markdown(
    '<div class="section-heading">⚡ Customer Activity Distribution</div>',
    unsafe_allow_html=True
)

activity_order = [
    "Active",
    "At Risk",
    "Inactive"
]

activity_summary = (
    customer_data["Activity Status"]
    .value_counts()
    .reindex(activity_order, fill_value=0)
    .reset_index()
)

activity_summary.columns = [
    "Activity Status",
    "Customers"
]

col1, col2 = st.columns(2)

with col1:

    activity_pie = px.pie(
        activity_summary,
        names="Activity Status",
        values="Customers",
        hole=0.55,
        title="Customer Activity Breakdown"
    )

    activity_pie.update_traces(
        textinfo="percent+label"
    )

    st.plotly_chart(
        style_chart(activity_pie, 380),
        use_container_width=True
    )


with col2:

    activity_bar = px.bar(
        activity_summary,
        x="Activity Status",
        y="Customers",
        text="Customers",
        title="Customers by Activity Status"
    )

    activity_bar.update_traces(
        textposition="outside"
    )

    st.plotly_chart(
        style_chart(activity_bar, 380),
        use_container_width=True
    )


st.divider()


# =====================================
# CUSTOMER PURCHASE FREQUENCY
# =====================================

st.markdown(
    '<div class="section-heading">🛒 Purchase Frequency Analysis</div>',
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
    title="Customers by Number of Purchases"
)

frequency_chart.update_traces(
    textposition="outside"
)

st.plotly_chart(
    style_chart(frequency_chart, 400),
    use_container_width=True
)


st.divider()


# =====================================
# DAYS SINCE LAST PURCHASE
# =====================================

st.markdown(
    '<div class="section-heading">📅 Days Since Last Purchase</div>',
    unsafe_allow_html=True
)

days_chart = px.histogram(
    customer_data,
    x="Days Since Last Purchase",
    nbins=15,
    title="Distribution of Days Since Last Purchase"
)

days_chart.update_layout(
    xaxis_title="Days Since Last Purchase",
    yaxis_title="Number of Customers"
)

st.plotly_chart(
    style_chart(days_chart, 400),
    use_container_width=True
)


st.divider()


# =====================================
# CUSTOMER FOLLOW-UP LIST
# =====================================

st.markdown(
    '<div class="section-heading">📞 Customer Follow-Up List</div>',
    unsafe_allow_html=True
)

follow_up = customer_data[
    customer_data["Activity Status"].isin(
        ["At Risk", "Inactive"]
    )
].copy()

follow_up = follow_up.sort_values(
    "Days Since Last Purchase",
    ascending=False
)

if not follow_up.empty:

    follow_up_display = follow_up[
        [
            "Customer",
            "Total_Orders",
            "Total_Spending",
            "Last_Purchase",
            "Days Since Last Purchase",
            "Activity Status"
        ]
    ].copy()

    follow_up_display.columns = [
        "Customer Name",
        "Total Orders",
        "Total Spending (₹)",
        "Last Purchase",
        "Days Since Last Purchase",
        "Activity Status"
    ]

    follow_up_display["Last Purchase"] = (
        follow_up_display["Last Purchase"].dt.strftime("%d %b %Y")
    )

    st.dataframe(
        follow_up_display,
        use_container_width=True,
        hide_index=True
    )

else:

    st.success(
        "No at-risk or inactive customers found in the selected data."
    )


st.divider()


# =====================================
# COMPLETE CUSTOMER RETENTION TABLE
# =====================================

st.markdown(
    '<div class="section-heading">📋 Detailed Customer Retention Report</div>',
    unsafe_allow_html=True
)

display_df = customer_data.sort_values(
    "Days Since Last Purchase",
    ascending=False
).copy()

display_df = display_df[
    [
        "Customer",
        "Customer Type",
        "Total_Orders",
        "Total_Spending",
        "First_Purchase",
        "Last_Purchase",
        "Days Since Last Purchase",
        "Activity Status"
    ]
]

display_df.columns = [
    "Customer Name",
    "Customer Type",
    "Total Orders",
    "Total Spending (₹)",
    "First Purchase",
    "Last Purchase",
    "Days Since Last Purchase",
    "Activity Status"
]

display_df["First Purchase"] = (
    display_df["First Purchase"].dt.strftime("%d %b %Y")
)

display_df["Last Purchase"] = (
    display_df["Last Purchase"].dt.strftime("%d %b %Y")
)

st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True
)


st.divider()


# =====================================
# SMART RETENTION INSIGHTS
# =====================================

st.markdown(
    '<div class="section-heading">💡 Smart Retention Insights</div>',
    unsafe_allow_html=True
)

st.info(
    f"Your business has {total_customers} identifiable customers "
    f"with a repeat customer rate of {retention_rate:.1f}% "
    f"for the selected period."
)

if repeat_customers > one_time_customers:

    st.success(
        "More customers have purchased multiple times "
        "than only once in the selected period."
    )

elif repeat_customers < one_time_customers:

    st.warning(
        "One-time customers outnumber repeat customers. "
        "Consider follow-up messages, loyalty offers or targeted promotions."
    )

else:

    st.info(
        "Repeat and one-time customers are equal in number."
    )


if at_risk_customers > 0:

    st.warning(
        f"{at_risk_customers} customers are at risk. "
        "Consider contacting them with relevant offers."
    )

if inactive_customers > 0:

    st.warning(
        f"{inactive_customers} customers are inactive based on "
        "your selected activity thresholds."
    )

st.caption(
    "Important: The repeat customer rate measures the share of identifiable "
    "customers with more than one order in the selected date range. "
    "It is not a cohort-based retention rate. Activity status uses today's "
    "date and the latest purchase recorded within the selected date range. "
    "Walk-in customers are excluded."
)
