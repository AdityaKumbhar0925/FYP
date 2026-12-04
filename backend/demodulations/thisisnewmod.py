
import numpy as np
import math


def get_meta():
    return {
        "order": 60,
        "name": "8-PSK",
        "full_name": "8-PSK Coherent Demodulation",
        "category": "Digital",
        "description": "An 8-PSK coherent receiver that separates I/Q components, applies FFT-based low-pass filtering, and performs nearest-phase constellation detection to recover three bits per symbol."
    }


def get_schema():
    return [
        {
            "name": "snr_db",
            "type": "range",
            "min": -5,
            "max": 30,
            "step": 1,
            "default": 15,
            "label": "SNR (dB)"
        },
        {
            "name": "num_symbols",
            "type": "range",
            "min": 8,
            "max": 32,
            "step": 1,
            "default": 16,
            "label": "Number of Symbols"
        },
        {
            "name": "carrier_cycles",
            "type": "range",
            "min": 4,
            "max": 10,
            "step": 1,
            "default": 6,
            "label": "Carrier Cycles per Symbol"
        }
    ]


def lowpass_filter(signal, fs, cutoff, stopband):
    n = len(signal)

    pad = min(n - 1, max(100, n // 2))

    padded = np.pad(
        signal,
        (pad, pad),
        mode="reflect"
    )

    size = len(padded)

    frequencies = np.fft.fftfreq(
        size,
        d=1.0 / fs
    )

    absolute_frequencies = np.abs(frequencies)

    response = np.zeros(size)

    response[absolute_frequencies <= cutoff] = 1.0

    transition = (
        (absolute_frequencies > cutoff) &
        (absolute_frequencies < stopband)
    )

    ratio = (
        (absolute_frequencies[transition] - cutoff) /
        max(stopband - cutoff, 1e-9)
    )

    response[transition] = 0.5 * (
        1.0 + np.cos(np.pi * ratio)
    )

    spectrum = np.fft.fft(padded)

    filtered = np.fft.ifft(
        spectrum * response
    ).real

    return filtered[pad:pad + n]


def decimate_for_plot(t, arrays):
    indices = np.linspace(
        0,
        len(t) - 1,
        min(380, len(t)),
        dtype=int
    )

    x = np.round(
        t[indices],
        6
    ).tolist()

    data = [
        np.round(
            arr[indices],
            4
        ).tolist()
        for arr in arrays
    ]

    return x, data


def execute(params):

    rng = np.random.default_rng(
        int(params.get("seed", 42))
    )

    snr_db = float(params.get("snr_db", 15))

    num_symbols = int(
        params.get("num_symbols", 16)
    )

    carrier_cycles = int(
        params.get("carrier_cycles", 6)
    )

    snr_db = max(-5.0, min(30.0, snr_db))

    num_symbols = max(
        8,
        min(32, num_symbols)
    )

    carrier_cycles = max(
        4,
        min(10, carrier_cycles)
    )

    # ------------------------------------------------
    # SYSTEM PARAMETERS
    # ------------------------------------------------

    samples_per_symbol = 240

    fs = 24000.0

    symbol_duration = samples_per_symbol / fs

    symbol_rate = 1.0 / symbol_duration

    fc = carrier_cycles * symbol_rate

    total_samples = (
        num_symbols * samples_per_symbol
    )

    t = np.arange(total_samples) / fs

    # ------------------------------------------------
    # STEP 1: 8-PSK TRANSMITTER
    # ------------------------------------------------

    # Each symbol represents 3 bits.
    # There are 8 possible phase positions.

    symbol_indices = rng.integers(
        0,
        8,
        num_symbols
    )

    # Gray coding:
    # Adjacent constellation points differ by
    # only one bit.

    gray_labels = (
        np.arange(8) ^ (np.arange(8) >> 1)
    )

    transmitted_labels = gray_labels[
        symbol_indices
    ]

    original_bits = np.column_stack([
        (transmitted_labels >> 2) & 1,
        (transmitted_labels >> 1) & 1,
        transmitted_labels & 1
    ]).reshape(-1)

    # Convert symbol index into phase.
    # Phase positions are separated by 45 degrees.

    phases = (
        2.0 * np.pi * symbol_indices / 8.0
    )

    symbol_I = np.cos(phases)

    symbol_Q = np.sin(phases)

    baseband_I = np.repeat(
        symbol_I,
        samples_per_symbol
    )

    baseband_Q = np.repeat(
        symbol_Q,
        samples_per_symbol
    )

    # Carrier components

    carrier_I = np.cos(
        2.0 * np.pi * fc * t
    )

    carrier_Q = np.sin(
        2.0 * np.pi * fc * t
    )

    # Passband 8-PSK signal:
    # s(t) = sqrt(2)[I*cos(wct) - Q*sin(wct)]

    tx_signal = np.sqrt(2.0) * (
        baseband_I * carrier_I
        - baseband_Q * carrier_Q
    )

    # ------------------------------------------------
    # STEP 2: AWGN CHANNEL
    # ------------------------------------------------

    signal_power = np.mean(
        tx_signal ** 2
    )

    snr_linear = 10.0 ** (
        snr_db / 10.0
    )

    noise_power = signal_power / max(
        snr_linear,
        1e-9
    )

    noise = rng.normal(
        0.0,
        math.sqrt(noise_power),
        total_samples
    )

    received = tx_signal + noise

    # ------------------------------------------------
    # STEP 3: COHERENT I/Q DETECTION
    # ------------------------------------------------

    # Multiply by synchronized reference carriers.

    mixer_I = (
        np.sqrt(2.0)
        * received
        * carrier_I
    )

    mixer_Q = (
        -np.sqrt(2.0)
        * received
        * carrier_Q
    )

    # ------------------------------------------------
    # STEP 4: LOW-PASS FILTERING
    # ------------------------------------------------

    cutoff = 1.25 * symbol_rate

    stopband = 2.0 * symbol_rate

    filtered_I = lowpass_filter(
        mixer_I,
        fs,
        cutoff,
        stopband
    )

    filtered_Q = lowpass_filter(
        mixer_Q,
        fs,
        cutoff,
        stopband
    )

    # ------------------------------------------------
    # STEP 5: SYMBOL SAMPLING
    # ------------------------------------------------

    sample_indices = (
        np.arange(num_symbols)
        * samples_per_symbol
        + samples_per_symbol // 2
    )

    sampled_I = filtered_I[
        sample_indices
    ]

    sampled_Q = filtered_Q[
        sample_indices
    ]

    # ------------------------------------------------
    # STEP 6: NEAREST CONSTELLATION DETECTION
    # ------------------------------------------------

    # Calculate distance from every received
    # symbol to all 8 ideal constellation points.

    constellation_I = np.cos(
        2.0 * np.pi * np.arange(8) / 8.0
    )

    constellation_Q = np.sin(
        2.0 * np.pi * np.arange(8) / 8.0
    )

    distances = (
        (sampled_I[:, None] - constellation_I) ** 2
        +
        (sampled_Q[:, None] - constellation_Q) ** 2
    )

    recovered_indices = np.argmin(
        distances,
        axis=1
    )

    recovered_labels = gray_labels[
        recovered_indices
    ]

    recovered_bits = np.column_stack([
        (recovered_labels >> 2) & 1,
        (recovered_labels >> 1) & 1,
        recovered_labels & 1
    ]).reshape(-1)

    # ------------------------------------------------
    # METRICS
    # ------------------------------------------------

    bit_errors = int(
        np.sum(
            original_bits != recovered_bits
        )
    )

    ber = bit_errors / max(
        len(original_bits),
        1
    )

    symbol_errors = int(
        np.sum(
            symbol_indices != recovered_indices
        )
    )

    ser = symbol_errors / max(
        num_symbols,
        1
    )

    recovered_I = np.repeat(
        constellation_I[recovered_indices],
        samples_per_symbol
    )

    recovered_Q = np.repeat(
        constellation_Q[recovered_indices],
        samples_per_symbol
    )

    mse = float(
        np.mean(
            (baseband_I - filtered_I) ** 2
            +
            (baseband_Q - filtered_Q) ** 2
        ) / 2.0
    )

    correlation = float(
        np.corrcoef(
            baseband_I,
            filtered_I
        )[0, 1]
    )

    if not np.isfinite(correlation):
        correlation = 0.0

    correlation = max(
        -1.0,
        min(1.0, correlation)
    )

    if ber == 0:
        ber_status = "good"
    elif ber <= 0.1:
        ber_status = "warn"
    else:
        ber_status = "bad"

    if ser == 0:
        ser_status = "good"
    elif ser <= 0.1:
        ser_status = "warn"
    else:
        ser_status = "bad"

    # ------------------------------------------------
    # CONSTELLATION DATA
    # ------------------------------------------------

    received_constellation = [
        {
            "I": round(float(i), 4),
            "Q": round(float(q), 4)
        }
        for i, q in zip(
            sampled_I,
            sampled_Q
        )
    ]

    ideal_constellation = [
        {
            "I": round(float(i), 4),
            "Q": round(float(q), 4)
        }
        for i, q in zip(
            constellation_I,
            constellation_Q
        )
    ]

    # ------------------------------------------------
    # PLOT DATA
    # ------------------------------------------------

    x, tx_data = decimate_for_plot(
        t,
        [
            tx_signal,
            baseband_I
        ]
    )

    _, channel_data = decimate_for_plot(
        t,
        [
            received
        ]
    )

    _, mixer_data = decimate_for_plot(
        t,
        [
            mixer_I,
            mixer_Q
        ]
    )

    _, filtered_data = decimate_for_plot(
        t,
        [
            filtered_I,
            filtered_Q
        ]
    )

    _, recovered_data = decimate_for_plot(
        t,
        [
            recovered_I,
            baseband_I
        ]
    )

    # ------------------------------------------------
    # RESPONSE STEPS
    # ------------------------------------------------

    steps = [

        {
            "step_number": 1,
            "id": "tx",
            "title": "8-PSK Transmitted Signal",
            "block_label": "8-PSK Modulator",
            "equation": "s(t) = √2[Icos(2πfct) - Qsin(2πfct)]",
            "description": "The transmitter groups binary data into groups of three bits. Each group selects one of eight possible carrier phases, separated by 45 degrees. The resulting I/Q components are used to generate the passband 8-PSK signal.",
            "x": x,
            "series": [
                {
                    "key": "tx",
                    "name": "8-PSK Modulated Signal",
                    "color": "#6366f1",
                    "type": "monotone",
                    "dashed": False,
                    "data": tx_data[0]
                },
                {
                    "key": "message",
                    "name": "Original I Component",
                    "color": "#f59e0b",
                    "type": "step",
                    "dashed": True,
                    "data": tx_data[1]
                }
            ],
            "reference_lines": [],
            "constellation_data": ideal_constellation
        },

        {
            "step_number": 2,
            "id": "channel",
            "title": "Received Signal with AWGN",
            "block_label": "AWGN Channel",
            "equation": "r(t) = s(t) + n(t)",
            "description": "The transmitted 8-PSK waveform passes through an Additive White Gaussian Noise channel. Random noise distorts the amplitude and phase of the received carrier. The receiver must estimate the original I/Q components despite this distortion.",
            "x": x,
            "series": [
                {
                    "key": "received",
                    "name": "Received Signal",
                    "color": "#ef4444",
                    "type": "monotone",
                    "dashed": False,
                    "data": channel_data[0]
                }
            ],
            "reference_lines": [],
            "constellation_data": None
        },

        {
            "step_number": 3,
            "id": "mixer",
            "title": "Coherent I/Q Detection",
            "block_label": "I/Q Mixer",
            "equation": "I' = √2r(t)cos(2πfct), Q' = -√2r(t)sin(2πfct)",
            "description": "The received waveform is multiplied by two synchronized reference carriers. The cosine branch extracts the in-phase component (I), while the negative sine branch extracts the quadrature component (Q). Both branches contain unwanted high-frequency components that must be filtered.",
            "x": x,
            "series": [
                {
                    "key": "mixer_i",
                    "name": "Mixer I Output",
                    "color": "#6366f1",
                    "type": "monotone",
                    "dashed": False,
                    "data": mixer_data[0]
                },
                {
                    "key": "mixer_q",
                    "name": "Mixer Q Output",
                    "color": "#f59e0b",
                    "type": "monotone",
                    "dashed": False,
                    "data": mixer_data[1]
                }
            ],
            "reference_lines": [
                {
                    "y": 0.0,
                    "label": "Zero Level",
                    "color": "#94a3b8"
                }
            ],
            "constellation_data": None
        },

        {
            "step_number": 4,
            "id": "lpf",
            "title": "I/Q Low-Pass Filtering",
            "block_label": "I/Q LPF",
            "equation": "I = LPF(I'), Q = LPF(Q')",
            "description": "Both mixer outputs pass through low-pass filters. The filters remove the unwanted high-frequency components generated during carrier multiplication, leaving the estimated baseband I and Q components. These components represent the received constellation position.",
            "x": x,
            "series": [
                {
                    "key": "filtered_i",
                    "name": "Filtered I Component",
                    "color": "#6366f1",
                    "type": "monotone",
                    "dashed": False,
                    "data": filtered_data[0]
                },
                {
                    "key": "filtered_q",
                    "name": "Filtered Q Component",
                    "color": "#10b981",
                    "type": "monotone",
                    "dashed": False,
                    "data": filtered_data[1]
                }
            ],
            "reference_lines": [
                {
                    "y": 0.0,
                    "label": "Zero Level",
                    "color": "#94a3b8"
                }
            ],
            "constellation_data": received_constellation
        },

        {
            "step_number": 5,
            "id": "recovered",
            "title": "Recovered 8-PSK Symbols",
            "block_label": "Symbol Detector",
            "equation": "k̂ = argminₖ[(I-Iₖ)² + (Q-Qₖ)²]",
            "description": "The receiver samples both I and Q components at the middle of every symbol interval. It calculates the Euclidean distance between the received point and all eight ideal constellation points. The nearest point determines the recovered symbol and its corresponding three Gray-coded bits.",
            "x": x,
            "series": [
                {
                    "key": "recovered",
                    "name": "Recovered I Component",
                    "color": "#10b981",
                    "type": "step",
                    "dashed": False,
                    "data": recovered_data[0]
                },
                {
                    "key": "original",
                    "name": "Original I Component",
                    "color": "#f59e0b",
                    "type": "step",
                    "dashed": True,
                    "data": recovered_data[1]
                }
            ],
            "reference_lines": [
                {
                    "y": 0.0,
                    "label": "Zero Level",
                    "color": "#94a3b8"
                }
            ],
            "constellation_data": received_constellation
        }

    ]

    # ------------------------------------------------
    # FINAL OUTPUT
    # ------------------------------------------------

    return {
        "scheme": "8psk",
        "category": "Digital",
        "x_label": "Time (s)",
        "metrics": [
            {
                "label": "Bit Error Rate (BER)",
                "value": f"{ber:.4f}",
                "status": ber_status
            },
            {
                "label": "Symbol Error Rate (SER)",
                "value": f"{ser:.4f}",
                "status": ser_status
            },
            {
                "label": "Bit Errors",
                "value": f"{bit_errors}/{len(original_bits)}",
                "status": ber_status
            },
            {
                "label": "Symbol Errors",
                "value": f"{symbol_errors}/{num_symbols}",
                "status": ser_status
            },
            {
                "label": "Correlation",
                "value": f"{correlation:.4f}",
                "status": "good" if correlation > 0.8 else "warn"
            },
            {
                "label": "Mean Squared Error",
                "value": f"{mse:.4f}",
                "status": "neutral"
            },
            {
                "label": "SNR",
                "value": f"{snr_db:.1f} dB",
                "status": "neutral"
            }
        ],
        "steps": steps
    }
