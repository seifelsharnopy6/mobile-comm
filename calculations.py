"""
calculations.py
Pure calculation logic (no Streamlit code here), based on Lecture 6.

Units used everywhere in this project:
    delays      -> microseconds (us)
    bandwidth   -> kilohertz (kHz)
    powers      -> linear units inside the functions (dB is converted first)
"""

from dataclasses import dataclass
import numpy as np

# ----------------------------------------------------------------------
# Settings you can tune
# ----------------------------------------------------------------------
GUARD_FACTOR = 4.0          # guard interval = GUARD_FACTOR x tau_RMS (rule of thumb: 2 to 4)
ISI_LOW_RATIO = 10.0        # Ts / tau_RMS >= 10  -> low ISI risk
ISI_MODERATE_RATIO = 2.0    # Ts / tau_RMS >= 2   -> moderate ISI risk, below -> high


# ----------------------------------------------------------------------
# Result containers
# ----------------------------------------------------------------------
@dataclass
class DelayMetrics:
    excess_delay_us: float
    mean_excess_delay_us: float
    rms_delay_spread_us: float
    bc_05_khz: float            # Bc ~ 1 / (5 tau_RMS)
    bc_09_khz: float            # Bc ~ 1 / (50 tau_RMS)


@dataclass
class ChannelAnalysis:
    fading_type: str            # "Flat", "Borderline" or "Frequency-Selective"
    fading_note: str
    symbol_period_us: float
    ts_to_rms_ratio: float
    isi_risk: str               # "None", "Low", "Moderate" or "High"
    guard_interval_us: float
    conservative_guard_us: float


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def db_to_linear(power_db):
    """Convert relative power in dB to linear scale."""
    return 10.0 ** (np.asarray(power_db, dtype=float) / 10.0)


def linear_to_db(power_lin):
    """Convert linear power to dB relative to the strongest path."""
    p = np.asarray(power_lin, dtype=float)
    return 10.0 * np.log10(p / p.max())


def validate_inputs(delays, powers_lin):
    """Return an error message (str) or None if the inputs are valid."""
    delays = np.asarray(delays, dtype=float)
    powers_lin = np.asarray(powers_lin, dtype=float)
    if len(delays) == 0:
        return "Add at least one path."
    if len(delays) != len(powers_lin):
        return "Delays and powers must have the same length."
    if not (np.isfinite(delays).all() and np.isfinite(powers_lin).all()):
        return "Please fill every delay and power cell with a valid number."
    if (delays < 0).any():
        return "Delays must be non-negative."
    if (powers_lin <= 0).any():
        return "Linear powers must be greater than zero."
    return None


# ----------------------------------------------------------------------
# Lecture 6 formulas
# ----------------------------------------------------------------------
def compute_delay_metrics(delays_us, powers_lin) -> DelayMetrics:
    """
    excess delay       = tau_latest - tau_earliest
    mean excess delay  = sum(P_i * tau_i) / sum(P_i)      (tau measured from first arrival)
    RMS delay spread   = sqrt( mean(tau^2) - mean(tau)^2 )
    Bc                 ~ 1 / (5 tau_RMS)   and   1 / (50 tau_RMS)
    """
    tau = np.asarray(delays_us, dtype=float)
    p = np.asarray(powers_lin, dtype=float)
    p = p / p.max()                 # only power ratios matter; avoids overflow with huge values

    tau_rel = tau - tau.min()
    excess = tau.max() - tau.min()
    mean_delay = np.sum(p * tau_rel) / p.sum()
    mean_square = np.sum(p * tau_rel ** 2) / p.sum()
    rms = float(np.sqrt(max(mean_square - mean_delay ** 2, 0.0)))

    if rms > 0:
        bc_05 = 1e3 / (5.0 * rms)       # 1/us = MHz, x1000 -> kHz
        bc_09 = 1e3 / (50.0 * rms)
    else:
        bc_05 = bc_09 = float("inf")

    return DelayMetrics(float(excess), float(mean_delay), rms, float(bc_05), float(bc_09))


def analyse_channel(metrics: DelayMetrics, signal_bw_khz: float) -> ChannelAnalysis:
    """Interpret the metrics for a given signal bandwidth."""
    rms = metrics.rms_delay_spread_us
    symbol_period = 1e3 / signal_bw_khz          # Ts ~ 1 / B  (us)

    # Flat or frequency-selective
    if signal_bw_khz > metrics.bc_05_khz:
        fading, note = "Frequency-Selective", "Signal bandwidth is larger than Bc (1/5τRMS)."
    elif signal_bw_khz > metrics.bc_09_khz:
        fading, note = "Borderline", ("Below Bc (1/5τRMS), so close to flat, but above the strict "
                                      "Bc (1/50τRMS): mild frequency selectivity.")
    else:
        fading, note = "Flat", "Signal bandwidth is smaller than Bc (1/50τRMS)."

    # ISI risk
    if rms == 0:
        isi, ratio = "None", float("inf")
    else:
        ratio = symbol_period / rms
        if ratio >= ISI_LOW_RATIO:
            isi = "Low"
        elif ratio >= ISI_MODERATE_RATIO:
            isi = "Moderate"
        else:
            isi = "High"

    return ChannelAnalysis(
        fading_type=fading,
        fading_note=note,
        symbol_period_us=symbol_period,
        ts_to_rms_ratio=ratio,
        isi_risk=isi,
        guard_interval_us=GUARD_FACTOR * rms,
        conservative_guard_us=metrics.excess_delay_us,
    )
