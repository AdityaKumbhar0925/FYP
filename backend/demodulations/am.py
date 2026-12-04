import numpy as np
from _dsp_utils import add_awgn, analog_metrics, step_payload, zero_phase_lpf


def get_meta():
    return {
        "order": 1,
        "name": "AM",
        "full_name": "Amplitude Modulation (Envelope Detector)",
        "category": "Analog",
        "description": "Recovers the baseband message by full-wave rectifying the received carrier, smoothing with a low-pass filter, and removing the DC carrier offset.",
    }


def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 10, "max": 80, "step": 1, "default": 25, "label": "Carrier Frequency (Hz)"},
        {"name": "message_freq", "type": "range", "min": 0.5, "max": 8, "step": 0.5, "default": 2, "label": "Message Frequency (Hz)"},
        {"name": "modulation_index", "type": "range", "min": 0.1, "max": 1.5, "step": 0.05, "default": 0.8, "label": "Modulation Index (μ)"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 40, "step": 1, "default": 20, "label": "Channel SNR (dB)"},
        {"name": "lpf_cutoff", "type": "range", "min": 1, "max": 20, "step": 0.5, "default": 5, "label": "LPF Cutoff (Hz)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    fc = float(params.get("carrier_freq", 25))
    fm = float(params.get("message_freq", 2))
    mu = float(params.get("modulation_index", 0.8))
    snr_db = float(params.get("snr_db", 20))
    lpf_fc = float(params.get("lpf_cutoff", 5))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1200.0, fc * 24.0)
    t = np.linspace(0.0, dur, int(round(fs * dur)), endpoint=False)
    m = np.cos(2 * np.pi * fm * t)
    tx = (1.0 + mu * m) * np.cos(2 * np.pi * fc * t)
    rx = add_awgn(tx, snr_db, rng)

    rectified = np.abs(rx)
    envelope = zero_phase_lpf(rectified, fs, lpf_fc) * (np.pi / 2.0)
    recovered = (envelope - np.mean(envelope)) / max(mu, 1e-6)

    overmod_note = " Note: μ > 1 causes envelope inversion (overmodulation distortion)." if mu > 1.0 else ""
    steps = [
        step_payload(
            1, "tx", "Transmitted AM Signal", "TX Modulated",
            "s(t) = [1 + μ·m(t)]·cos(2π f_c t)",
            "Carrier amplitude is modulated around 1.0 by the baseband cosine message m(t).",
            t,
            [
                {"key": "tx", "name": "AM Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "ref", "name": "Original Message m(t)", "color": "#14b8a6", "dashed": True, "data": m},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"Additive White Gaussian Noise at {snr_db:.0f} dB SNR corrupts the modulated RF waveform.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "rectifier", "Full-Wave Rectification", "Rectifier |r(t)|",
            "v(t) = |r(t)|",
            "Negative half-cycles are inverted so the upper envelope rides asymmetrically above zero alongside a 2f_c ripple.",
            t,
            [{"key": "rect", "name": "Rectified |r(t)|", "color": "#ec4899", "data": rectified}],
        ),
        step_payload(
            4, "lpf", "Low-Pass Filter (Envelope Extraction)", "LPF Envelope",
            "e(t) = (π/2)·LPF{|r(t)|} ≈ 1 + μ·m(t)",
            f"A zero-phase low-pass filter at {lpf_fc:.1f} Hz strips the high-frequency carrier ripple, leaving the DC-shifted envelope.{overmod_note}",
            t,
            [{"key": "env", "name": "Extracted Envelope", "color": "#8b5cf6", "data": envelope}],
            reference_lines=[{"y": 1.0, "label": "Carrier DC = 1", "color": "#94a3b8"}],
        ),
        step_payload(
            5, "recovered", "DC Blocking & Gain Normalization", "Recovered m̂(t)",
            "m̂(t) = [e(t) − DC] / μ",
            "Removing the DC carrier component and dividing by μ recovers the baseband message, overlaid with original m(t).",
            t,
            [
                {"key": "rec", "name": "Demodulated m̂(t)", "color": "#10b981", "data": recovered},
                {"key": "orig", "name": "Original m(t)", "color": "#6366f1", "dashed": True, "data": m},
            ],
        ),
    ]
    return {"scheme": "am", "category": "Analog", "x_label": "Time (s)", "metrics": analog_metrics(m, recovered, snr_db), "steps": steps}
