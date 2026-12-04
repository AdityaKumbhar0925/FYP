import numpy as np
from _dsp_utils import add_awgn, digital_metrics, step_payload, zero_phase_lpf


def get_meta():
    return {
        "order": 7,
        "name": "QPSK",
        "full_name": "Quadrature PSK (I/Q Receiver & Constellation Slicer)",
        "category": "Digital",
        "description": "Separates orthogonal In-Phase and Quadrature channels via cos/sin mixing, filters out 2fc components, samples the constellation, and slices each quadrant.",
    }


def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 12, "max": 80, "step": 1, "default": 25, "label": "Carrier Frequency (Hz)"},
        {"name": "symbol_rate", "type": "range", "min": 2, "max": 16, "step": 1, "default": 6, "label": "Symbol Rate (sps)"},
        {"name": "phase_offset_deg", "type": "range", "min": -45, "max": 45, "step": 5, "default": 0, "label": "LO Phase Offset (°)"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 30, "step": 1, "default": 14, "label": "Channel SNR (dB)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    fc = float(params.get("carrier_freq", 25))
    sym_rate = float(params.get("symbol_rate", 6))
    phase_deg = float(params.get("phase_offset_deg", 0))
    snr_db = float(params.get("snr_db", 14))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1400.0, fc * 24.0)
    num_syms = max(2, int(round(dur * sym_rate)))
    sps = max(12, int(round(fs / sym_rate)))
    total = num_syms * sps
    t = np.arange(total) / fs

    tx_bits = rng.integers(0, 2, size=(num_syms, 2))
    i_syms = (2.0 * tx_bits[:, 0] - 1.0) / np.sqrt(2.0)
    q_syms = (2.0 * tx_bits[:, 1] - 1.0) / np.sqrt(2.0)

    i_tx_wave = np.repeat(i_syms, sps)
    q_tx_wave = np.repeat(q_syms, sps)
    tx = i_tx_wave * np.cos(2 * np.pi * fc * t) - q_tx_wave * np.sin(2 * np.pi * fc * t)
    rx = add_awgn(tx, snr_db, rng)

    phi = np.deg2rad(phase_deg)
    i_mix = 2.0 * rx * np.cos(2 * np.pi * fc * t + phi)
    q_mix = -2.0 * rx * np.sin(2 * np.pi * fc * t + phi)

    lpf_cutoff = min(fc * 0.65, max(2.2 * sym_rate, 5.0))
    i_filt = zero_phase_lpf(i_mix, fs, lpf_cutoff)
    q_filt = zero_phase_lpf(q_mix, fs, lpf_cutoff)

    i_hat = i_mix.reshape(num_syms, sps).mean(axis=1)
    q_hat = q_mix.reshape(num_syms, sps).mean(axis=1)
    constellation = [{"I": round(float(iv), 4), "Q": round(float(qv), 4)} for iv, qv in zip(i_hat, q_hat)]

    rx_bits_i = (i_hat >= 0.0).astype(int)
    rx_bits_q = (q_hat >= 0.0).astype(int)
    rx_bits = np.column_stack([rx_bits_i, rx_bits_q]).reshape(-1)
    tx_bits_flat = tx_bits.reshape(-1)

    i_rec_syms = np.where(rx_bits_i == 1, 1.0 / np.sqrt(2.0), -1.0 / np.sqrt(2.0))
    q_rec_syms = np.where(rx_bits_q == 1, 1.0 / np.sqrt(2.0), -1.0 / np.sqrt(2.0))
    ser = float(np.mean((rx_bits_i != tx_bits[:, 0]) | (rx_bits_q != tx_bits[:, 1])))

    i_rec_wave = np.repeat(i_rec_syms, sps)
    q_rec_wave = np.repeat(q_rec_syms, sps)

    steps = [
        step_payload(
            1, "tx", "Transmitted QPSK Signal & I/Q Baseband", "TX Modulated",
            "s(t) = I(t)cos(2π f_c t) − Q(t)sin(2π f_c t)",
            f"Encodes {num_syms} symbols (2 bits/symbol) onto orthogonal In-Phase and Quadrature carriers.",
            t,
            [
                {"key": "tx", "name": "QPSK Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "i_tx", "name": "Original I(t)", "color": "#14b8a6", "type": "step", "dashed": True, "data": i_tx_wave},
                {"key": "q_tx", "name": "Original Q(t)", "color": "#f43f5e", "type": "step", "dashed": True, "data": q_tx_wave},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"Channel noise at {snr_db:.0f} dB SNR adds amplitude and phase spread to each QPSK symbol.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "iq_mix", "Quadrature Mixing (I & Q Branches)", "I/Q Mixers",
            "I_mix = 2r·cos(ω_c t + Δφ),  Q_mix = −2r·sin(ω_c t + Δφ)",
            "Separate cos and −sin mixers split the signal into I and Q streams, accompanied by 2f_c sum components.",
            t,
            [
                {"key": "i_mix", "name": "I Mixer Output", "color": "#8b5cf6", "data": i_mix},
                {"key": "q_mix", "name": "Q Mixer Output", "color": "#ec4899", "data": q_mix},
            ],
        ),
        step_payload(
            4, "lpf", "Matched LPF & Received Constellation", "LPF + Sample",
            "I_LPF(t) = LPF{I_mix},  Q_LPF(t) = LPF{Q_mix}",
            "Low-pass filtering eliminates 2f_c terms, yielding noisy baseband I/Q waveforms and the 4-quadrant constellation below.",
            t,
            [
                {"key": "i_filt", "name": "Filtered I(t)", "color": "#8b5cf6", "data": i_filt},
                {"key": "q_filt", "name": "Filtered Q(t)", "color": "#ec4899", "data": q_filt},
            ],
            reference_lines=[{"y": 0.0, "label": "I/Q Axis = 0", "color": "#94a3b8"}],
            constellation_data=constellation,
        ),
        step_payload(
            5, "decision", "Quadrant Symbol Slicer (Recovered I/Q)", "Symbol Slicer",
            "Î = sgn(I_sample)/√2,  Q̂ = sgn(Q_sample)/√2",
            "Nearest-quadrant decisions recover discrete I and Q levels, overlaid against original transmitted I/Q.",
            t,
            [
                {"key": "i_rec", "name": "Recovered Î(t)", "color": "#10b981", "type": "step", "data": i_rec_wave},
                {"key": "q_rec", "name": "Recovered Q̂(t)", "color": "#f43f5e", "type": "step", "data": q_rec_wave},
                {"key": "i_orig", "name": "Original I(t)", "color": "#6366f1", "type": "step", "dashed": True, "data": i_tx_wave},
            ],
        ),
    ]
    return {"scheme": "qpsk", "category": "Digital", "x_label": "Time (s)", "metrics": digital_metrics(tx_bits_flat, rx_bits, snr_db, ser=ser), "steps": steps}
