import streamlit as st
import pandas as pd
import plotly.express as px
from fpl_engine import FPLMoneyLeague

st.set_page_config(page_title="Sailors Earnings Tracker", page_icon="💰", layout="wide")

fpl = FPLMoneyLeague("7492")

st.title("💰 Sailors Cumulative Earnings")
st.markdown("Tracking weekly **GW Cash** payouts/penalties and cumulative net standing across the season.")

with st.sidebar:
    st.header("Tracker Controls")
    if st.button("🔄 Refresh League Data"):
        st.cache_data.clear()

@st.cache_data(ttl=3600, show_spinner=False)
def load_earnings_data():
    return fpl.get_cumulative_earnings()

with st.spinner("Crunching weekly payouts across the Sailors league..."):
    df = load_earnings_data()

if df.empty:
    st.error("Unable to load league earnings data right now. Please try again later.")
    st.stop()

latest_gw = df['GW'].max()
summary_df = (
    df[df['GW'] == latest_gw]
    .sort_values(by=['Cumulative Cash', 'Cumulative Wins', 'Team ID'], ascending=[False, False, True])
    .reset_index(drop=True)
)

with st.sidebar:
    st.divider()
    all_managers = summary_df['Display Name'].tolist()
    selected_managers = st.multiselect(
        "Filter Rivals on Chart",
        options=all_managers,
        default=all_managers,
        help="Isolate 2 or 3 managers to compare head-to-head."
    )

# --- 1. TOP KPI CARDS ---
top_earner = summary_df.iloc[0]
biggest_loser = summary_df.iloc[-1]
most_wins_row = summary_df.sort_values(by=['Cumulative Wins', 'Cumulative Cash'], ascending=False).iloc[0]

c1, c2, c3 = st.columns(3)
c1.metric(
    label="🏆 Top Net Earner",
    value=top_earner['Manager'],
    delta=f"${top_earner['Cumulative Cash']:+,.0f}"
)
c2.metric(
    label="🔥 Most 1st Place GWs",
    value=most_wins_row['Manager'],
    delta=f"{most_wins_row['Cumulative Wins']} GW Wins"
)
c3.metric(
    label="💸 Deepest in the Red",
    value=biggest_loser['Manager'],
    delta=f"${biggest_loser['Cumulative Cash']:+,.0f}"
)

st.divider()

# --- 2. CUMULATIVE LINE CHART ---
st.subheader("📈 Cumulative Net Earnings Race")

if selected_managers:
    chart_df = df[df['Display Name'].isin(selected_managers)]
    
    fig = px.line(
        chart_df,
        x="GW",
        y="Cumulative Cash",
        color="Display Name",
        markers=True,
        labels={"Cumulative Cash": "Net Cash ($)", "GW": "Gameweek"},
        template="plotly_white",
        hover_data={"GW Cash": ":+$,.0f", "GW Rank": True, "GW Points": True}
    )
    
    # Break-even line at $0
    fig.add_hline(y=0, line_dash="dash", line_color="gray", annotation_text="Break-Even ($0)")
    
    fig.update_layout(
        hovermode="x unified",
        xaxis=dict(dtick=1),
        yaxis=dict(tickprefix="$"),
        legend_title_text="Sailors"
    )
    
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Select at least one manager in the sidebar to view the race chart.")

st.divider()

# --- 3. STYLED SUMMARY TABLE ---
st.subheader("📋 Season Net Earnings Leaderboard")

display_df = summary_df[['Manager', 'Team Name', 'Cumulative Wins', 'GW Cash', 'Cumulative Cash']].copy()
display_df.insert(0, 'Rank', display_df.index + 1)
display_df.columns = ['Rank', 'Manager', 'Team Name', '1st Place GWs', f'GW{latest_gw} Cash ($)', 'Cumulative Net ($)']

styled_table = (
    display_df.style
    .format({
        f'GW{latest_gw} Cash ($)': '${:+,.0f}',
        'Cumulative Net ($)': '${:+,.0f}'
    })
    .background_gradient(subset=['Cumulative Net ($)'], cmap='RdYlGn')
)

st.dataframe(
    styled_table,
    use_container_width=True,
    hide_index=True
)