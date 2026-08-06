import time
import streamlit as st
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="Carbon Capture Technology Assessment Dashboard", layout="wide")

# ---------------------------------------------------------------------------
# Simple rate limiting (per browser session)
# ---------------------------------------------------------------------------
RATE_LIMIT_MAX_ACTIONS = 20
RATE_LIMIT_WINDOW_SECONDS = 60

if "action_timestamps" not in st.session_state:
    st.session_state.action_timestamps = []

now = time.time()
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

st.markdown(
    """
    <style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem;}
    h1 {font-weight: 700; letter-spacing: -0.02em;}
    h2, h3 {font-weight: 600; letter-spacing: -0.01em;}
    [data-testid="stMetricValue"] {font-size: 1.6rem; font-weight: 700;}
    [data-testid="stMetricLabel"] {font-size: 0.85rem; color: #6b7280;}
    div[data-testid="stExpander"] details summary p {font-weight: 600;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Carbon Capture Technology Assessment Dashboard")
st.markdown(
    "<span style='color:#4b5563; font-size:1.05rem;'>Compare pre-combustion, post-combustion, "
    "oxy-fuel combustion, and direct air capture technologies.</span>",
    unsafe_allow_html=True,
)
st.caption("Cost, capture rate, energy requirement, and scalability figures based on published techno-economic studies — see the Methodology section below for assumptions.")

# ---------------------------------------------------------------------------
# Reference technology data (anchored at REFERENCE_CAPACITY tonnes/year)
# ---------------------------------------------------------------------------
# Values researched from DOE, IPCC, and published techno-economic studies:
# - Pre-combustion cost/capture rate: US DOE (energy.gov/pre-combustion-carbon-capture-research)
# - Post-combustion cost: Romeo et al. 2008; DOE efficiency penalty figures
# - Oxy-fuel energy penalty: Cau et al. 2018 / ACS Omega review (9-13% typical)
# - Direct air capture cost and energy use: Mission Zero Technologies / ETH Zurich (2024); industry reports
REFERENCE_CAPACITY = 500_000  # tonnes/year — cost figures below are anchored at this scale

methods = {
    "Pre-combustion": {
        "capture_rate": 0.90,
        "cost_low": 30,
        "cost_high": 60,
        "energy_requirement": "~7-11% plant efficiency penalty (steam use in water-gas shift)",
        "scalability": "New-build IGCC plants only — limited existing fleet",
        "scale_exponent": 0.65,
    },
    "Post-combustion": {
        "capture_rate": 0.90,
        "cost_low": 52,
        "cost_high": 90,
        "energy_requirement": "~20-30% efficiency penalty (heat for solvent regeneration)",
        "scalability": "Retrofittable to existing plants — most widely deployed",
        "scale_exponent": 0.65,
    },
    "Oxy-fuel combustion": {
        "capture_rate": 0.95,
        "cost_low": 40,
        "cost_high": 50,
        "energy_requirement": "~9-13% efficiency penalty (air separation unit)",
        "scalability": "Few full-scale demonstrations — moderate readiness",
        "scale_exponent": 0.70,
    },
    "Direct air capture": {
        "capture_rate": 0.90,
        "cost_low": 200,
        "cost_high": 1000,
        "energy_requirement": "5-15 GJ/tonne captured — very energy intensive",
        "scalability": "Early stage — only a handful of commercial plants worldwide",
        "scale_exponent": 0.60,
    },
}

with st.expander("Reference data (baseline, before scale/sensitivity adjustment)"):
    ref_df = pd.DataFrame([
        {
            "Technology": name,
            "Capture rate": d["capture_rate"],
            "Baseline cost ($/tonne)": (d["cost_low"] + d["cost_high"]) / 2,
            "Cost range": f"${d['cost_low']}–${d['cost_high']}",
            "Energy requirement": d["energy_requirement"],
            "Scalability": d["scalability"],
        }
        for name, d in methods.items()
    ])
    st.dataframe(
        ref_df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Capture rate": st.column_config.ProgressColumn(
                "Capture rate", min_value=0, max_value=1, format="%.0f%%"
            ),
            "Baseline cost ($/tonne)": st.column_config.NumberColumn(
                "Baseline cost ($/tonne)", format="$%.0f"
            ),
        },
    )
    st.caption(f"Baseline figures anchored at a {REFERENCE_CAPACITY:,} t/yr reference plant, before this session's scale and sensitivity adjustments are applied.")

# ---------------------------------------------------------------------------
# Sidebar input
# ---------------------------------------------------------------------------
st.sidebar.header("Plant Emissions Input")
annual_emissions = st.sidebar.number_input(
    "Annual CO2 emissions (tonnes/year)",
    min_value=1,
    value=500000,
    step=10000,
)

st.sidebar.header("Sensitivity")
energy_price_multiplier = st.sidebar.slider(
    "Energy price sensitivity (x baseline)",
    min_value=0.5,
    max_value=2.0,
    value=1.0,
    step=0.1,
    help=(
        "Rough stress-test lever: technologies with larger energy penalties "
        "(see 'Energy requirement' column) are more exposed to energy price "
        "swings. This scales cost ranges proportionally to each technology's "
        "energy intensity — it is a simplified illustrative adjustment, not "
        "a calibrated economic model."
    ),
)

# ---------------------------------------------------------------------------
# Scale-adjusted cost model
# ---------------------------------------------------------------------------
# Six-tenths rule (common chemical-engineering cost-scaling heuristic):
#   cost_per_unit(capacity) ≈ cost_per_unit(ref_capacity) * (capacity/ref_capacity)^(exponent - 1)
# Applied per-technology using an illustrative scale_exponent (0.60-0.70), since
# published technology-specific exponents vary by source and plant design.
# The scale factor is clamped so it can't runaway to unrealistic multiples at
# very small or very large input values.
def scale_factor(exponent: float, capacity: float, reference: float) -> float:
    raw = (capacity / reference) ** (exponent - 1)
    return min(max(raw, 0.3), 3.0)  # clamp to 0.3x-3x of reference cost/tonne

# Energy-exposure weighting used only for the sensitivity slider — technologies
# with bigger efficiency penalties get proportionally more swing from the slider.
energy_exposure = {
    "Pre-combustion": 0.09,
    "Post-combustion": 0.25,
    "Oxy-fuel combustion": 0.11,
    "Direct air capture": 0.5,  # normalized proxy for GJ/tonne intensity, not a direct %
}

st.subheader("Results")

rows = []
for name, data in methods.items():
    sf = scale_factor(data["scale_exponent"], annual_emissions, REFERENCE_CAPACITY)
    energy_adj = 1 + (energy_price_multiplier - 1) * energy_exposure[name]

    adj_cost_low = data["cost_low"] * sf * energy_adj
    adj_cost_high = data["cost_high"] * sf * energy_adj
    avg_cost_per_tonne = (adj_cost_low + adj_cost_high) / 2

    captured = annual_emissions * data["capture_rate"]
    cost_low_total = captured * adj_cost_low
    cost_high_total = captured * adj_cost_high

    rows.append({
        "Technology": name,
        "CO2 captured (t/yr)": captured,
        "Cost/tonne": avg_cost_per_tonne,
        "Annual cost range": f"${cost_low_total:,.0f} – ${cost_high_total:,.0f}",
        "_avg_cost_per_tonne": avg_cost_per_tonne,
        "_low": adj_cost_low,
        "_high": adj_cost_high,
        "_captured_raw": captured,
    })

df = pd.DataFrame(rows)

best_preview = df.loc[df["_avg_cost_per_tonne"].idxmin()]
kpi1, kpi2, kpi3 = st.columns(3)
kpi1.metric("Lowest-cost option", best_preview["Technology"])
kpi2.metric("Best cost/tonne", f"${best_preview['_avg_cost_per_tonne']:,.0f}")
kpi3.metric("Plant scale", f"{annual_emissions:,.0f} t/yr")

st.write("")

display_df = df.drop(columns=["_avg_cost_per_tonne", "_low", "_high", "_captured_raw"])
st.dataframe(
    display_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "CO2 captured (t/yr)": st.column_config.NumberColumn("CO2 captured (t/yr)", format="%.0f"),
        "Cost/tonne": st.column_config.NumberColumn("Cost/tonne", format="$%.0f"),
    },
)
st.caption("Energy requirement and scalability notes for each technology are in the reference table above.")

st.caption(
    "Note: Direct air capture doesn't capture emissions directly from a plant's "
    "exhaust — it removes CO2 from ambient air anywhere. Figures here represent "
    "an equivalent offset amount, not a direct capture rate from this specific facility. "
    "Cost ranges above reflect both the plant-scale adjustment and the energy "
    "sensitivity slider."
)

# ---------------------------------------------------------------------------
# Chart with uncertainty bands
# ---------------------------------------------------------------------------
st.subheader("Cost Comparison (with uncertainty range)")

chart_df = df.sort_values("_avg_cost_per_tonne")
error_plus = chart_df["_high"] - chart_df["_avg_cost_per_tonne"]
error_minus = chart_df["_avg_cost_per_tonne"] - chart_df["_low"]

BAR_COLORS = ["#1E3A5F", "#2E6F95", "#4FA0B0", "#7FC8A9"]
max_x = float((chart_df["_high"]).max())

fig = go.Figure()
fig.add_trace(go.Bar(
    x=chart_df["_avg_cost_per_tonne"],
    y=chart_df["Technology"],
    orientation="h",
    marker=dict(color=BAR_COLORS[: len(chart_df)], line=dict(width=0)),
    error_x=dict(
        type="data",
        symmetric=False,
        array=error_plus,
        arrayminus=error_minus,
        color="rgba(60,60,60,0.55)",
        thickness=1.5,
        width=4,
    ),
    hovertemplate="<b>%{y}</b><br>Midpoint: $%{x:,.0f}/tonne<extra></extra>",
    cliponaxis=False,
))

# Place value labels past the end of each error bar so they never collide
# with the bar or the error whiskers.
label_offset = max_x * 0.03
for _, r in chart_df.iterrows():
    fig.add_annotation(
        x=r["_high"] + label_offset,
        y=r["Technology"],
        text=f"${r['_avg_cost_per_tonne']:,.0f}",
        showarrow=False,
        font=dict(size=13, color="#333333"),
        xanchor="left",
    )

fig.update_layout(
    xaxis_title="Cost per tonne CO2 ($) — midpoint with low/high range",
    yaxis_title="",
    xaxis=dict(range=[0, max_x * 1.25], gridcolor="rgba(0,0,0,0.06)"),
    yaxis=dict(showgrid=False),
    plot_bgcolor="white",
    paper_bgcolor="white",
    margin=dict(l=10, r=100, t=20, b=40),
    bargap=0.35,
    font=dict(family="sans-serif", size=13),
)
st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# Simple recommendation
# ---------------------------------------------------------------------------
st.subheader("Suggested Technology")

best = df.loc[df["_avg_cost_per_tonne"].idxmin()]
st.markdown(
    f"""
    <div style="
        border-left: 4px solid #2E6F95;
        background-color: #F3F7FA;
        padding: 1rem 1.25rem;
        border-radius: 6px;
        margin-bottom: 0.5rem;
    ">
        <div style="font-size:0.8rem; color:#2E6F95; font-weight:600; text-transform:uppercase; letter-spacing:0.03em;">
            Recommended at this scale
        </div>
        <div style="font-size:1.3rem; font-weight:700; color:#1E3A5F; margin:0.2rem 0 0.4rem 0;">
            {best['Technology']} — ${best['_avg_cost_per_tonne']:,.0f}/tonne
        </div>
        <div style="font-size:0.92rem; color:#4b5563; line-height:1.5;">
            At {annual_emissions:,.0f} t/yr with the current sensitivity setting, this technology shows
            the lowest scale-and-sensitivity-adjusted average cost per tonne CO2. This remains a
            simplified, cost-only comparison — real technology selection also depends on plant type,
            retrofit feasibility, energy availability, and site-specific factors not captured here.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Methodology & assumptions
# ---------------------------------------------------------------------------
with st.expander("Methodology & assumptions"):
    st.markdown(
        """
**Baseline cost figures** are anchored at a reference plant scale of
**500,000 tonnes CO2/year**, sourced from published techno-economic studies
(DOE, IPCC, and peer-reviewed literature — see in-code source notes).

**Scale adjustment** uses the chemical-engineering *"six-tenths rule"*
(cost scales with capacity raised to an exponent, typically 0.6–0.7, rather
than linearly — larger plants get cheaper per-tonne costs). Exponents used
here (0.60–0.70 depending on technology) are **illustrative assumptions**,
not precise published values for each specific technology, and the resulting
scale factor is clamped to 0.3x–3x of the reference cost to avoid unrealistic
extremes at very small or very large inputs.

**Energy sensitivity slider** applies a rough, technology-weighted adjustment
based on each technology's relative energy-penalty exposure. It is a
directional stress-test, not a calibrated energy-market model.

**Known limitations:**
- Does not model capital cost financing, carbon credit/tax incentives, or
  region-specific energy prices
- Does not account for retrofit vs. new-build cost differences
- Scale exponents and energy-exposure weights are simplifying assumptions,
  not technology-specific published figures

This tool is intended for **illustrative, educational comparison** — not for
investment or engineering decisions without further site-specific analysis.
        """
    )

# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------
st.markdown("---")
st.caption(
    "Built on findings from independent research into carbon capture and "
    "sustainability in oil refining. Figures are approximate and intended for "
    "illustrative, educational comparison — not for investment or engineering "
    "decisions without further site-specific analysis. This app does not "
    "collect, store, or share any personal data."
)
