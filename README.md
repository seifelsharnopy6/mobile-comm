# Wireless Fading & Delay Spread Analysis System

Streamlit web app for the Mobile Communication project (Project 3, Lecture 6).
It calculates excess delay, mean excess delay, RMS delay spread and coherence
bandwidth from multipath data, then interprets the channel.

## Project structure
- `app.py` : the web interface (sidebar, input table, results, graphs, CSV download)
- `calculations.py` : Lecture 6 formulas, input validation and the channel interpretation
- `plots.py` : the three graphs (shared style)
- `presets.py` : example environments (test data, urban street, indoor hallway, campus)
- `styles.py` : CSS and card helpers
- `.streamlit/config.toml` : colour theme (light)
- `requirements.txt` : required libraries
- `mobile_comm_report.pdf` : the project report

## Requirements
- Python 3 (tested with Python 3.13)
- Libraries: streamlit (1.50 or newer), numpy, pandas, matplotlib
  (tested with Streamlit 1.50 and 1.68)

## Installation
```
pip install -r requirements.txt
```

## Run
Open a terminal **inside the project folder** (so the `.streamlit` theme is used), then:
```
streamlit run app.py
```
The app opens in your browser at http://localhost:8501.

## How to use
1. In the sidebar, pick an **environment** (or Custom and set the number of paths, 1 to 50),
   choose the **power unit** (dB relative or linear) and enter the **signal bandwidth** in kHz.
2. Edit the table: delay of each path in microseconds and its power.
3. Press **Calculate**.
4. Read the results dashboard, the channel analysis and the graphs
   (Power Delay Profile, path power vs delay, time dispersion). Download the results as CSV if needed.

Notes:
- Changing the signal bandwidth updates the analysis directly.
- Editing the table clears the results; press Calculate again.
- Changing the number of paths or the power unit keeps the values you typed
  (values are converted to the new unit). Choosing another environment loads its own data.
- Invalid input is rejected with a message: empty or invalid cells, negative delays,
  and powers that are zero or negative in linear units.

## Formulas used
- Excess delay = tau_latest - tau_earliest
- Mean excess delay = sum(P_i * tau_i) / sum(P_i)   (delays measured from the first arrival)
- RMS delay spread = sqrt( mean(tau^2) - mean(tau)^2 )
- Coherence bandwidth: Bc ~ 1/(5 tau_RMS) and Bc ~ 1/(50 tau_RMS)
- dB to linear: P = 10^(P_dB / 10)

## Interpretation rules
- Signal bandwidth > Bc (1/(5 tau_RMS)): frequency-selective fading.
  Bandwidth between the two Bc values: borderline (close to flat, mild frequency selectivity).
  Bandwidth at or below Bc (1/(50 tau_RMS)): flat fading.
- Symbol period Ts ~ 1/bandwidth. ISI risk: Ts/tau_RMS >= 10 low, 2 to 10 moderate, below 2 high.
- Recommended guard interval = 4 x tau_RMS. A conservative option is the maximum excess delay.

## Test data
The preset "Test data (verification)": delays 0, 1, 2, 5 us with powers 0, -10, -20, -30 dB give
excess delay 5 us, mean excess delay 0.113 us, RMS delay spread 0.369 us,
Bc 542.6 kHz and 54.3 kHz. At 200 kHz: borderline fading, low ISI risk, guard interval 1.474 us.

## Limitations
- Symbol period is approximated as 1/bandwidth.
- The Bc formulas are rules of thumb; the exact value depends on the channel model.
- The environment presets use illustrative data, not measurements.
