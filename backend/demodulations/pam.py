
import numpy as np


def get_meta():
    return {
        "order": 50,
        "name": "PAM",
        "full_name": "M-PAM Coherent Baseband Demodulation",
        "category": "Digital",
        "description": "Demonstrates M-ary Pulse Amplitude Modulation transmission through an AWGN channel and recovery using matched filtering, symbol sampling, threshold detection, and binary decoding."
    }


def get_schema():
    return [
        {
            "name": "pam_order",
            "type": "range",
            "min": 2,
            "max": 16,
            "step": 2,
            "default": 4,
            "label": "PAM Levels (M)"
        },
        {
            "name": "snr_db",
            "type": "range",
            "min": 0,
            "max": 30,
            "step": 1,
            "default": 15,
            "label": "SNR (dB)"
        },
        {
            "name": "symbol_rate",
            "type": "range",
            "min": 1,
            "max": 10,
            "step": 1,
            "default": 2,
            "label": "Symbol Rate (Hz)"
        },
        {
            "name": "samples_per_symbol",
            "type": "range",
            "min": 10,
            "max": 100,
            "step": 10,
            "default": 40,
            "label": "Samples Per Symbol"
        },
        {
            "name": "num_symbols",
            "type": "range",
            "min": 20,
            "max": 200,
            "step": 10,
            "default": 100,
            "label": "Number of Symbols"
        },
        {
            "name": "amplitude",
            "type": "range",
            "min": 1,
            "max": 5,
            "step": 0.5,
            "default": 2,
            "label": "Signal Amplitude"
        },
        {
            "name": "seed",
            "type": "range",
            "min": 1,
            "max": 1000,
            "step": 1,
            "default": 42,
            "label": "Random Seed"
        }
    ]


def _decimate(x, y, limit=380):
    stride = max(1, int(np.ceil(len(x) / limit)))
    return x[::stride].astype(float).tolist(), y[::stride].astype(float).tolist()


def _filter_rc(signal, cutoff, fs, beta=0.25):
    """
    Self-contained reflection-padded FFT raised-cosine
    zero-phase low-pass filter.
    """
    n = len(signal)
    pad = min(n - 1, max(32, n // 2))

    padded = np.pad(signal, (pad, pad), mode="reflect")
    frequencies = np.fft.rfftfreq(len(padded), d=1.0 / fs)

    transition = max(beta * cutoff, 1e-9)
    response = np.zeros_like(frequencies)

    response[frequencies <= cutoff] = 1.0

    transition_mask = (
        (frequencies > cutoff) &
        (frequencies < cutoff + transition)
    )

    response[transition_mask] = 0.5 * (
        1.0 + np.cos(
            np.pi *
            (frequencies[transition_mask] - cutoff) /
            transition
        )
    )

    filtered = np.fft.irfft(
        np.fft.rfft(padded) * response,
        n=len(padded)
    )

    return filtered[pad:pad + n]


def execute(params):
    M = int(params.get("pam_order", 4))
    snr_db = float(params.get("snr_db", 15))
    symbol_rate = float(params.get("symbol_rate", 2))
    sps = int(params.get("samples_per_symbol", 40))
    num_symbols = int(params.get("num_symbols", 100))
    amplitude = float(params.get("amplitude", 2))

    rng = np.random.default_rng(int(params.get("seed", 42)))

    M = max(2, min(16, M))
    sps = max(10, sps)
    num_symbols = max(2, num_symbols)
    symbol_rate = max(0.1, symbol_rate)
    amplitude = max(0.1, amplitude)

    bits_per_symbol = int(np.ceil(np.log2(M)))

    # PAM supports power-of-two modulation orders.
    # Round to the nearest lower power of two.
    bits_per_symbol = max(1, bits_per_symbol)
    M = 2 ** bits_per_symbol

    fs = symbol_rate * sps
    ts = 1.0 / symbol_rate

    # --------------------------------------------------
    # 1. TRANSMITTER: Binary data generation
    # --------------------------------------------------

    bits = rng.integers(
        0, 2,
        num_symbols * bits_per_symbol
    )

    bit_matrix = bits.reshape(num_symbols, bits_per_symbol)

    weights = 2 ** np.arange(
        bits_per_symbol - 1, -1, -1
    )

    symbol_indices = bit_matrix @ weights

    # --------------------------------------------------
    # 2. PAM MODULATION
    # --------------------------------------------------

    levels = (
        np.arange(M) * 2 - (M - 1)
    ) * amplitude / (M - 1)

    tx_symbols = levels[symbol_indices]

    tx_signal = np.repeat(tx_symbols, sps)

    time = np.arange(len(tx_signal)) / fs

    # --------------------------------------------------
    # 3. AWGN CHANNEL
    # --------------------------------------------------

    signal_power = np.mean(tx_signal ** 2)

    noise_power = signal_power / (
        10 ** (snr_db / 10)
    )

    noise = rng.normal(
        0,
        np.sqrt(noise_power),
        len(tx_signal)
    )

    received = tx_signal + noise

    # --------------------------------------------------
    # 4. MATCHED FILTER
    # --------------------------------------------------

    # Rectangular pulse matched filter:
    # Integrate each symbol interval and normalize.

    matched_filter = np.ones(sps) / sps

    filtered_full = np.convolve(
        received,
        matched_filter,
        mode="full"
    )

    filtered = filtered_full[sps - 1: sps - 1 + len(received)]

    # --------------------------------------------------
    # 5. SYMBOL SAMPLING
    # --------------------------------------------------

    sample_indices = (
        np.arange(num_symbols) * sps + sps // 2
    )

    sampled_symbols = filtered[sample_indices]

    sample_times = sample_indices / fs

    # --------------------------------------------------
    # 6. DECISION DEVICE
    # --------------------------------------------------

    # Select the nearest valid PAM amplitude.

    distances = np.abs(
        sampled_symbols[:, None] - levels[None, :]
    )

    detected_indices = np.argmin(
        distances,
        axis=1
    )

    detected_symbols = levels[detected_indices]

    # --------------------------------------------------
    # 7. DEMODULATION
    # --------------------------------------------------

    detected_bits = (
        (
            detected_indices[:, None] >>
            np.arange(bits_per_symbol - 1, -1, -1)
        ) & 1
    ).flatten()

    # --------------------------------------------------
    # 8. PERFORMANCE METRICS
    # --------------------------------------------------

    bit_errors = np.sum(bits != detected_bits)

    symbol_errors = np.sum(
        symbol_indices != detected_indices
    )

    ber = bit_errors / len(bits)
    ser = symbol_errors / num_symbols

    mse = float(
        np.mean(
            (sampled_symbols - tx_symbols) ** 2
        )
    )

    correlation = float(
        np.corrcoef(
            tx_symbols,
            sampled_symbols
        )[0, 1]
    ) if np.std(sampled_symbols) > 1e-12 else 0.0

    correlation = float(
        np.nan_to_num(correlation, nan=0.0)
    )

    # --------------------------------------------------
    # 9. CREATE VISUALIZATION STEPS
    # --------------------------------------------------

    steps = []

    def add_step(
        step_number,
        step_id,
        title,
        block_label,
        equation,
        description,
        x,
        series,
        reference_lines=None,
        constellation_data=None
    ):
        step_series = []

        for item in series:
            sx, sy = _decimate(
                np.asarray(x),
                np.asarray(item["data"])
            )

            step_series.append({
                "key": item["key"],
                "name": item["name"],
                "color": item["color"],
                "type": item.get("type", "monotone"),
                "dashed": item.get("dashed", False),
                "data": sy
            })

        dx, _ = _decimate(
            np.asarray(x),
            np.asarray(x)
        )

        steps.append({
            "step_number": step_number,
            "id": step_id,
            "title": title,
            "block_label": block_label,
            "equation": equation,
            "description": description,
            "x": dx,
            "series": step_series,
            "reference_lines": reference_lines or [],
            "constellation_data": constellation_data
        })

    # TX STEP
    add_step(
        1,
        "tx",
        "PAM Transmitter",
        "Binary to PAM Mapper",
        "s(t) = a_k, for kT_s <= t < (k+1)T_s",
        "Random binary data is grouped into bits_per_symbol-sized groups. Each group is mapped to one of M equally spaced amplitude levels, creating the transmitted PAM waveform.",
        time,
        [
            {
                "key": "tx",
                "name": "Transmitted PAM Signal",
                "color": "#6366f1",
                "type": "step",
                "data": tx_signal
            }
        ],
        constellation_data=[
            {"I": round(float(level), 4), "Q": 0.0}
            for level in levels
        ]
    )

    # CHANNEL STEP
    add_step(
        2,
        "channel",
        "AWGN Channel",
        "Noise Addition",
        "r(t) = s(t) + n(t)",
        "Additive White Gaussian Noise (AWGN) introduces random disturbances into the transmitted signal. Increasing SNR reduces noise and makes the received waveform closer to the original.",
        time,
        [
            {
                "key": "tx",
                "name": "Transmitted Signal",
                "color": "#6366f1",
                "type": "step",
                "data": tx_signal
            },
            {
                "key": "received",
                "name": "Received Noisy Signal",
                "color": "#f59e0b",
                "type": "monotone",
                "data": received
            }
        ]
    )

    # FILTER STEP
    add_step(
        3,
        "filter",
        "Matched Filtering",
        "Rectangular Matched Filter",
        "y(t) = r(t) * h(t)",
        "The receiver integrates the received signal over each symbol interval using a rectangular matched filter. This improves the signal-to-noise ratio at the sampling instant.",
        time,
        [
            {
                "key": "received",
                "name": "Received Signal",
                "color": "#f59e0b",
                "type": "monotone",
                "data": received
            },
            {
                "key": "filtered",
                "name": "Matched Filter Output",
                "color": "#10b981",
                "type": "monotone",
                "data": filtered
            }
        ]
    )

    # SAMPLING STEP
    add_step(
        4,
        "sampling",
        "Symbol Sampling",
        "Sampling at Symbol Centres",
        "y_k = y(kT_s + T_s/2)",
        "The filtered signal is sampled at the centre of every symbol interval. Each sample provides an estimate of the transmitted PAM amplitude.",
        time,
        [
            {
                "key": "filtered",
                "name": "Filtered Signal",
                "color": "#10b981",
                "type": "monotone",
                "data": filtered
            },
            {
                "key": "samples",
                "name": "Sampled Values",
                "color": "#ec4899",
                "type": "step",
                "data": np.array([
                    sampled_symbols[
                        min(i // sps, num_symbols - 1)
                    ] if i % sps == sps // 2 else np.nan
                    for i in range(len(time))
                ])
            }
        ]
    )

    # DECISION STEP
    thresholds = (
        levels[:-1] + levels[1:]
    ) / 2

    add_step(
        5,
        "decision",
        "Threshold Decision",
        "Nearest Amplitude Detector",
        "â_k = arg min |y_k - a_i|",
        "The decision circuit compares each received sample with the valid PAM amplitude levels and selects the nearest one. Thresholds are placed halfway between adjacent amplitude levels.",
        sample_times,
        [
            {
                "key": "sampled",
                "name": "Received Samples",
                "color": "#f59e0b",
                "type": "monotone",
                "data": sampled_symbols
            },
            {
                "key": "detected",
                "name": "Detected Amplitudes",
                "color": "#10b981",
                "type": "step",
                "data": detected_symbols
            }
        ],
        reference_lines=[
            {
                "y": round(float(t), 4),
                "label": "Threshold",
                "color": "#f43f5e"
            }
            for t in thresholds
        ],
        constellation_data=[
            {"I": round(float(v), 4), "Q": 0.0}
            for v in levels
        ]
    )

    # RECOVERED STEP
    recovered_waveform = np.repeat(
        detected_symbols,
        sps
    )

    add_step(
        6,
        "recovered",
        "Recovered PAM Signal",
        "Demodulated Output",
        "b̂_k = Binary(â_k)",
        "The detected PAM symbols are converted back into their corresponding binary groups. The recovered waveform is compared with the original transmitted waveform to evaluate receiver performance.",
        time,
        [
            {
                "key": "original",
                "name": "Original Signal",
                "color": "#6366f1",
                "type": "step",
                "data": tx_signal
            },
            {
                "key": "recovered",
                "name": "Recovered Signal",
                "color": "#10b981",
                "type": "step",
                "data": recovered_waveform
            }
        ]
    )

    # --------------------------------------------------
    # METRICS
    # --------------------------------------------------

    return {
        "scheme": "pam",
        "category": "Digital",
        "x_label": "Time (s)",
        "metrics": [
            {
                "label": "SNR",
                "value": f"{snr_db:.2f} dB",
                "status": "neutral"
            },
            {
                "label": "Bit Error Rate (BER)",
                "value": f"{ber:.6f}",
                "status": "good" if ber < 0.01 else "warn" if ber < 0.1 else "bad"
            },
            {
                "label": "Symbol Error Rate (SER)",
                "value": f"{ser:.6f}",
                "status": "good" if ser < 0.01 else "warn" if ser < 0.1 else "bad"
            },
            {
                "label": "Mean Squared Error",
                "value": f"{mse:.4f}",
                "status": "neutral"
            },
            {
                "label": "Correlation",
                "value": f"{correlation:.4f}",
                "status": "good" if correlation > 0.9 else "warn" if correlation > 0.7 else "bad"
            },
            {
                "label": "Bit Errors",
                "value": f"{int(bit_errors)} / {len(bits)}",
                "status": "good" if bit_errors == 0 else "warn"
            }
        ],
        "steps": steps
    }
