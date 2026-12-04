import numpy as np
from _dsp_utils import add_awgn, analog_metrics, step_payload, zero_phase_lpf


def get_meta():
    return {
        "order": 3,
        "name": "PM",
        "full_name": "Phase Modulation (Coherent I/Q Phase Detector)",
        "category": "Analog",
        "description": "Down-converts the received signal into In-Phase and Quadrature components, extracts and unwraps instantaneous phase via arctan2, and smooths the result.",
    }


def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 15, "max": 80, "step": 1, "default": 25, "label": "Carrier Frequency (Hz)"},
        {"name": "message_freq", "type": "range", "min": 0.5, "max": 6, "step": 0.5, "default": 2, "label": "Message Frequency (Hz)"},
        {"name": "modulation_index", "type": "range", "min": 0.2, "max": 3.0, "step": 0.1, "default": 1.5, "label": "Phase Deviation kp (rad)"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 40, "step": 1, "default": 22, "label": "Channel SNR (dB)"},
        {"name": "lpf_cutoff", "type": "range", "min": 1, "max": 20, "step": 0.5, "default": 5, "label": "LPF Cutoff (Hz)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    fc = float(params.get("carrier_freq", 25))
    fm = float(params.get("message_freq", 2))
    kp = float(params.get("modulation_index", 1.5))
    snr_db = float(params.get("snr_db", 22))
    lpf_fc = float(params.get("lpf_cutoff", 5))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1500.0, fc * 24.0)
    t = np.linspace(0.0, dur, int(round(fs * dur)), endpoint=False)
    m = np.cos(2 * np.pi * fm * t)
    tx = np.cos(2 * np.pi * fc * t + kp * m)
    rx = add_awgn(tx, snr_db, rng)

    i_mix = 2.0 * rx * np.cos(2 * np.pi * fc * t)
    q_mix = -2.0 * rx * np.sin(2 * np.pi * fc * t)
    inter_cutoff = min(fc * 0.65, max(lpf_fc * 3.0, 12.0))
    i_bb = zero_phase_lpf(i_mix, fs, inter_cutoff)
    q_bb = zero_phase_lpf(q_mix, fs, inter_cutoff)

    raw_phase = np.unwrap(np.arctan2(q_bb, i_bb)) / max(kp, 1e-6)
    raw_phase = raw_phase - np.mean(raw_phase)
    recovered = zero_phase_lpf(raw_phase, fs, lpf_fc)
    recovered = recovered - np.mean(recovered)

    steps = [
        step_payload(
            1, "tx", "Transmitted PM Signal", "TX Modulated",
            "s(t) = cos(2π f_c t + k_p·m(t))",
            "Carrier phase shifts directly in proportion to the instantaneous amplitude of m(t).",
            t,
            [
                {"key": "tx", "name": "PM Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "ref", "name": "Original Message m(t)", "color": "#14b8a6", "dashed": True, "data": m},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"AWGN noise at {snr_db:.0f} dB SNR perturbs the zero-crossings and phase trajectory.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "iq_mix", "Coherent I/Q Down-Conversion", "I/Q Baseband",
            "I(t) = LPF{2r·cos},  Q(t) = LPF{-2r·sin}",
            "Mixing with orthogonal cos and sin carriers yields baseband cos(k_p m(t)) and sin(k_p m(t)) projections.",
            t,
            [
                {"key": "i_bb", "name": "In-Phase I(t)", "color": "#8b5cf6", "data": i_bb},
                {"key": "q_bb", "name": "Quadrature Q(t)", "color": "#ec4899", "data": q_bb},
            ],
        ),
        step_payload(
            4, "arctan", "Phase Extraction (atan2 + Unwrap)", "Phase Unwrap",
            "φ̂_raw(t) = unwrap(atan2(Q(t), I(t))) / k_p",
            "Four-quadrant arctangent and phase unwrapping reconstruct the phase angle before final baseband smoothing.",
            t,
            [{"key": "phase", "name": "Extracted Phase / k_p", "color": "#f43f5e", "data": raw_phase}],
        ),
        step_payload(
            5, "recovered", "Baseband LPF & DC Centering", "Recovered m̂(t)",
            "m̂(t) = LPF{ φ̂_raw(t) }",
            f"Final low-pass filtering at {lpf_fc:.1f} Hz removes residual phase jitter, recovering m(t).",
            t,
            [
                {"key": "rec", "name": "Demodulated m̂(t)", "color": "#10b981", "data": recovered},
                {"key": "orig", "name": "Original m(t)", "color": "#6366f1", "dashed": True, "data": m},
            ],
        ),
    ]
    return {"scheme": "pm", "category": "Analog", "x_label": "Time (s)", "metrics": analog_metrics(m, recovered, snr_db), "steps": steps}
