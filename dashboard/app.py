
from pathlib import Path
import streamlit as st
import pandas as pd
import os
import sys

# Dashboard folder path
DASHBOARD_DIR = Path(__file__).parent

# Load CSS
def load_css():
    css_file = DASHBOARD_DIR / "style.css"
    with open(css_file, encoding="utf-8") as file:
        st.markdown(
            f"<style>{file.read()}</style>",
            unsafe_allow_html=True
        )

# Load HTML header
def load_header():
    html_file = DASHBOARD_DIR / "header.html"

    with open(html_file, "r", encoding="utf-8") as file:
        header_html = file.read()

    st.html(header_html)



# Add project root to Python path
PROJECT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)
sys.path.append(PROJECT_ROOT)
from src.spoilage_risk import calculate_spoilage_risk
from src.snowflake_connection import create_snowflake_connection
from src.arbitrage_calculator import calculate_arbitrage
from src.net_profit_calculator import calculate_net_profit


@st.cache_data(ttl=300)
def calculate_risk_data(sensor_data):

    risk_results = sensor_data.apply(
        lambda row: calculate_spoilage_risk(
            temperature=float(row["TEMPERATURE_C"]),
            humidity=float(row["HUMIDITY_PCT"]),
            vibration=float(row["VIBRATION"])
        ),
        axis=1
    )

    result = sensor_data.copy()

    result["RISK_SCORE"] = risk_results.apply(
        lambda item: item["risk_score"]
    )

    result["RISK_LEVEL"] = risk_results.apply(
        lambda item: item["risk_level"]
    )

    result["RISK_FACTORS"] = risk_results.apply(
        lambda item: ", ".join(item["risk_factors"])
        if item["risk_factors"] else "No elevated risk factors"
    )

    return result

# Page configuration
st.set_page_config(
    page_title="AtmoSync Dashboard",
    page_icon="\U0001F327",
    layout="wide"
)

st.title("\U0001F327 AtmoSync - Micro-Climate Arbitrage Analytics")

st.markdown(
    "### \U0001F4E1 Real-Time IoT Sensor Monitoring & Commodity Analytics"
)

st.caption(
    "Monitor container conditions, spoilage risks "
    "and commodity market opportunities."
)
st.divider()

# Sidebar Navigation
st.sidebar.title("\U0001F4CA AtmoSync Navigation")

selected_page = st.sidebar.radio(
    "Navigate",
    [
        "Dashboard Overview",
        "Sensor Monitoring",
        "Commodity Analytics"
    ]
)
load_css()
load_header()
# Load sensor data from Snowflake
@st.cache_data(ttl=300)
def load_sensor_data():
    connection = create_snowflake_connection()
    cursor = connection.cursor()

    try:
        query = """
            SELECT
                CONTAINER_ID,
                COMMODITY,
                TEMPERATURE_C,
                HUMIDITY_PCT,
                VIBRATION,
                TIMESTAMP AS SENSOR_TIMESTAMP
            FROM ATMOSYNC_DB.DBT_TRANSFORMED.STG_SENSOR_DATA
            ORDER BY TIMESTAMP DESC
        """

        cursor.execute(query)
        rows = cursor.fetchall()

        columns = [column[0] for column in cursor.description]

        return pd.DataFrame(rows, columns=columns)

    finally:
        cursor.close()
        connection.close()

@st.cache_data(ttl=300)
def load_commodity_data():
    connection = create_snowflake_connection()
    cursor = connection.cursor()

    try:
        query = """
            SELECT
                COMMODITY,
                MARKET,
                PRICE_PER_KG,
                CURRENCY,
                UNIT,
                PRICE_DATE,
                DATA_SOURCE
            FROM ATMOSYNC_DB.DBT_TRANSFORMED.STG_COMMODITY_PRICES
            ORDER BY MARKET, COMMODITY
        """

        cursor.execute(query)
        rows = cursor.fetchall()

        columns = [column[0] for column in cursor.description]

        return pd.DataFrame(rows, columns=columns)

    finally:
        cursor.close()
        connection.close()


# Display dashboard
try:
    sensor_data = load_sensor_data()

    if sensor_data.empty:
        st.warning("No sensor records found in Snowflake.")
        st.stop()

    
    if selected_page == "Dashboard Overview":
        st.header("\U0001F4CA Supply Chain Performance Overview")
        st.caption(
            "A summary of storage conditions, sensor readings "
            "and potential spoilage risks."
        )

        # Calculate sensor risk information
        overview_data = calculate_risk_data(sensor_data)

        risk_counts = (
            overview_data["RISK_LEVEL"]
            .value_counts()
            .reindex(["LOW", "MEDIUM", "HIGH"], fill_value=0)
        )

        # Main KPI cards
        st.subheader("\U0001F3AF Key Performance Indicators")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "\U0001F4E6 Total Sensor Records",
            len(sensor_data)
        )

        col2.metric(
            "\U0001F321 Average Temperature",
            f"{sensor_data['TEMPERATURE_C'].mean():.2f} \u00B0C"
        )

        col3.metric(
            "\U0001F4A7 Average Humidity",
            f"{sensor_data['HUMIDITY_PCT'].mean():.2f} %"
        )

        col4.metric(
            "\U000026A0 High Risk Records",
            int(risk_counts["HIGH"])
        )

        st.divider()

        # Spoilage risk summary
        st.subheader("\U0001F6E1 Storage Risk Summary")

        risk_col1, risk_col2, risk_col3 = st.columns(3)

        risk_col1.metric(
            "\U0001F7E2 Low Risk",
            int(risk_counts["LOW"])
        )

        risk_col2.metric(
            "\U0001F7E1 Medium Risk",
            int(risk_counts["MEDIUM"])
        )

        risk_col3.metric(
            "\U0001F534 High Risk",
            int(risk_counts["HIGH"])
        )

        st.bar_chart(risk_counts)

        st.divider()

        # Container-wise sensor overview
        st.subheader("\U0001F4E6 Container-wise Sensor Overview")

        container_summary = (
            sensor_data.groupby("CONTAINER_ID")
            .agg({
                "TEMPERATURE_C": "mean",
                "HUMIDITY_PCT": "mean",
                "VIBRATION": "mean"
            })
            .round(2)
        )

        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.write("**Average Temperature (\u00B0C)**")
            st.bar_chart(container_summary["TEMPERATURE_C"])

        with chart_col2:
            st.write("**Average Humidity (%)**")
            st.bar_chart(container_summary["HUMIDITY_PCT"])

        st.subheader("\U0001F4CB Sensor Data Preview")

        preview_data = sensor_data[
            [
                "CONTAINER_ID",
                "COMMODITY",
                "TEMPERATURE_C",
                "HUMIDITY_PCT",
                "VIBRATION"
            ]
        ].copy()

        preview_data = preview_data.round(2).reset_index(drop=True)

        st.dataframe(
            preview_data,
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "Note: Spoilage risk levels are based on prototype "
            "thresholds and are not scientifically validated predictions."
        )

        st.divider()

    elif selected_page == "Sensor Monitoring":
    # Spoilage Risk Monitoring
        st.divider()
        st.header("\U0001F6E1 Spoilage Risk Monitoring")

        sensor_data = calculate_risk_data(sensor_data)

        # Risk summary
        risk_counts = (
            sensor_data["RISK_LEVEL"]
            .value_counts()
            .reindex(["LOW", "MEDIUM", "HIGH"], fill_value=0)
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Low Risk Records", int(risk_counts["LOW"]))
        col2.metric("Medium Risk Records", int(risk_counts["MEDIUM"]))
        col3.metric("\U000026A0 High Risk Records", int(risk_counts["HIGH"]))

        st.subheader("\U0001F4E6 Container-wise Spoilage Risk")
        st.bar_chart(
            sensor_data.groupby("CONTAINER_ID")["RISK_SCORE"].mean()
        )

        st.subheader("\U0001F50D Sensor Spoilage Risk Details")

        st.dataframe(
            sensor_data[
                [
                    "CONTAINER_ID",
                    "COMMODITY",
                    "TEMPERATURE_C",
                    "HUMIDITY_PCT",
                    "VIBRATION",
                    "RISK_SCORE",
                    "RISK_LEVEL",
                    "RISK_FACTORS"
                ]
            ],
            use_container_width=True
        )

        st.caption(
            "Note: Risk scores use prototype thresholds "
            "and are not scientifically validated predictions."
        )

    
        # Container-wise sensor analytics
        container_data = sensor_data.groupby("CONTAINER_ID").agg({
            "TEMPERATURE_C": "mean",
            "HUMIDITY_PCT": "mean",
            "VIBRATION": "mean"
        }).round(2)

        # Temperature chart
        st.subheader("\U0001F321 Temperature Monitoring")
        st.bar_chart(container_data["TEMPERATURE_C"])

        # Humidity chart
        st.subheader("\U0001F4A7 Humidity Monitoring")
        st.bar_chart(container_data["HUMIDITY_PCT"])

        # Vibration chart
        st.subheader("\U0001F4F3 Vibration Monitoring")
        st.bar_chart(container_data["VIBRATION"])

            # Container details
        st.subheader("\U0001F4E6 Container Sensor Details")

        display_data = sensor_data.rename(columns={
            "CONTAINER_ID": "Container",
            "COMMODITY": "Commodity",
            "TEMPERATURE_C": "Temperature (\u00B0C)",
            "HUMIDITY_PCT": "Humidity (%)",
            "VIBRATION": "Vibration",
            "SENSOR_TIMESTAMP": "Timestamp"
        })

        st.dataframe(display_data, use_container_width=True)
    elif selected_page == "Commodity Analytics":
        # Commodity Price Analytics
        st.divider()
        st.header("\U0001F4B9 Commodity Price Analytics")

        commodity_data = load_commodity_data()

        if not commodity_data.empty:

            # Highest and lowest price
            highest_price = commodity_data.loc[
                commodity_data["PRICE_PER_KG"].idxmax()
            ]

            lowest_price = commodity_data.loc[
                commodity_data["PRICE_PER_KG"].idxmin()
            ]

            col1, col2 = st.columns(2)

            col1.metric(
                "Highest Commodity Price",
                f"\u20B9{highest_price['PRICE_PER_KG']:.2f}/kg",
                f"{highest_price['COMMODITY']} - {highest_price['MARKET']}"
            )

            col2.metric(
                "Lowest Commodity Price",
                f"\u20B9{lowest_price['PRICE_PER_KG']:.2f}/kg",
                f"{lowest_price['COMMODITY']} - {lowest_price['MARKET']}"
            )

            # Market-wise price comparison
            st.subheader("\U0001F4B1 Market-wise Commodity Price Comparison")

            price_comparison = commodity_data.pivot_table(
        index="COMMODITY",
        columns="MARKET",
        values="PRICE_PER_KG",
        aggfunc="mean"
    )

            st.bar_chart(price_comparison)

        
            # Arbitrage Opportunity Analysis
            st.subheader("\U0001F50E Arbitrage Opportunity Detection")

            arbitrage_data = commodity_data.pivot_table(
                index="COMMODITY",
                columns="MARKET",
                values="PRICE_PER_KG",
                aggfunc="mean"
            )

            # Identify available market prices
            market_columns = list(arbitrage_data.columns)

            if len(market_columns) >= 2:

                arbitrage_data["Lowest Market"] = (
                    arbitrage_data[market_columns].idxmin(axis=1)
                )

                arbitrage_data["Highest Market"] = (
                    arbitrage_data[market_columns].idxmax(axis=1)
                )

                arbitrage_data["Price Difference"] = (
                    arbitrage_data[market_columns].max(axis=1)
                    - arbitrage_data[market_columns].min(axis=1)
                ).round(2)

                arbitrage_data["Price Difference (%)"] = (
                    arbitrage_data["Price Difference"]
                    / arbitrage_data[market_columns].min(axis=1)
                    * 100
                ).round(2)

                st.dataframe(
                    arbitrage_data,
                    use_container_width=True
                )

                st.bar_chart(
                    arbitrage_data["Price Difference"]
                )

            else:
                st.warning("At least two markets are required.")
        
        # Net Profit Analysis
        st.divider()
        st.header("\U0001F4B0 Net Profit & Rerouting Analysis")

        profit_opportunities = calculate_arbitrage(commodity_data)

        if not profit_opportunities.empty:
            st.subheader("\U0001F33E Select Commodity")

            selected_commodity = st.selectbox(
                "Choose commodity",
                profit_opportunities["COMMODITY"].tolist()
            )

            selected_row = profit_opportunities[
                profit_opportunities["COMMODITY"] == selected_commodity
            ].iloc[0]

            st.write(
                f"Buy from: **{selected_row['BUY_MARKET']}** "
                f"at \u20B9{selected_row['BUY_PRICE']:.2f}/kg"
            )

            st.write(
                f"Sell at: **{selected_row['SELL_MARKET']}** "
                f"at \u20B9{selected_row['SELL_PRICE']:.2f}/kg"
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                transport_cost = st.number_input(
                    "Transport cost (\u20B9/kg)",
                    min_value=0.0,
                    value=0.40,
                    step=0.10
                )

            with col2:
                storage_cost = st.number_input(
                    "Storage cost (\u20B9/kg)",
                    min_value=0.0,
                    value=0.20,
                    step=0.10
                )

            with col3:
                spoilage_percentage = st.number_input(
                    "Estimated spoilage (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=1.0,
                    step=0.5
                )

            result = calculate_net_profit(
                buy_price=float(selected_row["BUY_PRICE"]),
                sell_price=float(selected_row["SELL_PRICE"]),
                transport_cost=transport_cost,
                storage_cost=storage_cost,
                spoilage_percentage=spoilage_percentage
            )

            st.metric(
                "Net Profit per KG",
                f"\u20B9{result['net_profit_per_kg']:.2f}"
            )

            if result["recommendation"] == "PROFITABLE":
                st.success("Potentially Profitable Opportunity")
            else:
                st.warning("Not Profitable with Current Cost Assumptions")

        else:
            st.warning("No arbitrage opportunities available.")


    st.caption("AtmoSync | Snowflake Connected Dashboard")

except Exception as error:
    st.error("Unable to load sensor data from Snowflake.")
    st.code(str(error))
    st.info(
    "Please verify Snowflake connectivity and "
    "the required dbt models."
)




