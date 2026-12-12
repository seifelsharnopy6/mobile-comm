"""
Wireless Fading & Delay Spread Analysis System
Mobile Communication project (Lecture 6) - Streamlit web interface

Run:  streamlit run app.py

Project files
    app.py            -> user interface (this file)
    calculations.py   -> Lecture 6 formulas and channel interpretation
    plots.py          -> matplotlib graphs
    presets.py        -> example environments
    styles.py         -> CSS and card helpers
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st

import plots
import styles
from calculations import (
    analyse_channel, compute_delay_metrics, db_to_linear, linear_to_db, validate_inputs,
    GUARD_FACTOR,
)
from presets import CUSTOM, DESCRIPTIONS, PRESETS, TEST

DEFAULT_ROWS = PRESETS[TEST]


# ----------------------------------------------------------------------
# Sidebar settings
# ----------------------------------------------------------------------
@dataclass
class Settings:
    preset: str
    n_paths: int
    unit: str            # "dB" or "linear"
    bandwidth_khz: float


def render_sidebar() -> Settings:
    st.sidebar.header("⚙️ Settings")
    preset = st.sidebar.selectbox("Environment", [CUSTOM] + list(PRESETS))
    if preset == CUSTOM:
        n_paths = st.sidebar.number_input("Number of paths", min_value=1, max_value=50, value=4, step=1)
    else:
        n_paths = len(PRESETS[preset])
        st.sidebar.caption(DESCRIPTIONS[preset])
        st.sidebar.caption(f"Paths: {n_paths}")

    unit_choice = st.sidebar.radio("Power unit", ["dB (relative)", "Linear"])
    unit = "dB" if unit_choice == "dB (relative)" else "linear"
    bandwidth = st.sidebar.number_input(
        "Signal bandwidth (kHz)", min_value=0.1, value=200.0, step=50.0,
        help="Used to decide flat vs frequency-selective fading and the ISI risk.",
    )
    st.sidebar.divider()
    st.sidebar.caption("Tip: edit any cell in the table, then press Calculate.")
    return Settings(preset, int(n_paths), unit, float(bandwidth))


# ----------------------------------------------------------------------
# Input section
# ----------------------------------------------------------------------
def build_table(s: Settings, rows=None) -> pd.DataFrame:
    """Create the table. rows = the user's own (delay, power dB) rows to keep, or None for the example data."""
    if rows is None:
        rows = DEFAULT_ROWS if s.preset == CUSTOM else PRESETS[s.preset]
    rows = list(rows)
    if s.preset == CUSTOM:
        rows = rows[: s.n_paths]
        last_delay, last_power = rows[-1]
        # extra example paths: 1 µs apart, 3 dB weaker each, never below -60 dB
        rows += [(last_delay + (i + 1), max(last_power - 3 * (i + 1), -60))
                 for i in range(s.n_paths - len(rows))]

    delays = [float(d) for d, _ in rows]
    powers = [float(p) for _, p in rows]
    if s.unit == "linear":
        powers = [float(f"{x:.6g}") for x in db_to_linear(powers)]   # 6 significant digits, never 0
    return pd.DataFrame({
        "Path": range(1, len(rows) + 1),
        "Delay (µs)": delays,
        f"Power ({s.unit})": powers,
    })


def read_rows(table: pd.DataFrame, unit: str):
    """Read (delay, power in dB) rows back from a table. Invalid powers become empty cells."""
    delays = table.iloc[:, 1].tolist()
    powers = table.iloc[:, 2].tolist()
    if unit == "linear":
        powers = [round(10 * np.log10(p), 4) if p > 0 else np.nan for p in powers]
    return list(zip(delays, powers))


def reset_table_if_needed(s: Settings):
    """Rebuild the table when the environment, path count or unit changes.
    Same environment -> keep the user's values (converted to the new unit, rows added or removed)."""
    signature = (s.preset, s.n_paths, s.unit)
    old = st.session_state.get("signature")
    if old == signature:
        return
    rows = None
    if old is not None and old[0] == s.preset:
        rows = read_rows(st.session_state["current"], old[2])
    st.session_state["signature"] = signature
    st.session_state["version"] = st.session_state.get("version", 0) + 1
    st.session_state["table"] = build_table(s, rows)
    st.session_state.pop("data", None)      # old results no longer match


def render_input_section(s: Settings):
    styles.section("1 · Multipath input")
    st.markdown('<p class="note">Enter the delay (µs) and power of every path.</p>', unsafe_allow_html=True)

    edited = st.data_editor(
        st.session_state["table"],
        hide_index=True,
        disabled=["Path"],
        key=f"editor_{st.session_state['version']}",
    )
    st.session_state["current"] = edited          # the table as the user sees it now

    if st.button("▶ Calculate", type="primary"):
        delays = edited.iloc[:, 1].to_numpy(dtype=float)
        powers = edited.iloc[:, 2].to_numpy(dtype=float)
        powers_lin = db_to_linear(powers) if s.unit == "dB" else powers

        error = validate_inputs(delays, powers_lin)
        if error:
            st.session_state.pop("data", None)
            st.error(error)
        else:
            st.session_state["data"] = (delays, powers_lin)
            st.session_state["calc_table"] = edited.copy()

    # Results must always match the table: drop them as soon as the table changes
    if "data" in st.session_state and not edited.equals(st.session_state["calc_table"]):
        st.session_state.pop("data")
        st.warning("The table has changed. Press Calculate to update the results.")


# ----------------------------------------------------------------------
# Results sections
# ----------------------------------------------------------------------
def fmt_khz(value: float) -> str:
    return "∞" if np.isinf(value) else f"{value:,.1f} kHz"


def render_metrics(m):
    styles.section("2 · Results dashboard")
    c1, c2, c3 = st.columns(3)
    with c1:
        styles.card("Excess delay", f"{m.excess_delay_us:.3f} µs", "τ latest − τ earliest")
    with c2:
        styles.card("Mean excess delay", f"{m.mean_excess_delay_us:.3f} µs", "Power-weighted average delay")
    with c3:
        styles.card("RMS delay spread", f"{m.rms_delay_spread_us:.3f} µs", "Spread around the mean delay")
    st.write("")
    c4, c5 = st.columns(2)
    with c4:
        styles.card("Coherence bandwidth", fmt_khz(m.bc_05_khz), "Bc ≈ 1 / (5 · τRMS)", "blue")
    with c5:
        styles.card("Coherence bandwidth", fmt_khz(m.bc_09_khz), "Bc ≈ 1 / (50 · τRMS)", "blue")


def render_analysis(m, a, bandwidth_khz):
    styles.section("3 · Channel analysis")
    fading_color = {"Flat": "green", "Borderline": "amber", "Frequency-Selective": "red"}[a.fading_type]
    isi_color = {"None": "green", "Low": "green", "Moderate": "amber", "High": "red"}[a.isi_risk]
    ratio = "∞" if np.isinf(a.ts_to_rms_ratio) else f"{a.ts_to_rms_ratio:.1f}"

    c1, c2, c3 = st.columns(3)
    with c1:
        styles.card("Fading type", a.fading_type, a.fading_note, fading_color)
    with c2:
        styles.card("ISI risk", a.isi_risk, f"Ts ≈ {a.symbol_period_us:.3f} µs · Ts/τRMS = {ratio}", isi_color)
    with c3:
        styles.card("Recommended guard interval", f"{a.guard_interval_us:.3f} µs",
                    f"{GUARD_FACTOR:g} × τRMS · conservative: {a.conservative_guard_us:.3f} µs", "blue")


def render_graphs(delays, powers_lin, m):
    styles.section("4 · Graphs")
    tab1, tab2, tab3 = st.tabs(["Power Delay Profile", "Power vs delay", "Time dispersion"])
    with tab1:
        st.pyplot(plots.plot_pdp(delays, linear_to_db(powers_lin),
                                 m.mean_excess_delay_us, m.rms_delay_spread_us))
    with tab2:
        st.pyplot(plots.plot_power_bars(delays, powers_lin))
    with tab3:
        st.pyplot(plots.plot_dispersion(delays, powers_lin, m.rms_delay_spread_us))


def render_download(m, a, bandwidth_khz):
    summary = pd.DataFrame({
        "Quantity": ["Excess delay (µs)", "Mean excess delay (µs)", "RMS delay spread (µs)",
                     "Bc 1/(5τRMS) (kHz)", "Bc 1/(50τRMS) (kHz)", "Signal bandwidth (kHz)",
                     "Fading type", "ISI risk", "Recommended guard interval (µs)"],
        "Value": [m.excess_delay_us, m.mean_excess_delay_us, m.rms_delay_spread_us,
                  m.bc_05_khz, m.bc_09_khz, bandwidth_khz,
                  a.fading_type, a.isi_risk, a.guard_interval_us],
    })
    st.download_button("⬇ Download results (CSV)", summary.to_csv(index=False).encode("utf-8"),
                       file_name="delay_spread_results.csv", mime="text/csv")


def render_theory():
    with st.expander("📘 Formulas used:"):
        st.latex(r"\tau_{excess} = \tau_{latest} - \tau_{earliest}")
        st.latex(r"\bar{\tau} = \frac{\sum_i P_i \tau_i}{\sum_i P_i}")
        st.latex(r"\tau_{RMS} = \sqrt{\overline{\tau^2} - \bar{\tau}^2}")
        st.latex(r"B_c \approx \frac{1}{5\,\tau_{RMS}} \qquad B_c \approx \frac{1}{50\,\tau_{RMS}}")
        st.caption("Pᵢ is the linear power of path i. Mean excess delay is measured from the first arriving path.")


# ----------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------
def main():
    st.set_page_config(page_title="Delay Spread Analysis", page_icon="📡", layout="wide")
    styles.inject_css()
    styles.hero("📡 Wireless Fading & Delay Spread Analysis System",
                "Mobile Communication _delay spread, RMS delay spread and coherence bandwidth")

    settings = render_sidebar()
    reset_table_if_needed(settings)
    render_input_section(settings)

    if "data" not in st.session_state:
        st.info("Press **Calculate** to see the results.")
        render_theory()
        return

    delays, powers_lin = st.session_state["data"]
    metrics = compute_delay_metrics(delays, powers_lin)
    analysis = analyse_channel(metrics, settings.bandwidth_khz)

    render_metrics(metrics)
    render_analysis(metrics, analysis, settings.bandwidth_khz)
    render_graphs(delays, powers_lin, metrics)
    render_download(metrics, analysis, settings.bandwidth_khz)
    render_theory()


if __name__ == "__main__":
    main()
