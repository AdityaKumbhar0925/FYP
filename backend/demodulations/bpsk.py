import numpy as np
from _dsp_utils import add_awgn, digital_metrics, step_payload, zero_phase_lpf


def get_meta():
    return {
        "order": 5,
        "name": "BPSK",
        "full_name": "Binary Phase Shift Keying (Coherent Product Detector)",
        "category": "Digital",
        "description": "Mixes the received BPSK signal with a local oscillator (including optional phase offset), applies matched filtering, and decides bits using a zero threshold.",
    }


def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 10, "max": 80, "step": 1, "default": 24, "label": "Carrier Frequency (Hz)"},
        {"name": "bit_rate", "type": "range", "min": 2, "max": 20, "step": 1, "default": 6, "label": "Bit Rate (bps)"},
        {"name": "phase_offset_deg", "type": "range", "min": -90, "max": 90, "step": 5, "default": 0, "label": "LO Phase Offset (°)"},
        {"name": "snr_db", "type": "range", "min": -5, "max": 25, "step": 1, "default": 10, "label": "Channel SNR (dB)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    fc = float(params.get("carrier_freq", 24))
    bit_rate = float(params.get("bit_rate", 6))
    phase_deg = float(params.get("phase_offset_deg", 0))
    snr_db = float(params.get("snr_db", 10))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1200.0, fc * 24.0)
    num_bits = max(2, int(round(dur * bit_rate)))
    sps = max(12, int(round(fs / bit_rate)))
    total = num_bits * sps
    t = np.arange(total) / fs

    bits = rng.integers(0, 2, size=num_bits)
    polar = 2.0 * bits - 1.0
    polar_wave = np.repeat(polar, sps)
    tx = polar_wave * np.cos(2 * np.pi * fc * t)
    rx = add_awgn(tx, snr_db, rng)

    phi = np.deg2rad(phase_deg)
    mixed_i = 2.0 * rx * np.cos(2 * np.pi * fc * t + phi)
    mixed_q = -2.0 * rx * np.sin(2 * np.pi * fc * t + phi)

    lpf_cutoff = min(fc * 0.65, max(2.2 * bit_rate, 5.0))
    baseband = zero_phase_lpf(mixed_i, fs, lpf_cutoff)

    sym_i = mixed_i.reshape(num_bits, sps).mean(axis=1)
    sym_q = mixed_q.reshape(num_bits, sps).mean(axis=1)
    constellation = [{"I": round(float(i_v), 4), "Q": round(float(q_v), 4)} for i_v, q_v in zip(sym_i, sym_q)]

    rx_polar = np.where(sym_i >= 0.0, 1.0, -1.0)
    rx_bits = (rx_polar > 0).astype(int)
    rec_wave = np.repeat(rx_polar, sps)

    steps = [
        step_payload(
            1, "tx", "Transmitted BPSK Signal", "TX Modulated",
            "s(t) = d(t)·cos(2π f_c t), d(t) ∈ {-1, +1}",
            f"Polar NRZ data ({num_bits} bits) flips carrier phase between 0° (+1) and 180° (−1).",
            t,
            [
                {"key": "tx", "name": "BPSK Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "ref", "name": "Polar Data d(t)", "color": "#14b8a6", "type": "step", "dashed": True, "data": polar_wave},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"AWGN at {snr_db:.0f} dB SNR adds noise to the phase-modulated carrier.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "mixer", "Coherent Product Detector (LO Mix)", "Multiplier × 2cos",
            f"v(t) = 2·r(t)·cos(2π f_c t + {phase_deg:.0f}°)",
            "Carrier multiplication generates baseband ±cos(Δφ) polar pulses plus a 2f_c harmonic. Notice attenuation if Δφ ≠ 0°.",
            t,
            [{"key": "mix", "name": "Mixer Output v(t)", "color": "#ec4899", "data": mixed_i}],
        ),
        step_payload(
            4, "lpf", "Matched Low-Pass Filter & Constellation", "Matched LPF",
            "y(t) = LPF{ v(t) } ≈ d(t)·cos(Δφ)",
            "Removing the 2f_c term reveals clean polar transitions around zero, while symbol samples form the BPSK constellation.",
            t,
            [{"key": "bb", "name": "Filtered Baseband", "color": "#8b5cf6", "data": baseband}],
            reference_lines=[{"y": 0.0, "label": "Zero Threshold", "color": "#f43f5e"}],
            constellation_data=constellation,
        ),
        step_payload(
            5, "decision", "Zero-Crossing Slicer (Recovered Data)", "Bit Decision",
            "d̂[k] = sgn( ∫ r(t)cos(ω_c t + Δφ) dt )",
            "Integrating over each bit interval and comparing against 0 recovers the polar bitstream.",
            t,
            [
                {"key": "rec", "name": "Recovered d̂(t)", "color": "#10b981", "type": "step", "data": rec_wave},
                {"key": "orig", "name": "Original d(t)", "color": "#6366f1", "type": "step", "dashed": True, "data": polar_wave},
            ],
        ),
    ]
    return {"scheme": "bpsk", "category": "Digital", "x_label": "Time (s)", "metrics": digital_metrics(bits, rx_bits, snr_db), "steps": steps}
