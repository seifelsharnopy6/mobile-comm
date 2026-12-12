"""
presets.py
Example multipath environments students can load and study.
Values are illustrative only: in the report, students must justify their own numbers.
Each preset is a list of (delay in us, relative power in dB).
"""

CUSTOM = "Custom (enter my own data)"
TEST = "Test data (verification)"

PRESETS = {
    TEST: [(0, 0), (1, -10), (2, -20), (5, -30)],
    "Urban street": [(0, 0), (0.5, -3), (1.2, -7), (2.5, -12), (4.0, -18), (6.0, -25)],
    "Indoor hallway": [(0, 0), (0.02, -4), (0.05, -8), (0.10, -12), (0.20, -18)],
    "Campus": [(0, 0), (0.3, -5), (0.9, -9), (1.8, -14), (3.0, -20)],
}

DESCRIPTIONS = {
    TEST: "Four paths used to check the program against a hand calculation.",
    "Urban street": "Direct path plus reflections from buildings on both sides.",
    "Indoor hallway": "Short delays from nearby walls, floor and ceiling.",
    "Campus": "Open area with a few distant building reflections.",
}
