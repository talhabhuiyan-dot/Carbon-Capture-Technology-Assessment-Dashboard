import streamlit as st

st.title("Carbon Capture Technology Assessment Dashboard")
st.write("Compare pre-combustion, post-combustion, oxy-fuel combustion, and direct air capture technologies.")

methods = {
    "Pre-combustion": {"capture_rate": 0.90, "cost_low": 30, "cost_high": 60},
    "Post-combustion": {"capture_rate": 0.90, "cost_low": 50, "cost_high": 90},
    "Oxy-fuel combustion": {"capture_rate": 0.95, "cost_low": 40, "cost_high": 50},
    "Direct air capture": {"capture_rate": 0.90, "cost_low": 200, "cost_high": 1000},
}

st.write(methods)

st.sidebar.header("Plant Emissions Input")
annual_emissions = st.sidebar.number_input(
    "Annual CO2 emissions (tonnes/year)",
    min_value=0,
    value=500000,
    step=10000
)
st.write("Annual emissions entered:", annual_emissions)

import pandas as pd

st.subheader("Results")

rows = []
for name, data in methods.items():
    captured = annual_emissions * data["capture_rate"]
    cost_low_total = captured * data["cost_low"]
    cost_high_total = captured * data["cost_high"]
    rows.append({
        "Technology": name,
        "CO2 captured (t/yr)": f"{captured:,.0f}",
        "Cost range ($/yr)": f"${cost_low_total:,.0f} - ${cost_high_total:,.0f}"
    })

df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True)

st.caption("Note: Direct air capture doesn't capture emissions directly from a plant's exhaust — it removes CO2 from ambient air anywhere. Figures here represent an equivalent offset amount, not a direct capture rate from this specific facility.")

