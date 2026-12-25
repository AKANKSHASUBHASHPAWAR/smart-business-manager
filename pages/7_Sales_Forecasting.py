
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

from database import get_all_sales


# =====================================
# PAGE CONFIGURATION
# =====================================

st.set_page_config(
    page_title="Sales Forecasting",
    page_icon="📈",
    layout="wide"
)


# =====================================
# PROFESSIONAL DASHBOARD STYLING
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
    margin-bottom: 4px;
}

.subtitle {
    color: #94a3b8;
    font-size: 15px;
    margin-bottom: 20px;
}

.kpi-card {
    background: linear-gradient(135deg, #172554, #111827);
    padding: 22px;
    border-radius: 15px;
    border: 1px solid #263b63;
    min-height: 145px;
    box-shadow: 0 5px 18px rgba(0,0,0,0.22);
}

.kpi-icon {
    font-size: 25px;
    margin-bottom: 10px;
}

.kpi-label {
    color: #a5b4cc;
    font-size: 13px;
    font-weight: 600;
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

div[data-testid="stMetric"] {
    background: #172033;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #293750;
}

</style>
""", unsafe_allow_html=True)


# =====================================
# CHART STYLE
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
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        xaxis=dict(
            showgrid=False,
            zeroline=False
        ),
        yaxis=dict(
            gridcolor="#273449",
            zeroline=False,
            tickprefix="₹"
        ),
        hoverlabel=dict(
            bgcolor="#172033",
            font_size=13,
            font_color="white"
        )
    )

    return fig


# =====================================
# KPI CARD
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
# PAGE HEADER
# =====================================

st.markdown(
    '<div class="main-title">📈 Sales Forecasting</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Analyze historical revenue, identify trends and estimate future business performance.</div>',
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


sales_df = pd.DataFrame(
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
# DATA PREPARATION
# =====================================

sales_df["Sale Date"] = pd.to_datetime(
    sales_df["Sale Date"],
    errors="coerce"
)

sales_df["Total"] = pd.to_numeric(
    sales_df["Total"],
    errors="coerce"
)

sales_df = sales_df.dropna(
    subset=["Sale Date", "Total"]
)

if sales_df.empty:
    st.warning("No valid sales records found.")
    st.stop()


daily_sales = (
    sales_df.groupby("Sale Date")["Total"]
    .sum()
    .reset_index()
    .rename(columns={"Total": "Revenue"})
)

daily_sales = daily_sales.sort_values("Sale Date")

daily_sales = (
    daily_sales.set_index("Sale Date")
    .asfreq("D", fill_value=0)
    .reset_index()
)

daily_sales["Day Number"] = range(len(daily_sales))


# =====================================
# FORECAST SETTINGS
# =====================================

st.markdown(
    '<div class="section-heading">⚙️ Forecast Settings</div>',
    unsafe_allow_html=True
)

forecast_days = st.slider(
    "Select forecast period",
    min_value=7,
    max_value=30,
    value=7,
    step=1
)


# =====================================
# CHECK HISTORICAL DATA
# =====================================

historical_days = len(daily_sales)

if historical_days < 2:
    st.warning(
        "At least 2 calendar days of sales history are required "
        "to calculate a revenue trend."
    )
    st.stop()

elif historical_days < 7:
    st.warning(
        f"You currently have {historical_days} calendar days of data. "
        "Forecasts are available, but reliability may be limited."
    )

elif historical_days < 30:
    st.info(
        "Basic trend forecasting is available. More historical data "
        "may improve reliability."
    )

else:
    st.success(
        "You have 30 or more calendar days of historical data."
    )


# =====================================
# LINEAR REGRESSION
# =====================================

x = daily_sales["Day Number"].to_numpy(dtype=float)
y = daily_sales["Revenue"].to_numpy(dtype=float)

slope, intercept = np.polyfit(x, y, 1)

future_days = np.arange(
    len(daily_sales),
    len(daily_sales) + forecast_days
)

predicted_revenue = np.maximum(
    slope * future_days + intercept,
    0
)


# =====================================
# FORECAST DATAFRAME
# =====================================

last_date = daily_sales["Sale Date"].max()

future_dates = pd.date_range(
    start=last_date + pd.Timedelta(days=1),
    periods=forecast_days,
    freq="D"
)

forecast_df = pd.DataFrame({
    "Sale Date": future_dates,
    "Predicted Revenue": predicted_revenue
})


# =====================================
# KPI CALCULATIONS
# =====================================

total_historical_revenue = daily_sales["Revenue"].sum()

average_daily_revenue = daily_sales["Revenue"].mean()

expected_revenue = forecast_df["Predicted Revenue"].sum()

average_forecast_revenue = forecast_df["Predicted Revenue"].mean()


# =====================================
# KPI DASHBOARD
# =====================================

st.markdown(
    '<div class="section-heading">📊 Forecast Overview</div>',
    unsafe_allow_html=True
)

col1, col2, col3, col4 = st.columns(4)

with col1:
    display_kpi(
        "💰",
        "Historical Revenue",
        f"₹{total_historical_revenue:,.0f}"
    )

with col2:
    display_kpi(
        "📅",
        "Average Daily Revenue",
        f"₹{average_daily_revenue:,.0f}"
    )

with col3:
    display_kpi(
        "🔮",
        f"Expected Revenue ({forecast_days} Days)",
        f"₹{expected_revenue:,.0f}"
    )

with col4:
    display_kpi(
        "📈",
        "Average Forecast / Day",
        f"₹{average_forecast_revenue:,.0f}"
    )


st.divider()


# =====================================
# HISTORICAL REVENUE CHART
# =====================================

st.markdown(
    '<div class="section-heading">📈 Historical Revenue Analysis</div>',
    unsafe_allow_html=True
)

historical_chart = go.Figure()

historical_chart.add_trace(
    go.Scatter(
        x=daily_sales["Sale Date"],
        y=daily_sales["Revenue"],
        mode="lines+markers",
        name="Daily Revenue",
        line=dict(width=3),
        marker=dict(size=8),
        fill="tozeroy",
        hovertemplate="Date: %{x|%d %b %Y}<br>Revenue: ₹%{y:,.2f}<extra></extra>"
    )
)

historical_chart.update_layout(
    title="Daily Revenue Performance",
    yaxis_title="Revenue (₹)",
    xaxis_title="Date"
)

st.plotly_chart(
    style_chart(historical_chart),
    use_container_width=True
)


# =====================================
# FUTURE FORECAST CHART
# =====================================

st.markdown(
    '<div class="section-heading">🔮 Future Revenue Forecast</div>',
    unsafe_allow_html=True
)

forecast_chart = go.Figure()

forecast_chart.add_trace(
    go.Scatter(
        x=forecast_df["Sale Date"],
        y=forecast_df["Predicted Revenue"],
        mode="lines+markers",
        name="Predicted Revenue",
        line=dict(width=3, dash="dash"),
        marker=dict(size=9),
        fill="tozeroy",
        hovertemplate="Date: %{x|%d %b %Y}<br>Forecast: ₹%{y:,.2f}<extra></extra>"
    )
)

forecast_chart.update_layout(
    title=f"Revenue Forecast - Next {forecast_days} Days",
    yaxis_title="Predicted Revenue (₹)",
    xaxis_title="Future Date"
)

st.plotly_chart(
    style_chart(forecast_chart),
    use_container_width=True
)


# =====================================
# ACTUAL VS PREDICTED CHART
# =====================================

st.markdown(
    '<div class="section-heading">📉 Actual vs Predicted Revenue</div>',
    unsafe_allow_html=True
)

combined_chart = go.Figure()

combined_chart.add_trace(
    go.Scatter(
        x=daily_sales["Sale Date"],
        y=daily_sales["Revenue"],
        mode="lines+markers",
        name="Actual Revenue",
        line=dict(width=3),
        marker=dict(size=7),
        hovertemplate="Date: %{x|%d %b %Y}<br>Actual: ₹%{y:,.2f}<extra></extra>"
    )
)

combined_chart.add_trace(
    go.Scatter(
        x=forecast_df["Sale Date"],
        y=forecast_df["Predicted Revenue"],
        mode="lines+markers",
        name="Predicted Revenue",
        line=dict(width=3, dash="dash"),
        marker=dict(size=8),
        hovertemplate="Date: %{x|%d %b %Y}<br>Predicted: ₹%{y:,.2f}<extra></extra>"
    )
)

combined_chart.update_layout(
    title="Historical and Forecast Revenue",
    xaxis_title="Date",
    yaxis_title="Revenue (₹)"
)

st.plotly_chart(
    style_chart(combined_chart, height=450),
    use_container_width=True
)


# =====================================
# FORECAST TABLE
# =====================================

st.markdown(
    '<div class="section-heading">📋 Forecast Details</div>',
    unsafe_allow_html=True
)

display_forecast = forecast_df.copy()

display_forecast["Sale Date"] = (
    display_forecast["Sale Date"].dt.strftime("%d %b %Y")
)

display_forecast["Predicted Revenue"] = (
    display_forecast["Predicted Revenue"].map(
        lambda value: f"₹{value:,.2f}"
    )
)

st.dataframe(
    display_forecast,
    use_container_width=True,
    hide_index=True
)


# =====================================
# BUSINESS INSIGHTS
# =====================================

st.markdown(
    '<div class="section-heading">💡 Business Insights</div>',
    unsafe_allow_html=True
)

if slope > 0:
    st.success(
        "Historical revenue shows an increasing trend."
    )

elif slope < 0:
    st.warning(
        "Historical revenue shows a decreasing trend. "
        "Review sales performance and customer demand."
    )

else:
    st.info(
        "Historical revenue is approximately stable."
    )


st.info(
    "Forecasting method: Linear Regression using NumPy. "
    "These are trend-based estimates, not guaranteed future revenue."
)
