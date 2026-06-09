
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import ast

st.set_page_config(page_title="Chart Bank Audit", layout="wide", page_icon="📊")

# ── LOAD DATA ──────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    df = pd.read_csv("calls_pnl.csv")
    df["call_date"] = pd.to_datetime(df["call_date"])
    df["year"] = df["call_date"].dt.year
    return df

df = load_data()

# ── SIDEBAR ────────────────────────────────────────────────────────────────
st.sidebar.title("📊 Chart Bank Audit")
st.sidebar.markdown("*Independent audit of 600+ trading calls*")
page = st.sidebar.radio("Navigate", [
    "Overview",
    "All Calls",
    "Forgotten Calls",
    "Performance Over Time",
    "Call Deep Dive"
])

# ── PAGE 1: OVERVIEW ───────────────────────────────────────────────────────
if page == "Overview":
    st.title("Chart Bank - Mv :- Audit Dashboard")
    st.caption("Independent price-verified analysis of 600 equity recommendations (2020–2026)")

    g = df["gain_loss_pct"].dropna()

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total Calls", len(df))
    col2.metric("Win Rate", f"{(g > 0).mean()*100:.1f}%")
    col3.metric("Median Return", f"{g.median():.1f}%")
    col4.metric("Best Call", f"{g.max():.0f}%")
    col5.metric("Reported SL Hits", "26",
                delta=f"Actual: 72", delta_color="inverse")

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Price Status Breakdown")
        status_counts = df["price_status"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
        colors = {
            "ABOVE_T2": "#00C853",
            "ABOVE_T1": "#69F0AE",
            "ABOVE_ENTRY": "#B9F6CA",
            "BELOW_ENTRY": "#FF6D00",
            "AT_OR_BELOW_SL": "#D50000",
        }
        fig = px.pie(status_counts, values="Count", names="Status",
                     color="Status",
                     color_discrete_map=colors,
                     hole=0.4)
        fig.update_traces(textposition="inside", textinfo="percent+label")
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.subheader("Win Rate by Year")
        yr = df.groupby("year").apply(
            lambda x: pd.Series({
                "win_rate": (x["gain_loss_pct"] > 0).mean() * 100,
                "calls": len(x)
            })
        ).reset_index()
        fig2 = px.bar(yr, x="year", y="win_rate",
                      text="calls",
                      labels={"win_rate": "Win Rate %", "year": "Year"},
                      color="win_rate",
                      color_continuous_scale=["#D50000", "#FF6D00", "#00C853"],
                      range_color=[0, 100])
        fig2.update_traces(texttemplate="%{text} calls", textposition="outside")
        fig2.add_hline(y=50, line_dash="dash", line_color="white", opacity=0.5)
        fig2.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")
    st.subheader("⚠️ Survivorship Bias")
    col1, col2, col3 = st.columns(3)
    col1.metric("Channel Reported SL Hits", "26")
    col2.metric("Price-Verified SL Breaches", "72", delta="2.8x underreported", delta_color="inverse")
    col3.metric("Claimed Wins Now Below Entry", "75")

    conflict = df[
        (df["llm_outcome"].isin(["ALL_TARGETS_HIT","T1_HIT","T2_HIT"])) &
        (df["price_status"].isin(["BELOW_ENTRY","AT_OR_BELOW_SL"]))
    ]
    with st.expander("See calls where channel claimed win but stock is now below entry"):
        st.dataframe(
            conflict[["call_date","stock_name","entry_used","cmp",
                      "gain_loss_pct","llm_outcome","price_status"]]
            .sort_values("gain_loss_pct")
            .rename(columns={
                "call_date": "Date", "stock_name": "Stock",
                "entry_used": "Entry", "cmp": "CMP",
                "gain_loss_pct": "Gain/Loss %",
                "llm_outcome": "Channel Said",
                "price_status": "Price Reality"
            }),
            use_container_width=True
        )

# ── PAGE 2: ALL CALLS ──────────────────────────────────────────────────────
elif page == "All Calls":
    st.title("All Recommendations")

    col1, col2, col3 = st.columns(3)
    with col1:
        status_filter = st.multiselect(
            "Filter by Status",
            options=df["price_status"].dropna().unique().tolist(),
            default=[]
        )
    with col2:
        outcome_filter = st.multiselect(
            "Filter by Channel Outcome",
            options=df["llm_outcome"].dropna().unique().tolist(),
            default=[]
        )
    with col3:
        year_filter = st.multiselect(
            "Filter by Year",
            options=sorted(df["year"].unique().tolist()),
            default=[]
        )

    filtered = df.copy()
    if status_filter:
        filtered = filtered[filtered["price_status"].isin(status_filter)]
    if outcome_filter:
        filtered = filtered[filtered["llm_outcome"].isin(outcome_filter)]
    if year_filter:
        filtered = filtered[filtered["year"].isin(year_filter)]

    st.caption(f"Showing {len(filtered)} calls")

    sort_col = st.selectbox("Sort by", ["gain_loss_pct", "call_date",
                                         "stock_name", "days_since_update"],
                             index=0)
    sort_asc = st.checkbox("Ascending", value=False)

    display_df = filtered[[
        "call_date", "stock_name", "nse_ticker", "entry_used",
        "cmp", "gain_loss_pct", "sl", "price_status",
        "llm_outcome", "update_count", "days_since_update"
    ]].sort_values(sort_col, ascending=sort_asc).rename(columns={
        "call_date": "Date", "stock_name": "Stock", "nse_ticker": "Ticker",
        "entry_used": "Entry", "cmp": "CMP", "gain_loss_pct": "Gain/Loss %",
        "sl": "SL", "price_status": "Price Status",
        "llm_outcome": "Channel Outcome", "update_count": "Updates",
        "days_since_update": "Days Since Update"
    })

    st.dataframe(
        display_df.style.background_gradient(
            subset=["Gain/Loss %"], cmap="RdYlGn", vmin=-100, vmax=200
        ),
        use_container_width=True,
        height=600
    )

# ── PAGE 3: FORGOTTEN CALLS ────────────────────────────────────────────────
elif page == "Forgotten Calls":
    st.title("🕳️ Forgotten Calls")
    st.markdown("*Calls with zero updates, open for 90+ days. The channel moved on — but followers may still be holding.*")

    forgotten = df[(df["update_count"] == 0) & (df["days_since_update"] >= 90)]
    g = forgotten["gain_loss_pct"].dropna()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Forgotten Calls", len(forgotten))
    col2.metric("Currently Profitable", f"{(g > 0).sum()} ({(g > 0).mean()*100:.0f}%)")
    col3.metric("Currently at Loss", f"{(g < 0).sum()} ({(g < 0).mean()*100:.0f}%)")
    col4.metric("Median Return", f"{g.median():.1f}%")

    fig = px.histogram(forgotten, x="gain_loss_pct", nbins=30,
                       title="Distribution of Returns on Forgotten Calls",
                       labels={"gain_loss_pct": "Gain/Loss %"},
                       color_discrete_sequence=["#FF6D00"])
    fig.add_vline(x=0, line_dash="dash", line_color="white")
    fig.add_vline(x=g.median(), line_dash="dot", line_color="#00C853",
                  annotation_text=f"Median: {g.median():.1f}%")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("All Forgotten Calls")
    st.dataframe(
        forgotten[[
            "call_date", "stock_name", "entry_used", "cmp",
            "gain_loss_pct", "price_status", "days_since_update"
        ]].sort_values("gain_loss_pct").rename(columns={
            "call_date": "Date", "stock_name": "Stock",
            "entry_used": "Entry", "cmp": "CMP",
            "gain_loss_pct": "Gain/Loss %",
            "price_status": "Status",
            "days_since_update": "Days Dormant"
        }),
        use_container_width=True,
        height=500
    )

# ── PAGE 4: PERFORMANCE OVER TIME ─────────────────────────────────────────
elif page == "Performance Over Time":
    st.title("📈 Performance Over Time")

    yr = df.groupby("year").apply(
        lambda x: pd.Series({
            "win_rate": round((x["gain_loss_pct"] > 0).mean() * 100, 1),
            "median_return": round(x["gain_loss_pct"].median(), 1),
            "avg_return": round(x["gain_loss_pct"].mean(), 1),
            "calls": len(x),
            "sl_breaches": (x["price_status"] == "AT_OR_BELOW_SL").sum()
        })
    ).reset_index()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=yr["year"], y=yr["calls"],
        name="# Calls", yaxis="y2",
        marker_color="rgba(100,100,255,0.3)"
    ))
    fig.add_trace(go.Scatter(
        x=yr["year"], y=yr["win_rate"],
        name="Win Rate %", mode="lines+markers",
        line=dict(color="#00C853", width=3),
        marker=dict(size=8)
    ))
    fig.add_trace(go.Scatter(
        x=yr["year"], y=yr["median_return"],
        name="Median Return %", mode="lines+markers",
        line=dict(color="#FF6D00", width=3),
        marker=dict(size=8)
    ))
    fig.add_hline(y=50, line_dash="dash", line_color="white", opacity=0.3)
    fig.update_layout(
        title="Win Rate and Median Return by Year",
        yaxis=dict(title="% ", range=[-50, 200]),
        yaxis2=dict(title="# Calls", overlaying="y", side="right"),
        legend=dict(orientation="h", y=1.1)
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Year by Year Breakdown")
    st.dataframe(yr.rename(columns={
        "year": "Year", "win_rate": "Win Rate %",
        "median_return": "Median Return %",
        "avg_return": "Avg Return %",
        "calls": "# Calls", "sl_breaches": "SL Breaches"
    }), use_container_width=True)

# ── PAGE 5: CALL DEEP DIVE ────────────────────────────────────────────────
elif page == "Call Deep Dive":
    st.title("🔍 Call Deep Dive")

    stock_list = sorted(df["stock_name"].dropna().unique().tolist())
    selected = st.selectbox("Select a stock", stock_list)

    stock_calls = df[df["stock_name"] == selected].sort_values("call_date")

    for _, row in stock_calls.iterrows():
        gain = row["gain_loss_pct"]
        color = "🟢" if gain and gain > 0 else "🔴"

        st.markdown(f"### {color} {row['stock_name']} — {str(row['call_date'])[:10]}")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Entry", f"₹{row['entry_used']:.2f}" if pd.notna(row['entry_used']) else "N/A")
        col2.metric("CMP", f"₹{row['cmp']:.2f}" if pd.notna(row['cmp']) else "N/A")
        col3.metric("Gain/Loss", f"{gain:.1f}%" if pd.notna(gain) else "N/A")
        col4.metric("SL", f"₹{row['sl']:.2f}" if pd.notna(row['sl']) else "Not set")

        col1, col2 = st.columns(2)
        col1.markdown(f"**Price Status:** {row['price_status']}")
        col2.markdown(f"**Channel Outcome:** {row['llm_outcome']}")

        st.markdown(f"**Updates posted:** {int(row['update_count'])}")
        st.markdown("---")
