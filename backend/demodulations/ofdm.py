import numpy as np
from _dsp_utils import add_awgn, digital_metrics, step_payload


def get_meta():
    return {
        "order": 9,
        "name": "OFDM",
        "full_name": "OFDM Receiver (CP Removal & FFT Subcarrier Demod)",
        "category": "Multi-Carrier",
        "description": "Receives time-domain OFDM symbols with AWGN, strips the Cyclic Prefix, runs FFT to recover orthogonal QPSK subcarriers, and slices the constellation.",
    }


def get_schema():
    return [
        {"name": "num_subcarriers", "type": "range", "min": 8, "max": 64, "step": 8, "default": 32, "label": "Subcarriers (N)"},
        {"name": "symbol_count", "type": "range", "min": 1, "max": 8, "step": 1, "default": 3, "label": "OFDM Symbols"},
        {"name": "cp_len", "type": "range", "min": 0, "max": 16, "step": 2, "default": 8, "label": "Cyclic Prefix Length"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 30, "step": 1, "default": 18, "label": "Channel SNR (dB)"},
    ]


def execute(params):
    n_sub = int(params.get("num_subcarriers", 32))
    num_syms = int(params.get("symbol_count", 3))
    cp_len = int(params.get("cp_len", 8))
    snr_db = float(params.get("snr_db", 18))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    tx_bits = rng.integers(0, 2, size=(num_syms, n_sub, 2))
    i_tx = (2.0 * tx_bits[:, :, 0] - 1.0) / np.sqrt(2.0)
    q_tx = (2.0 * tx_bits[:, :, 1] - 1.0) / np.sqrt(2.0)
    qpsk_syms = i_tx + 1j * q_tx

    tx_blocks = []
    for sym in qpsk_syms:
        ifft_sym = np.fft.ifft(sym)
        cp = ifft_sym[-cp_len:] if cp_len > 0 else np.array([], dtype=complex)
        tx_blocks.append(np.concatenate([cp, ifft_sym]))
    tx_time = np.concatenate(tx_blocks)
    rx_time = add_awgn(tx_time, snr_db, rng, is_complex=True)

    rx_no_cp_blocks = []
    fft_blocks = []
    for k in range(num_syms):
        start = k * (n_sub + cp_len) + cp_len
        body = rx_time[start : start + n_sub]
        rx_no_cp_blocks.append(body)
        fft_blocks.append(np.fft.fft(body))

    rx_no_cp = np.concatenate(rx_no_cp_blocks)
    fft_all = np.concatenate(fft_blocks)

    rx_i = (np.real(fft_all) >= 0.0).astype(int)
    rx_q = (np.imag(fft_all) >= 0.0).astype(int)
    rx_bits = np.column_stack([rx_i, rx_q]).reshape(-1)
    tx_bits_flat = tx_bits.reshape(-1)
    ser = float(np.mean((rx_i != tx_bits[:, :, 0].reshape(-1)) | (rx_q != tx_bits[:, :, 1].reshape(-1))))

    constellation = [{"I": round(float(np.real(c)), 4), "Q": round(float(np.imag(c)), 4)} for c in fft_all]

    t_full = np.arange(len(tx_time), dtype=float)
    t_nocp = np.arange(len(rx_no_cp), dtype=float)
    sub_idx = np.arange(len(fft_all), dtype=float)

    tx_i_flat = i_tx.reshape(-1)
    rec_i_flat = np.where(rx_i == 1, 1.0 / np.sqrt(2.0), -1.0 / np.sqrt(2.0))

    steps = [
        step_payload(
            1, "tx", "Transmitted OFDM Time Signal (IFFT + CP)", "IFFT + Cyclic Prefix",
            "x[n] = [CP | IFFT{X[k]}]",
            f"Maps {num_syms}×{n_sub} QPSK subcarriers via IFFT and prepends a {cp_len}-sample Cyclic Prefix per symbol.",
            t_full,
            [
                {"key": "tx_re", "name": "TX Real Re{x[n]}", "color": "#6366f1", "data": np.real(tx_time)},
                {"key": "tx_im", "name": "TX Imag Im{x[n]}", "color": "#14b8a6", "data": np.imag(tx_time)},
            ],
        ),
        step_payload(
            2, "channel", "Received OFDM Signal (After AWGN Channel)", "AWGN Channel",
            "y[n] = x[n] + w[n]",
            f"Complex AWGN at {snr_db:.0f} dB SNR perturbs the time-domain OFDM waveform.",
            t_full,
            [
                {"key": "rx_re", "name": "RX Real Re{y[n]}", "color": "#f59e0b", "data": np.real(rx_time)},
                {"key": "rx_im", "name": "RX Imag Im{y[n]}", "color": "#ec4899", "data": np.imag(rx_time)},
            ],
        ),
        step_payload(
            3, "cp_remove", "Cyclic Prefix Removal", "Strip CP",
            "y_body[n] = y[cp_len : cp_len + N]",
            f"Discards the {cp_len}-sample guard interval from each symbol, leaving {num_syms * n_sub} useful time samples for FFT.",
            t_nocp,
            [
                {"key": "nocp_re", "name": "CP-Stripped Real", "color": "#8b5cf6", "data": np.real(rx_no_cp)},
                {"key": "nocp_im", "name": "CP-Stripped Imag", "color": "#ec4899", "data": np.imag(rx_no_cp)},
            ],
        ),
        step_payload(
            4, "fft", "FFT Demodulation (Subcarrier Recovery)", "FFT + Constellation",
            "Ŷ[k] = FFT{ y_body[n] }",
            "Applying the N-point FFT converts time samples back into frequency-domain QPSK subcarriers across all symbols.",
            sub_idx,
            [
                {"key": "fft_re", "name": "Subcarrier Real Re{Ŷ[k]}", "color": "#8b5cf6", "data": np.real(fft_all)},
                {"key": "fft_im", "name": "Subcarrier Imag Im{Ŷ[k]}", "color": "#ec4899", "data": np.imag(fft_all)},
            ],
            reference_lines=[{"y": 0.0, "label": "Zero Axis", "color": "#94a3b8"}],
            constellation_data=constellation,
        ),
        step_payload(
            5, "decision", "Subcarrier QPSK Slicing (Recovered Data)", "QPSK Slicer",
            "Î[k] = sgn(Re{Ŷ[k]})/√2,  Q̂[k] = sgn(Im{Ŷ[k]})/√2",
            "Each recovered subcarrier is sliced to the nearest QPSK point and compared with original transmitted I-branch subcarriers.",
            sub_idx,
            [
                {"key": "rec_i", "name": "Recovered Subcarrier Î[k]", "color": "#10b981", "type": "step", "data": rec_i_flat},
                {"key": "orig_i", "name": "Original Subcarrier I[k]", "color": "#6366f1", "type": "step", "dashed": True, "data": tx_i_flat},
            ],
        ),
    ]
    return {"scheme": "ofdm", "category": "Multi-Carrier", "x_label": "Sample / Subcarrier Index", "metrics": digital_metrics(tx_bits_flat, rx_bits, snr_db, ser=ser), "steps": steps}
