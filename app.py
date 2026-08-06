import time
import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Carbon Capture Technology Assessment Dashboard", layout="wide")

# ---------------------------------------------------------------------------
# Simple rate limiting (per browser session)
# ---------------------------------------------------------------------------
RATE_LIMIT_MAX_ACTIONS = 20      # max interactions allowed
RATE_LIMIT_WINDOW_SECONDS = 60   # per this many seconds

if "action_timestamps" not in st.session_state:
    st.session_state.action_timestamps = []

now = time.time()
# Keep only timestamps within the rolling window
st.session_state.action_timestamps = [
    t for t in st.session_state.action_timestamps
    if now - t < RATE_LIMIT_WINDOW_SECONDS
]

if len(st.session_state.action_timestamps) >= RATE_LIMIT_MAX_ACTIONS:
    st.error(
        f"You're interacting too quickly. Please wait a moment "
        f"(limit: {RATE_LIMIT_MAX_ACTIONS} actions per {RATE_LIMIT_WINDOW_SECONDS}s)."
    )
    st.stop()

st.session_state.action_timestamps.append(now)

st.title("Carbon Capture Technology Assessment Dashboard")
st.write("Compare pre-combustion, post-combustion, oxy-fuel combustion, and direct air capture technologies.")
st.caption("Cost, capture rate, energy requirement, and scalability figures based on published techno-economic studies — see the accompanying research write-up for full sources.")

# Values researched from DOE, IPCC, and published techno-economic studies:
# - Pre-combustion cost/capture rate: US DOE (energy.gov/pre-combustion-carbon-capture-research)
# - Post-combustion cost: Romeo et al. 2008; DOE efficiency penalty figures
# - Oxy-fuel energy penalty: Cau et al. 2018 / ACS Omega review (9-13% typical)
# - Direct air capture cost and energy use: Mission Zero Technologies / ETH Zurich (2024); industry reports
methods = {
    "Pre-combustion": {
        "capture_rate": 0.90,
        "cost_low": 30,
        "cost_high": 60,
        "energy_requirement": "~7-11% plant efficiency penalty (steam use in water-gas shift)",
        "scalability": "New-build IGCC plants only — limited existing fleet",
    },
    "Post-combustion": {
        "capture_rate": 0.90,
        "cost_low": 52,
        "cost_high": 90,
        "energy_requirement": "~20-30% efficiency penalty (heat for solvent regeneration)",
        "scalability": "Retrofittable to existing plants — most widely deployed",
    },
    "Oxy-fuel combustion": {
        "capture_rate": 0.95,
        "cost_low": 40,
        "cost_high": 50,
        "energy_requirement": "~9-13% efficiency penalty (air separation unit)",
        "scalability": "Few full-scale demonstrations — moderate readiness",
    },
    "Direct air capture": {
        "capture_rate": 0.90,
        "cost_low": 200,
        "cost_high": 1000,
        "energy_requirement": "5-15 GJ/tonne captured — very energy intensive",
        "scalability": "Early stage — only a handful of commercial plants worldwide",
    },
}

with st.expander("View raw technology data"):
    st.write(methods)

# ---------------------------------------------------------------------------
# Sidebar input
# ---------------------------------------------------------------------------
st.sidebar.header("Plant Emissions Input")
annual_emissions = st.sidebar.number_input(
    "Annual CO2 emissions (tonnes/year)",
    min_value=0,
    value=500000,
    step=10000,
)

# ---------------------------------------------------------------------------
# Calculations
# ---------------------------------------------------------------------------
st.subheader("Results")

rows = []
for name, data in methods.items():
    captured = annual_emissions * data["capture_rate"]
    cost_low_total = captured * data["cost_low"]
    cost_high_total = captured * data["cost_high"]
    avg_cost_per_tonne = (data["cost_low"] + data["cost_high"]) / 2

    rows.append({
        "Technology": name,
        "CO2 captured (t/yr)": f"{captured:,.0f}",
        "Cost range ($/yr)": f"${cost_low_total:,.0f} - ${cost_high_total:,.0f}",
        "Energy requirement": data["energy_requirement"],
        "Scalability": data["scalability"],
        "_avg_cost_per_tonne": avg_cost_per_tonne,
        "_captured_raw": captured,
    })

df = pd.DataFrame(rows)
display_df = df.drop(columns=["_avg_cost_per_tonne", "_captured_raw"])
st.dataframe(display_df, use_container_width=True, hide_index=True)

st.caption(
    "Note: Direct air capture doesn't capture emissions directly from a plant's "
    "exhaust — it removes CO2 from ambient air anywhere. Figures here represent "
    "an equivalent offset amount, not a direct capture rate from this specific facility."
)

# ---------------------------------------------------------------------------
# Chart
# ---------------------------------------------------------------------------
st.subheader("Average Cost Comparison")

chart_data = df[["Technology", "_avg_cost_per_tonne"]].rename(
    columns={"_avg_cost_per_tonne": "Avg Cost ($/tonne)"}
).sort_values("Avg Cost ($/tonne)")

fig = px.bar(
    chart_data,
    x="Avg Cost ($/tonne)",
    y="Technology",
    orientation="h",
    text="Avg Cost ($/tonne)",
)
fig.update_traces(texttemplate="$%{text:.0f}", textposition="outside")
fig.update_layout(yaxis_title="", xaxis_title="Average cost per tonne CO2 ($)")
st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# Simple recommendation
# ---------------------------------------------------------------------------
st.subheader("Suggested Technology")

best = df.loc[df["_avg_cost_per_tonne"].idxmin()]
st.success(
    f"Based on average cost per tonne CO2 alone, **{best['Technology']}** offers "
    f"the lowest cost at your entered emissions level. This is a simplified, "
    f"cost-only comparison — real technology selection also depends on plant "
    f"type, retrofit feasibility, energy availability, and site-specific factors "
    f"not captured here."
)

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown("---")
st.caption(
    "Built on findings from independent research into carbon capture and "
    "sustainability in oil refining. Figures are approximate and intended for "
    "illustrative, educational comparison — not for investment or engineering "
    "decisions without further site-specific analysis."
)
