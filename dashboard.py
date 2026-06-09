import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import ast

st.set_page_config(
    page_title="Chart Bank Audit",
    layout="wide",
    page_icon="📊"
)

# ── LOAD DATA ──────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("calls_pnl.csv")
    df["call_date"] = pd.to_datetime(df["call_date"])
    df["call_date_str"] = df["call_date"].dt.strftime("%d %b %Y")
    df["year"] = df["call_date"].dt.year
    return df

df = load_data()

# ── SIDEBAR ────────────────────────────────────────────────────────────────
st.sidebar.title("📊 Chart Bank Audit")
st.sidebar.markdown("*Independent audit of 600+ trading calls*")
st.sidebar.markdown("---")
page = st.sidebar.radio("", ["Overview", "All Calls", "Call Deep Dive"])

# ── COLOUR HELPER ──────────────────────────────────────────────────────────
def colour_pnl(val):
    if pd.isna(val):
        return ""
    color = "#1a6b2e" if val > 0 else "#8b1a1a"
    bg    = "#d4edda" if val > 0 else "#f8d7da"
    return f"background-color: {bg}; color: {color}; font-weight: bold"

STATUS_LABELS = {
    "ABOVE_T2"       : "Above T2 🎯",
    "ABOVE_T1"       : "Above T1 ✅",
    "ABOVE_ENTRY"    : "Above Entry 📈",
    "BELOW_ENTRY"    : "Below Entry 📉",
    "AT_OR_BELOW_SL" : "At/Below SL 🔴",
}

# ══════════════════════════════════════════════════════════════════════════
# PAGE 1 — OVERVIEW
# ══════════════════════════════════════════════════════════════════════════
if page == "Overview":
    st.title("Chart Bank - Mv :- Audit Dashboard")
    st.caption("Independent price-verified analysis of 600 NSE equity recommendations (2020–2026)")
    st.markdown("---")

    g = df["gain_loss_pct"].dropna()

    # ── Headline metrics ───────────────────────────────────────────────────
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Calls", f"{len(df)}")
    c2.metric("Win Rate", f"{(g > 0).mean()*100:.1f}%")
    c3.metric("Median Return", f"{g.median():.1f}%")
    c4.metric("Avg Return", f"{g.mean():.1f}%")
    c5.metric("Best Call", f"{g.max():.0f}%")
    c6.metric("Worst Call", f"{g.min():.0f}%")

    st.markdown("---")

    # ── Survivorship bias callout ──────────────────────────────────────────
    st.subheader("⚠️ Survivorship Bias")
    b1, b2, b3 = st.columns(3)
    b1.metric("Channel Reported SL Hits", "26")
    b2.metric("Price-Verified SL Breaches", "72",
              delta="2.8x underreported", delta_color="inverse")
    b3.metric("Claimed Wins Now Below Entry", "75",
              delta="followers still holding at loss", delta_color="inverse")

    st.markdown("---")

    # ── Two charts ────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Price Status Breakdown")
        status_counts = df["price_status"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
        status_counts["Label"] = status_counts["Status"].map(STATUS_LABELS).fillna(status_counts["Status"])
        colors = {
            "Above T2 🎯"      : "#00843D",
            "Above T1 ✅"      : "#5CB85C",
            "Above Entry 📈"   : "#A8D5A2",
            "Below Entry 📉"   : "#F0A500",
            "At/Below SL 🔴"   : "#C0392B",
        }
        fig = px.pie(
            status_counts, values="Count", names="Label",
            color="Label", color_discrete_map=colors, hole=0.45
        )
        fig.update_traces(textposition="inside", textinfo="percent+label")
        fig.update_layout(showlegend=False, margin=dict(t=20, b=20))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Return Distribution")
        fig2 = px.histogram(
            df, x="gain_loss_pct", nbins=40,
            labels={"gain_loss_pct": "Gain / Loss %"},
            color_discrete_sequence=["#4A90D9"]
        )
        fig2.add_vline(x=0, line_dash="dash", line_color="white", opacity=0.7)
        fig2.add_vline(
            x=g.median(), line_dash="dot", line_color="#00C853",
            annotation_text=f"Median {g.median():.1f}%",
            annotation_position="top right"
        )
        fig2.update_layout(margin=dict(t=20, b=20))
        st.plotly_chart(fig2, use_container_width=True)

    # ── Conflict table ─────────────────────────────────────────────────────
    with st.expander("📋 Calls where channel claimed win but stock is now below entry (75 calls)"):
        conflict = df[
            (df["llm_outcome"].isin(["ALL_TARGETS_HIT", "T1_HIT", "T2_HIT"])) &
            (df["price_status"].isin(["BELOW_ENTRY", "AT_OR_BELOW_SL"]))
        ].sort_values("gain_loss_pct")
        st.dataframe(
            conflict[[
                "call_date_str", "stock_name", "entry_used",
                "cmp", "gain_loss_pct", "llm_outcome", "price_status"
            ]].rename(columns={
                "call_date_str": "Date", "stock_name": "Stock",
                "entry_used": "Entry ₹", "cmp": "CMP ₹",
                "gain_loss_pct": "Gain/Loss %",
                "llm_outcome": "Channel Said",
                "price_status": "Price Reality"
            }),
            use_container_width=True,
            height=400
        )

# ══════════════════════════════════════════════════════════════════════════
# PAGE 2 — ALL CALLS
# ══════════════════════════════════════════════════════════════════════════
elif page == "All Calls":
    st.title("All Recommendations")
    st.caption("All 600 NSE equity calls — filter, sort, explore")
    st.markdown("---")

    # ── Filters ────────────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        pnl_filter = st.selectbox(
            "P&L Filter",
            ["All", "Profitable ✅", "Loss ❌", "Forgotten (90d no update)"]
        )
    with col2:
        status_filter = st.multiselect(
            "Price Status",
            options=["Above T2", "Above T1", "Above Entry", "Below Entry", "At/Below SL"],
            default=[]
        )
    with col3:
        year_filter = st.multiselect(
            "Call Year",
            options=sorted(df["year"].unique().tolist()),
            default=[]
        )
    with col4:
        sort_col = st.selectbox(
            "Sort By",
            ["Gain/Loss %", "Date", "Stock", "Days Since Update"],
            index=0
        )

    sort_asc = st.checkbox("Sort Ascending", value=False)

    # ── Apply filters ──────────────────────────────────────────────────────
    filtered = df.copy()

    if pnl_filter == "Profitable ✅":
        filtered = filtered[filtered["gain_loss_pct"] > 0]
    elif pnl_filter == "Loss ❌":
        filtered = filtered[filtered["gain_loss_pct"] < 0]
    elif pnl_filter == "Forgotten (90d no update)":
        filtered = filtered[
            (filtered["update_count"] == 0) &
            (filtered["days_since_update"] >= 90)
        ]

    status_map_reverse = {
        "Above T2"     : "ABOVE_T2",
        "Above T1"     : "ABOVE_T1",
        "Above Entry"  : "ABOVE_ENTRY",
        "Below Entry"  : "BELOW_ENTRY",
        "At/Below SL"  : "AT_OR_BELOW_SL",
    }
    if status_filter:
        raw_statuses = [status_map_reverse[s] for s in status_filter]
        filtered = filtered[filtered["price_status"].isin(raw_statuses)]

    if year_filter:
        filtered = filtered[filtered["year"].isin(year_filter)]

    sort_map = {
        "Gain/Loss %"       : "gain_loss_pct",
        "Date"              : "call_date",
        "Stock"             : "stock_name",
        "Days Since Update" : "days_since_update",
    }
    filtered = filtered.sort_values(sort_map[sort_col], ascending=sort_asc)

    # ── Summary bar ────────────────────────────────────────────────────────
    g_f = filtered["gain_loss_pct"].dropna()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Showing", f"{len(filtered)} calls")
    m2.metric("In Profit", f"{(g_f > 0).sum()} ({(g_f > 0).mean()*100:.0f}%)" if len(g_f) else "—")
    m3.metric("In Loss", f"{(g_f < 0).sum()} ({(g_f < 0).mean()*100:.0f}%)" if len(g_f) else "—")
    m4.metric("Median Return", f"{g_f.median():.1f}%" if len(g_f) else "—")

    st.markdown("---")

    # ── Build display dataframe ────────────────────────────────────────────
    display = filtered[[
        "call_date_str", "stock_name", "nse_ticker",
        "entry_used", "cmp", "gain_loss_pct",
        "sl", "price_status", "llm_outcome",
        "update_count", "days_since_update"
    ]].copy()

    display["price_status"] = display["price_status"].map(STATUS_LABELS).fillna(display["price_status"])
    display["gain_loss_pct"] = display["gain_loss_pct"].round(1)
    display["entry_used"]    = display["entry_used"].round(2)
    display["cmp"]           = display["cmp"].round(2)

    display = display.rename(columns={
        "call_date_str"    : "Date",
        "stock_name"       : "Stock",
        "nse_ticker"       : "Ticker",
        "entry_used"       : "Entry ₹",
        "cmp"              : "CMP ₹",
        "gain_loss_pct"    : "G/L %",
        "sl"               : "SL ₹",
        "price_status"     : "Status",
        "llm_outcome"      : "Channel Outcome",
        "update_count"     : "Updates",
        "days_since_update": "Days Dormant",
    })

    # ── Render with colour coding on G/L % ────────────────────────────────
    st.dataframe(
        display.style.applymap(colour_pnl, subset=["G/L %"]),
        use_container_width=True,
        height=650
    )

# ══════════════════════════════════════════════════════════════════════════
# PAGE 3 — CALL DEEP DIVE
# ══════════════════════════════════════════════════════════════════════════
elif page == "Call Deep Dive":
    st.title("🔍 Call Deep Dive")
    st.caption("Pick any stock to see its full call history and current standing")
    st.markdown("---")

    stock_list = sorted(df["stock_name"].dropna().unique().tolist())
    selected   = st.selectbox("Select a stock", stock_list)

    stock_calls = df[df["stock_name"] == selected].sort_values("call_date")

    for _, row in stock_calls.iterrows():
        gain   = row["gain_loss_pct"]
        icon   = "🟢" if gain and gain > 0 else "🔴"
        status = STATUS_LABELS.get(row["price_status"], row["price_status"])

        st.markdown(f"### {icon} {row['stock_name']} — {row['call_date_str']}")

        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Entry ₹",   f"₹{row['entry_used']:.2f}"  if pd.notna(row["entry_used"]) else "N/A")
        c2.metric("CMP ₹",     f"₹{row['cmp']:.2f}"         if pd.notna(row["cmp"])        else "N/A")
        c3.metric("Gain/Loss", f"{gain:.1f}%"                if pd.notna(gain)              else "N/A",
                  delta=f"{gain:.1f}%"                       if pd.notna(gain)              else None,
                  delta_color="normal")
        c4.metric("SL ₹",      f"₹{row['sl']:.2f}"          if pd.notna(row["sl"])         else "Not set")
        c5.metric("Status",    status)

        col1, col2 = st.columns(2)
        col1.markdown(f"**Channel Outcome:** {row['llm_outcome']}")
        col2.markdown(f"**Updates posted:** {int(row['update_count'])}  |  **Days dormant:** {int(row['days_since_update'])}")

        st.markdown("---")
