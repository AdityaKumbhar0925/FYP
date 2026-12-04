import numpy as np
from _dsp_utils import add_awgn, digital_metrics, step_payload, zero_phase_lpf


def get_meta():
    return {
        "order": 8,
        "name": "16-QAM",
        "full_name": "16-QAM (I/Q Demodulator & 4-Level Gray Slicer)",
        "category": "Digital",
        "description": "Down-converts 16-QAM to I/Q baseband, recovers the 16-point constellation after matched filtering, and slices across 4 amplitude levels per axis.",
    }


def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 15, "max": 80, "step": 1, "default": 28, "label": "Carrier Frequency (Hz)"},
        {"name": "symbol_rate", "type": "range", "min": 2, "max": 16, "step": 1, "default": 6, "label": "Symbol Rate (sps)"},
        {"name": "phase_offset_deg", "type": "range", "min": -30, "max": 30, "step": 2, "default": 0, "label": "LO Phase Offset (°)"},
        {"name": "snr_db", "type": "range", "min": 5, "max": 35, "step": 1, "default": 20, "label": "Channel SNR (dB)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    fc = float(params.get("carrier_freq", 28))
    sym_rate = float(params.get("symbol_rate", 6))
    phase_deg = float(params.get("phase_offset_deg", 0))
    snr_db = float(params.get("snr_db", 20))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1400.0, fc * 24.0)
    num_syms = max(4, int(round(dur * sym_rate)))
    sps = max(12, int(round(fs / sym_rate)))
    total = num_syms * sps
    t = np.arange(total) / fs

    gray_map = {(0, 0): -3.0, (0, 1): -1.0, (1, 1): 1.0, (1, 0): 3.0}
    inv_gray = {-3: (0, 0), -1: (0, 1), 1: (1, 1), 3: (1, 0)}
    norm = np.sqrt(10.0)

    tx_bits = rng.integers(0, 2, size=(num_syms, 4))
    i_levels = np.array([gray_map[tuple(b[:2])] for b in tx_bits])
    q_levels = np.array([gray_map[tuple(b[2:])] for b in tx_bits])
    i_syms = i_levels / norm
    q_syms = q_levels / norm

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

    levels = np.array([-3, -1, 1, 3], dtype=float)
    i_dec_idx = np.argmin(np.abs((i_hat * norm)[:, None] - levels[None, :]), axis=1)
    q_dec_idx = np.argmin(np.abs((q_hat * norm)[:, None] - levels[None, :]), axis=1)
    i_dec_lvl = levels[i_dec_idx].astype(int)
    q_dec_lvl = levels[q_dec_idx].astype(int)

    rx_bits_list = []
    for il, ql in zip(i_dec_lvl, q_dec_lvl):
        rx_bits_list.extend(inv_gray[int(il)])
        rx_bits_list.extend(inv_gray[int(ql)])
    rx_bits = np.array(rx_bits_list, dtype=int)
    tx_bits_flat = tx_bits.reshape(-1)
    ser = float(np.mean((i_dec_lvl != i_levels.astype(int)) | (q_dec_lvl != q_levels.astype(int))))

    i_rec_wave = np.repeat(i_dec_lvl / norm, sps)
    q_rec_wave = np.repeat(q_dec_lvl / norm, sps)

    thresh = round(2.0 / norm, 3)
    steps = [
        step_payload(
            1, "tx", "Transmitted 16-QAM Signal", "TX Modulated",
            "s(t) = I(t)cos(2π f_c t) − Q(t)sin(2π f_c t), I,Q ∈ {±1, ±3}/√10",
            f"Packs 4 Gray-coded bits per symbol into {num_syms} 16-QAM symbols with 4 amplitude levels on each axis.",
            t,
            [
                {"key": "tx", "name": "16-QAM Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "i_tx", "name": "Original I(t)", "color": "#14b8a6", "type": "step", "dashed": True, "data": i_tx_wave},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"Noise at {snr_db:.0f} dB SNR shrinks the margin between the tightly spaced 16-QAM amplitude levels.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "iq_mix", "Quadrature Mixing (I & Q Branches)", "I/Q Mixers",
            "I_mix = 2r·cos(ω_c t + Δφ),  Q_mix = −2r·sin(ω_c t + Δφ)",
            "Simultaneous cos and −sin mixing recovers raw I and Q waveforms plus 2f_c double-frequency terms.",
            t,
            [
                {"key": "i_mix", "name": "I Mixer Output", "color": "#8b5cf6", "data": i_mix},
                {"key": "q_mix", "name": "Q Mixer Output", "color": "#ec4899", "data": q_mix},
            ],
        ),
        step_payload(
            4, "lpf", "Matched LPF & 16-QAM Constellation", "LPF + Constellation",
            "I_LPF(t) = LPF{I_mix},  Q_LPF(t) = LPF{Q_mix}",
            "Filtering reveals the 4-level baseband signals and the 16-point constellation scatter against decision boundaries ±2/√10.",
            t,
            [
                {"key": "i_filt", "name": "Filtered I(t)", "color": "#8b5cf6", "data": i_filt},
                {"key": "q_filt", "name": "Filtered Q(t)", "color": "#ec4899", "data": q_filt},
            ],
            reference_lines=[
                {"y": thresh, "label": "+2/√10", "color": "#94a3b8"},
                {"y": 0.0, "label": "0", "color": "#94a3b8"},
                {"y": -thresh, "label": "-2/√10", "color": "#94a3b8"},
            ],
            constellation_data=constellation,
        ),
        step_payload(
            5, "decision", "4-Level Gray Slicer (Recovered I/Q)", "4-Level Slicer",
            "Î, Q̂ ← nearest of {−3, −1, +1, +3}/√10",
            "Each symbol is quantized to the nearest of the 4 constellation levels and demapped back to 4 Gray-coded bits.",
            t,
            [
                {"key": "i_rec", "name": "Recovered Î(t)", "color": "#10b981", "type": "step", "data": i_rec_wave},
                {"key": "i_orig", "name": "Original I(t)", "color": "#6366f1", "type": "step", "dashed": True, "data": i_tx_wave},
                {"key": "q_rec", "name": "Recovered Q̂(t)", "color": "#f43f5e", "type": "step", "data": q_rec_wave},
            ],
        ),
    ]
    return {"scheme": "qam16", "category": "Digital", "x_label": "Time (s)", "metrics": digital_metrics(tx_bits_flat, rx_bits, snr_db, ser=ser), "steps": steps}
