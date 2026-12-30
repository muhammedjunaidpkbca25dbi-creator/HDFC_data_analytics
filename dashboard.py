import os
import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="HDFC Bank Analytics",
    layout="wide",
)

CSS = (
    "<style>"
    "[data-testid=\"stMainBlockContainer\"]"
    "{padding-top: 2.5rem; padding-bottom: 0rem}"
    "[data-testid=\"stHeader\"] {height: 0rem}"
    "</style>"
)
st.markdown(CSS, unsafe_allow_html=True)

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "..", "data", "proccesed", "hdfc_clean.db")


@st.cache_data
def q(sql, params=()):
    con = sqlite3.connect(DB)
    try:
        return pd.read_sql_query(sql, con, params=params)
    finally:
        con.close()


def filter_params(segment, channel):
    return (segment, segment, channel, channel)


def format_inr(value):
    """Format large Indian rupee amounts in crore notation."""
    value = float(value)
    if abs(value) >= 10_000_000:
        return f"INR {value / 10_000_000:,.2f} Cr"
    return f"INR {value:,.0f}"


st.title("HDFC Bank Analytics")
st.subheader("Domain D: Channels and Spend")
st.write(
    "For the Head of Digital Channels: use this dashboard to decide where channel effort should go."
)

with st.sidebar:
    st.header("Filters")

    segments = q("SELECT DISTINCT segment FROM v_customers ORDER BY segment")
    channels = q("SELECT DISTINCT channel FROM v_transactions ORDER BY channel")

    segment = st.selectbox(
        "Customer segment",
        ["All"] + segments["segment"].dropna().tolist(),
    )
    channel = st.selectbox(
        "Transaction channel",
        ["All"] + channels["channel"].dropna().tolist(),
    )

params = filter_params(segment, channel)

base_filter = """
FROM v_transactions t
JOIN v_customers c ON c.customer_id = t.customer_id
WHERE (? = 'All' OR c.segment = ?)
  AND (? = 'All' OR t.channel = ?)
"""

total_transactions = q(
    "SELECT COUNT(*) AS value " + base_filter,
    params,
).iloc[0]["value"]

debit_spend = q(
    "SELECT COALESCE(SUM(t.amount_inr), 0) AS value "
    + base_filter
    + " AND t.direction = 'Debit'",
    params,
).iloc[0]["value"]

average_debit = q(
    "SELECT COALESCE(AVG(t.amount_inr), 0) AS value "
    + base_filter
    + " AND t.direction = 'Debit'",
    params,
).iloc[0]["value"]

unique_customers = q(
    "SELECT COUNT(DISTINCT t.customer_id) AS value " + base_filter,
    params,
).iloc[0]["value"]

channel_share = q(
    """
    SELECT t.channel, COUNT(*) AS transactions
    """
    + base_filter
    + " GROUP BY t.channel ORDER BY transactions DESC",
    params,
)
if not channel_share.empty:
    channel_share["share_pct"] = (
        channel_share["transactions"] / channel_share["transactions"].sum() * 100
    ).round(2)

channel_summary = q(
    """
    SELECT t.channel,
           COUNT(*) AS transactions,
           COALESCE(SUM(CASE WHEN t.direction = 'Debit' THEN t.amount_inr ELSE 0 END), 0)
               AS debit_spend_inr,
           COALESCE(AVG(CASE WHEN t.direction = 'Debit' THEN t.amount_inr END), 0)
               AS avg_debit_inr
    """
    + base_filter
    + " GROUP BY t.channel ORDER BY transactions DESC",
    params,
)
if not channel_summary.empty:
    channel_summary["share_pct"] = (
        channel_summary["transactions"] / channel_summary["transactions"].sum() * 100
    ).round(2)

monthly_transactions = q(
    """
    SELECT SUBSTR(t.txn_date, 1, 7) AS txn_month, COUNT(*) AS transactions
    """
    + base_filter
    + " GROUP BY txn_month ORDER BY txn_month",
    params,
)

segment_debit = q(
    """
    SELECT c.segment, COUNT(*) AS debit_transactions,
           ROUND(AVG(t.amount_inr), 2) AS avg_debit_inr
    """
    + base_filter
    + " AND t.direction = 'Debit' GROUP BY c.segment ORDER BY avg_debit_inr DESC",
    params,
)

segment_summary = q(
    """
    SELECT c.segment,
           COUNT(DISTINCT c.customer_id) AS customers,
           COUNT(CASE WHEN t.direction = 'Debit' THEN 1 END) AS debit_transactions,
           COALESCE(SUM(CASE WHEN t.direction = 'Debit' THEN t.amount_inr ELSE 0 END), 0)
               AS debit_spend_inr,
           COALESCE(AVG(CASE WHEN t.direction = 'Debit' THEN t.amount_inr END), 0)
               AS avg_debit_inr
    """
    + base_filter
    + " GROUP BY c.segment ORDER BY debit_spend_inr DESC",
    params,
)

top_categories = q(
    """
    SELECT t.merchant_category, SUM(t.amount_inr) AS debit_spend_inr
    """
    + base_filter
    + " AND t.direction = 'Debit' GROUP BY t.merchant_category "
    + "ORDER BY debit_spend_inr DESC LIMIT 5",
    params,
)

top_channel = "the selected channel"
if not channel_share.empty:
    top_channel = channel_share.iloc[0]["channel"]

overview_tab, detail_tab = st.tabs(["Overview", "Channel detail"])

overview_tab.info(
    f"Decision: {top_channel} currently carries the most filtered transaction activity. "
    "Use the monthly trend and debit spending charts before moving channel effort."
)

card1, card2, card3, card4 = overview_tab.columns(4)
card1.metric("Transactions", f"{int(total_transactions):,}")
card2.metric("Debit spending", format_inr(debit_spend))
card3.metric("Average debit", f"INR {average_debit:,.0f}")
card4.metric("Customers using channels", f"{int(unique_customers):,}")

overview_tab.header("Overview")

left, right = overview_tab.columns(2)

with left:
    st.subheader("Channel share of transactions")
    if channel_share.empty:
        st.info("No transactions match the selected filters.")
    else:
        fig = px.bar(
            channel_share,
            x="channel",
            y="share_pct",
            title="Channel share is concentrated in the leading channel",
            labels={"channel": "Channel", "share_pct": "Share of transactions (%)"},
        )
        fig.add_hline(
            y=100 / len(channel_share),
            line_dash="dash",
            annotation_text="Equal-share reference",
        )
        fig.update_traces(text=channel_share["transactions"], texttemplate="%{text:,}", textposition="outside")
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Transaction share by banking channel")

with right:
    st.subheader("Transactions by month")
    if monthly_transactions.empty:
        st.info("No monthly transactions match the selected filters.")
    else:
        fig = px.line(
            monthly_transactions,
            x="txn_month",
            y="transactions",
            markers=True,
            title="Transaction activity changes across the observed months",
            labels={"txn_month": "Month", "transactions": "Transactions"},
        )
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Monthly transaction activity")
        st.caption(
            "The chart shows the observed monthly pattern; this dashboard does not infer the reason for any fall."
        )

with left:
    st.subheader("Average debit by customer segment")
    if segment_debit.empty:
        st.info("No debit transactions match the selected filters.")
    else:
        fig = px.bar(
            segment_debit,
            x="segment",
            y="avg_debit_inr",
            title="Debit size is different across customer segments",
            labels={
                "segment": "Customer segment",
                "avg_debit_inr": "Average debit (INR)",
            },
        )
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Average debit amount by customer segment")

with right:
    st.subheader("Top debit spending categories")
    if top_categories.empty:
        st.info("No debit categories match the selected filters.")
    else:
        fig = px.bar(
            top_categories.sort_values("debit_spend_inr"),
            x="debit_spend_inr",
            y="merchant_category",
            orientation="h",
            title="A few categories account for most debit spending",
            labels={
                "merchant_category": "Merchant category",
                "debit_spend_inr": "Debit spending (INR)",
            },
        )
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Top categories by debit spending")

overview_table_left, overview_table_right = overview_tab.columns(2)

with overview_table_left:
    st.subheader("Top 5 channels by activity")
    if channel_summary.empty:
        st.info("No channel data matches the selected filters.")
    else:
        channel_table = channel_summary.rename(
            columns={
                "channel": "Channel",
                "transactions": "Transactions",
                "share_pct": "Share (%)",
                "debit_spend_inr": "Debit spending",
                "avg_debit_inr": "Average debit",
            }
        ).copy().head(5)
        channel_table["Debit spending"] = channel_table["Debit spending"].map(format_inr)
        channel_table["Average debit"] = channel_table["Average debit"].map(format_inr)
        channel_table["Share (%)"] = channel_table["Share (%)"].map(lambda value: f"{value:.2f}%")
        st.dataframe(
            channel_table,
            hide_index=True,
            width="stretch",
            height=280,
            alt="Channel performance summary table",
        )

with overview_table_right:
    st.subheader("Top 5 segments by debit spending")
    if segment_summary.empty:
        st.info("No segment data matches the selected filters.")
    else:
        segment_table = segment_summary.rename(
            columns={
                "segment": "Customer segment",
                "customers": "Customers",
                "debit_transactions": "Debit transactions",
                "debit_spend_inr": "Debit spending",
                "avg_debit_inr": "Average debit",
            }
        ).copy().head(5)
        segment_table["Debit spending"] = segment_table["Debit spending"].map(format_inr)
        segment_table["Average debit"] = segment_table["Average debit"].map(format_inr)
        st.dataframe(
            segment_table,
            hide_index=True,
            width="stretch",
            height=280,
            alt="Customer segment performance summary table",
        )

detail_tab.header("Channel detail")
detail_tab.write("The detail view shows the selected channel by month and customer segment.")

detail_month = q(
    """
    SELECT SUBSTR(t.txn_date, 1, 7) AS txn_month, COUNT(*) AS transactions
    """
    + base_filter
    + " GROUP BY txn_month ORDER BY txn_month",
    params,
)

detail_segment = q(
    """
    SELECT c.segment, COUNT(*) AS transactions
    """
    + base_filter
    + " GROUP BY c.segment ORDER BY transactions DESC",
    params,
)

detail_debit_spend_month = q(
    """
    SELECT SUBSTR(t.txn_date, 1, 7) AS txn_month,
           COALESCE(SUM(t.amount_inr), 0) AS debit_spend_inr
    """
    + base_filter
    + " AND t.direction = 'Debit' GROUP BY txn_month ORDER BY txn_month",
    params,
)

detail_segment_debit = q(
    """
    SELECT c.segment,
           COUNT(*) AS debit_transactions,
           ROUND(AVG(t.amount_inr), 2) AS avg_debit_inr
    """
    + base_filter
    + " AND t.direction = 'Debit' GROUP BY c.segment ORDER BY avg_debit_inr DESC",
    params,
)

detail_left, detail_right = detail_tab.columns(2)

with detail_left:
    if detail_month.empty:
        st.info("No monthly transactions match the selected filters.")
    else:
        fig = px.line(
            detail_month,
            x="txn_month",
            y="transactions",
            markers=True,
            title=f"{channel} transactions by month",
            labels={"txn_month": "Month", "transactions": "Transactions"},
        )
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Selected channel transactions by month")

with detail_right:
    if detail_segment.empty:
        st.info("No segment transactions match the selected filters.")
    else:
        fig = px.bar(
            detail_segment,
            x="segment",
            y="transactions",
            title=f"{channel} transactions by segment",
            labels={"segment": "Customer segment", "transactions": "Transactions"},
        )
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Selected channel transactions by customer segment")

detail_bottom_left, detail_bottom_right = detail_tab.columns(2)

with detail_bottom_left:
    if detail_debit_spend_month.empty:
        st.info("No debit spending matches the selected filters.")
    else:
        fig = px.area(
            detail_debit_spend_month,
            x="txn_month",
            y="debit_spend_inr",
            markers=True,
            title=f"{channel} debit spending by month",
            labels={
                "txn_month": "Month",
                "debit_spend_inr": "Debit spending (INR)",
            },
        )
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Selected channel monthly debit spending")

with detail_bottom_right:
    if detail_segment_debit.empty:
        st.info("No debit transactions match the selected filters.")
    else:
        fig = px.bar(
            detail_segment_debit,
            x="segment",
            y="avg_debit_inr",
            title=f"{channel} average debit by customer segment",
            labels={
                "segment": "Customer segment",
                "avg_debit_inr": "Average debit (INR)",
            },
        )
        fig.update_layout(height=250, margin=dict(t=55, b=45, l=20, r=20))
        st.plotly_chart(fig, width="stretch", alt="Selected channel average debit by customer segment")

detail_table_left, detail_table_right = detail_tab.columns(2)

with detail_table_left:
    st.subheader("Top 5 months by channel activity")
    if detail_month.empty:
        st.info("No monthly data matches the selected filters.")
    else:
        detail_month_table = detail_month.merge(
            detail_debit_spend_month,
            on="txn_month",
            how="left",
        ).rename(
            columns={
                "txn_month": "Month",
                "transactions": "Transactions",
                "debit_spend_inr": "Debit spending",
            }
        ).sort_values("Transactions", ascending=False).head(5).reset_index(drop=True)
        detail_month_table["Debit spending"] = detail_month_table["Debit spending"].map(format_inr)
        st.dataframe(
            detail_month_table,
            hide_index=True,
            width="stretch",
            height=280,
            alt="Selected channel monthly transaction and spending table",
        )

with detail_table_right:
    st.subheader("Top 5 segments by channel activity")
    if detail_segment.empty:
        st.info("No segment data matches the selected filters.")
    else:
        detail_segment_table = detail_segment.merge(
            detail_segment_debit,
            on="segment",
            how="left",
        ).rename(
            columns={
                "segment": "Customer segment",
                "transactions": "Transactions",
                "debit_transactions": "Debit transactions",
                "avg_debit_inr": "Average debit",
            }
        ).sort_values("Transactions", ascending=False).head(5).reset_index(drop=True)
        detail_segment_table["Average debit"] = detail_segment_table["Average debit"].map(format_inr)
        st.dataframe(
            detail_segment_table,
            hide_index=True,
            width="stretch",
            height=280,
            alt="Selected channel customer segment transaction table",
        )
