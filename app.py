import streamlit as st
st.title("Carbon Capture Technology Assessment Dashboard")
st.write("Compare pre-combustion, post-combustion, oxy-fuel combustion, and direct air capture technologies.")
 
# Values researched from DOE, IPCC, and published techno-economic studies:
# - Pre-combustion cost/capture rate: US DOE (energy.gov/pre-combustion-carbon-capture-research)
# - Post-combustion cost: Romeo et al. 2008; DOE efficiency penalty figures
# - Oxy-fuel energy penalty: Cau et al. 2018 / ACS Omega review (9-13% typical)
# - Direct air capture 2025 cost range and energy use: industry reports (Climeworks/Carbon Engineering scale), Belfer Center
methods = {
    "Pre-combustion": {"capture_rate": 0.90, "cost_low": 30, "cost_high": 60, "energy_requirement": "~7-11% plant efficiency penalty (steam use in water-gas shift)", "scalability": "New-build IGCC plants only - limited existing fleet"},
    "Post-combustion": {"capture_rate": 0.90, "cost_low": 52, "cost_high": 90, "energy_requirement": "~20-30% efficiency penalty (heat for solvent regeneration)", "scalability": "Retrofittable to existing plants - most widely deployed"},
    "Oxy-fuel combustion": {"capture_rate": 0.95, "cost_low": 40, "cost_high": 50, "energy_requirement": "~9-13% efficiency penalty (air separation unit)", "scalability": "Few full-scale demonstrations - moderate readiness"},
    "Direct air capture": {"capture_rate": 0.90, "cost_low": 400, "cost_high": 1000, "energy_requirement": "5-15 GJ/tonne captured - very energy intensive", "scalability": "Early stage - only a handful of commercial plants worldwide"},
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
        "Cost range ($/yr)": f"${cost_low_total:,.0f} - ${cost_high_total:,.0f}",
        "Energy requirement": data["energy_requirement"],
        "Scalability": data["scalability"]
    })
df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True)
st.caption("Note: Direct air capture doesn't capture emissions directly from a plant's exhaust — it removes CO2 from ambient air anywhere. Figures here represent an equivalent offset amount, not a direct capture rate from this specific facility.")
 
# Simple cost comparison chart
st.subheader("Average Cost Comparison")
chart_data = pd.DataFrame({
    "Technology": list(methods.keys()),
    "Avg Cost ($/tonne)": [(m["cost_low"] + m["cost_high"]) / 2 for m in methods.values()]
})
chart_data = chart_data.set_index("Technology")
st.bar_chart(chart_data)
