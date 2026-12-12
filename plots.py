"""
plots.py
Matplotlib figures used by the app. Each function returns a figure.
All three graphs share one clean style, set in _new_figure() and _style().
"""

import numpy as np
import matplotlib.pyplot as plt

# One blue for the data, one orange for comparison, grays for text and grid lines
BLUE, ORANGE = "#257DE0", "#F47230"
TEXT, MUTED, GRID = "#191919", "#666666", "#E5E5E5"
MAX_LABELS = 10          # write a value next to each path only when there are few paths


def _new_figure():
    """Create an empty figure with a white background, sharp on any screen."""
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    fig.patch.set_facecolor("white")
    return fig, ax


def _style(ax, title, xlabel, ylabel):
    """Shared look: left-aligned title, gray labels, light horizontal grid only."""
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=TEXT, pad=10)
    ax.set_xlabel(xlabel, color=MUTED)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(True, axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)                       # grid behind the data
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#BDBDBD")


def _pad_x(ax, t, width=0.0):
    """Leave some space left and right of the first and last path (works for one path too)."""
    span = t.max() - t.min()
    pad = 0.08 * span if span > 0 else 0.5         # one path only -> show ±0.5 µs around it
    pad = max(pad, width)
    ax.set_xlim(t.min() - pad, t.max() + pad)


def plot_pdp(delays_us, power_db_rel, mean_delay_us=None, rms_us=None):
    """Power Delay Profile with the mean excess delay and the ±RMS delay spread band."""
    order = np.argsort(delays_us)
    t = np.asarray(delays_us)[order]
    p = np.asarray(power_db_rel)[order]
    floor = min(p.min() - 5, -5)

    fig, ax = _new_figure()
    if mean_delay_us is not None:
        mean_t = t.min() + mean_delay_us             # mean excess delay is measured from the first path
        if rms_us:
            ax.axvspan(mean_t - rms_us, mean_t + rms_us, color=BLUE, alpha=0.10, linewidth=0,
                       label=f"± RMS delay spread ({rms_us:.3f} µs)")
        ax.axvline(mean_t, color=TEXT, linewidth=1.2, linestyle="--",
                   label=f"Mean excess delay ({mean_delay_us:.3f} µs)")
    ax.vlines(t, floor, p, colors=BLUE, linewidth=2)
    ax.plot(t, p, "o", color=BLUE, markersize=7, markeredgecolor="white", markeredgewidth=1.5, zorder=3)
    if len(t) <= MAX_LABELS:
        for x, y in zip(t, p):
            ax.annotate(f"{y:.3g}", (x, y), textcoords="offset points", xytext=(5, 3),
                        ha="left", fontsize=8, color=MUTED)

    ax.set_ylim(floor, max(p.max() + 5, 5))
    _pad_x(ax, t)
    if mean_delay_us is not None:
        ax.legend(frameon=False, fontsize=9, loc="upper right")
    _style(ax, "Power Delay Profile (PDP)", "Delay (µs)", "Relative power (dB)")
    fig.tight_layout()
    return fig


def plot_power_bars(delays_us, powers_lin):
    """Bar chart: each path's share of the total received power."""
    order = np.argsort(delays_us)
    t = np.asarray(delays_us)[order]
    p = np.asarray(powers_lin)[order]
    share = 100 * p / p.sum()                        # percent of total power
    span = (t.max() - t.min()) or 1.0
    width = span / max(3 * len(t), 10)               # thin bars, never wider than 1/10 of the axis

    fig, ax = _new_figure()
    ax.bar(t, share, width=width, color=BLUE)
    if len(t) <= MAX_LABELS:
        for x, v in zip(t, share):
            ax.annotate(f"{v:.1f}%", (x, v), textcoords="offset points", xytext=(0, 4),
                        ha="center", fontsize=8, color=MUTED)

    ax.set_ylim(0, share.max() * 1.15)
    _pad_x(ax, t, width)
    _style(ax, "Path power vs delay", "Delay (µs)", "Share of total power (%)")
    fig.tight_layout()
    return fig


def plot_dispersion(delays_us, powers_lin, rms_us):
    """Transmitted pulse versus received signal (sum of delayed, weighted copies)."""
    tau = np.asarray(delays_us, dtype=float)
    tau = tau - tau.min()
    amp = np.sqrt(np.asarray(powers_lin, dtype=float) / np.max(powers_lin))
    pulse_w = max(tau.max() * 0.35, rms_us * 2, 0.5)
    t = np.linspace(-0.5 * pulse_w, tau.max() + 1.5 * pulse_w, 1500)

    def pulse(x):
        return ((x >= 0) & (x < pulse_w)).astype(float)

    tx = pulse(t)
    rx = sum(a * pulse(t - d) for a, d in zip(amp, tau))
    rx = rx / max(rx.max(), 1e-12)                   # normalise so both curves peak at 1

    fig, ax = _new_figure()
    ax.fill_between(t, rx, color=ORANGE, alpha=0.10, linewidth=0)
    ax.plot(t, tx, color=BLUE, linewidth=2, label="Transmitted pulse")
    ax.plot(t, rx, color=ORANGE, linewidth=2, label="Received signal (normalised)")
    ax.set_ylim(0, 1.15)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    _style(ax, "Time dispersion: transmitted vs received pulse", "Time (µs)", "Amplitude")
    fig.tight_layout()
    return fig
