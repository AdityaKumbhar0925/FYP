import numpy as np
from _dsp_utils import add_awgn, digital_metrics, step_payload, zero_phase_lpf


def get_meta():
    return {
        "order": 6,
        "name": "FSK",
        "full_name": "Binary FSK (Dual-Branch Quadrature Correlator)",
        "category": "Digital",
        "description": "Correlates the received waveform simultaneously against Mark (f₁) and Space (f₀) quadrature branches, then compares branch envelopes to recover each bit.",
    }


def get_schema():
    return [
        {"name": "freq_0", "type": "range", "min": 5, "max": 50, "step": 1, "default": 12, "label": "Space Freq f₀ (Hz)"},
        {"name": "freq_1", "type": "range", "min": 5, "max": 80, "step": 1, "default": 32, "label": "Mark Freq f₁ (Hz)"},
        {"name": "bit_rate", "type": "range", "min": 2, "max": 16, "step": 1, "default": 5, "label": "Bit Rate (bps)"},
        {"name": "snr_db", "type": "range", "min": -5, "max": 30, "step": 1, "default": 12, "label": "Channel SNR (dB)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    f0 = float(params.get("freq_0", 12))
    f1 = float(params.get("freq_1", 32))
    bit_rate = float(params.get("bit_rate", 5))
    snr_db = float(params.get("snr_db", 12))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1200.0, max(f0, f1) * 24.0)
    num_bits = max(2, int(round(dur * bit_rate)))
    sps = max(12, int(round(fs / bit_rate)))
    total = num_bits * sps
    t = np.arange(total) / fs

    bits = rng.integers(0, 2, size=num_bits)
    msg_wave = np.repeat(bits.astype(float), sps)
    tx = np.where(msg_wave == 1.0, np.cos(2 * np.pi * f1 * t), np.cos(2 * np.pi * f0 * t))
    rx = add_awgn(tx, snr_db, rng)

    df = abs(f1 - f0)
    branch_lpf = max(1.5 * bit_rate, min(0.55 * df, 3.0 * bit_rate)) if df > 1.0 else 2.0 * bit_rate

    i1 = zero_phase_lpf(2.0 * rx * np.cos(2 * np.pi * f1 * t), fs, branch_lpf)
    q1 = zero_phase_lpf(-2.0 * rx * np.sin(2 * np.pi * f1 * t), fs, branch_lpf)
    e1 = np.sqrt(i1 ** 2 + q1 ** 2)

    i0 = zero_phase_lpf(2.0 * rx * np.cos(2 * np.pi * f0 * t), fs, branch_lpf)
    q0 = zero_phase_lpf(-2.0 * rx * np.sin(2 * np.pi * f0 * t), fs, branch_lpf)
    e0 = np.sqrt(i0 ** 2 + q0 ** 2)

    diff = e1 - e0
    bit_scores = diff.reshape(num_bits, sps).mean(axis=1)
    rx_bits = (bit_scores > 0.0).astype(int)
    rec_wave = np.repeat(rx_bits.astype(float), sps)

    steps = [
        step_payload(
            1, "tx", "Transmitted Binary FSK Signal", "TX Modulated",
            "s(t) = cos(2π f₁ t) if b=1 else cos(2π f₀ t)",
            f"Carrier switches between Space f₀={f0:.0f} Hz (bit 0) and Mark f₁={f1:.0f} Hz (bit 1).",
            t,
            [
                {"key": "tx", "name": "FSK Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "ref", "name": "Original Bits b(t)", "color": "#14b8a6", "type": "step", "dashed": True, "data": msg_wave},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"AWGN at {snr_db:.0f} dB SNR adds broadband energy across both f₀ and f₁ frequencies.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "branches", "Dual Quadrature Correlator Branches", "f₁ & f₀ Envelopes",
            "E_k(t) = √( I_k(t)² + Q_k(t)² ),  k ∈ {0, 1}",
            "Two parallel quadrature matched-filter branches measure instantaneous signal energy at f₁ and f₀.",
            t,
            [
                {"key": "e1", "name": f"Mark Branch (f₁={f1:.0f} Hz)", "color": "#10b981", "data": e1},
                {"key": "e0", "name": f"Space Branch (f₀={f0:.0f} Hz)", "color": "#f43f5e", "data": e0},
            ],
        ),
        step_payload(
            4, "comparator", "Differential Envelope Metric (E₁ − E₀)", "Comparator E₁−E₀",
            "D(t) = E₁(t) − E₀(t)",
            "Subtracting the Space branch from the Mark branch yields a positive metric for bit '1' and negative for bit '0'.",
            t,
            [{"key": "diff", "name": "Differential Metric (E₁ − E₀)", "color": "#8b5cf6", "data": diff}],
            reference_lines=[{"y": 0.0, "label": "Decision Threshold = 0", "color": "#f43f5e"}],
        ),
        step_payload(
            5, "decision", "Threshold Decision & Recovered Bits", "Bit Decision",
            "b̂[k] = 1 if mean_bit(E₁ − E₀) > 0 else 0",
            "Sampling the differential metric over each bit slot recovers the transmitted binary sequence.",
            t,
            [
                {"key": "rec", "name": "Recovered Bits b̂(t)", "color": "#10b981", "type": "step", "data": rec_wave},
                {"key": "orig", "name": "Original Bits b(t)", "color": "#6366f1", "type": "step", "dashed": True, "data": msg_wave},
            ],
        ),
    ]
    return {"scheme": "fsk", "category": "Digital", "x_label": "Time (s)", "metrics": digital_metrics(bits, rx_bits, snr_db), "steps": steps}
