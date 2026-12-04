import numpy as np
from _dsp_utils import add_awgn, analog_metrics, step_payload, zero_phase_lpf


# OPTIONAL METADATA FOR DEMODULATION LAB UI
def get_meta():
    return {
        "order": 99,
        "name": "DSB-SC",
        "full_name": "DSB-SC Coherent Demodulation (Template)",
        "category": "Custom",
        "description": "Coherently demodulates Double-Sideband Suppressed Carrier by mixing with a synchronized carrier and low-pass filtering.",
    }


# REQUIRED FOR DYNAMIC PARAMETER SLIDERS
def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 10, "max": 80, "step": 1, "default": 25, "label": "Carrier Frequency (Hz)"},
        {"name": "message_freq", "type": "range", "min": 1, "max": 8, "step": 0.5, "default": 2, "label": "Message Frequency (Hz)"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 40, "step": 1, "default": 20, "label": "Channel SNR (dB)"},
        {"name": "lpf_cutoff", "type": "range", "min": 2, "max": 20, "step": 0.5, "default": 5, "label": "LPF Cutoff (Hz)"},
    ]


# REQUIRED FOR STEP-BY-STEP DEMODULATION EXECUTION
def execute(params):
    fc = float(params.get("carrier_freq", 25))
    fm = float(params.get("message_freq", 2))
    snr_db = float(params.get("snr_db", 20))
    lpf_fc = float(params.get("lpf_cutoff", 5))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1200.0, fc * 24.0)
    t = np.linspace(0.0, 1.0, int(fs), endpoint=False)
    m = np.cos(2 * np.pi * fm * t)

    tx = m * np.cos(2 * np.pi * fc * t)
    rx = add_awgn(tx, snr_db, rng)
    mixed = 2.0 * rx * np.cos(2 * np.pi * fc * t)
    recovered = zero_phase_lpf(mixed, fs, lpf_fc)

    steps = [
        step_payload(
            1, "tx", "Transmitted DSB-SC Signal", "TX Modulated",
            "s(t) = m(t)·cos(2π f_c t)",
            "Baseband message modulates a suppressed carrier.",
            t,
            [
                {"key": "tx", "name": "DSB-SC s(t)", "color": "#6366f1", "data": tx},
                {"key": "ref", "name": "Original m(t)", "color": "#14b8a6", "dashed": True, "data": m},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (AWGN)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"Channel noise at {snr_db:.0f} dB SNR is added.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "mixer", "Coherent Product Mixing", "Mixer × 2cos",
            "v(t) = 2·r(t)·cos(2π f_c t)",
            "Local oscillator mixing down-converts m(t) to DC plus a 2f_c harmonic.",
            t,
            [{"key": "mix", "name": "Mixed v(t)", "color": "#ec4899", "data": mixed}],
        ),
        step_payload(
            4, "recovered", "Low-Pass Filter (Recovered Output)", "LPF Output",
            "m̂(t) = LPF{ v(t) }",
            f"Low-pass filtering at {lpf_fc:.1f} Hz removes 2f_c and recovers m(t).",
            t,
            [
                {"key": "rec", "name": "Recovered m̂(t)", "color": "#10b981", "data": recovered},
                {"key": "orig", "name": "Original m(t)", "color": "#6366f1", "dashed": True, "data": m},
            ],
        ),
    ]

    return {
        "scheme": "dsb_sc",
        "category": "Custom",
        "x_label": "Time (s)",
        "metrics": analog_metrics(m, recovered, snr_db),
        "steps": steps,
    }
