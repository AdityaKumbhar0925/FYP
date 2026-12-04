# Newly Implemented Features

This document outlines the recent additions to the Digital Communication Channel Simulator project. These features were implemented to provide advanced, interactive visualizations that demonstrate a deep, hands-on understanding of digital communications.

## 1. Pulse Shaping and Eye Diagram Simulator
**Backend Script:** `backend/simulations/pulse_shaping_eye.py`
**Frontend Component:** `SignalVisualizer.jsx`

We built an end-to-end pulse shaping pipeline to explore Inter-Symbol Interference (ISI) and how to mitigate it using Nyquist filters.

### Key Capabilities:
*   **Raised Cosine Filter Design:** Computes the impulse response of a Raised Cosine filter. The user can interactively adjust the **Roll-off Factor ($\alpha$)** to see how excess bandwidth affects the pulse shape and sidelobe decay.
*   **Baseband Transmission:** Generates random $M$-ary PAM symbols (2-PAM or 4-PAM), upsamples them, and shapes them using convolution with the raised cosine filter.
*   **AWGN Channel Integration:** Adds Gaussian noise based on a user-defined SNR to simulate real-world channel conditions.
*   **Pulse Shape Visualization:** A dedicated chart displays the time-domain impulse response of the generated raised cosine filter, showing its zero-crossings at symbol intervals.
*   **Eye Diagram Generation:** The receiver waveform is sliced into overlapping segments (typically 2 symbols wide) and overlaid on a single plot. This creates the classic "Eye" pattern, allowing the user to visually inspect:
    *   **Eye Opening:** Margin over noise (vertical opening).
    *   **Jitter Sensitivity:** Zero-crossing spread (horizontal opening).
    *   **ISI Effects:** How changing the roll-off factor or filter span directly impacts the clarity of the eye.

## 2. Bit Error Rate (BER) Comparison Dashboard
**Backend Script:** `backend/simulations/ber_comparison.py`
**Frontend Component:** `SignalVisualizer.jsx`

We implemented a robust performance analysis tool that pits empirical Monte Carlo simulations against exact theoretical bounds (derived from Proakis) across a sweep of Signal-to-Noise Ratios ($E_b/N_0$).

### Key Capabilities:
*   **Monte Carlo Simulation Engine:** Transmits thousands of random bits, maps them to complex symbols, passes them through an AWGN channel, and performs maximum-likelihood/nearest-neighbor detection to count bit errors empirically.
*   **Theoretical Benchmarks:** Calculates the exact theoretical probability of error ($P_b$) using the $Q$-function/$\text{erfc}$ for each scheme.
*   **Supported Modulation Schemes:**
    *   **BPSK** (Binary Phase Shift Keying)
    *   **QPSK** (Quadrature Phase Shift Keying)
    *   **8-PSK** (8-ary Phase Shift Keying with Gray coding)
    *   **16-QAM** (16-ary Quadrature Amplitude Modulation with Gray coding)
    *   **DPSK** (Differentially Coherent BPSK)
    *   **NC-FSK** (Non-Coherent Binary Frequency Shift Keying)
*   **Logarithmic BER Visualization:** Uses Recharts to plot BER (y-axis, log scale) vs. SNR in dB (x-axis). 
    *   **Solid lines** represent the simulated Monte Carlo data.
    *   **Dashed lines** represent the theoretical bounds.
    *   Users can directly observe the "waterfall" curves and visually verify that the simulated performance tightly tracks the theoretical math as SNR increases.

## UI/UX Improvements
*   **Dynamic Component Rendering:** Upgraded `SignalVisualizer.jsx` to parse structured JSON responses and dynamically render the correct Recharts components based on the data provided (e.g., automatically rendering a logarithmic chart if `ber_curves` are present, or an overlaid line chart for `eye_diagram_data`).
*   **Anti-Lag Decimation:** Integrated decimation logic into the backend to keep the React frontend highly responsive when scrubbing sliders, even when simulating tens of thousands of bits.
