
import numpy as np
import math


def get_meta():
    return {
        "order": 50,
        "name": "BPSK",
        "full_name": "BPSK Coherent Demodulation",
        "category": "Digital",
        "description": "Binary Phase Shift Keying receiver using coherent carrier multiplication, FFT-based low-pass filtering, and threshold detection to recover transmitted bits from an AWGN channel."
    }


def get_schema():
    return [
        {
            "name": "snr_db",
            "type": "range",
            "min": -5,
            "max": 30,
            "step": 1,
            "default": 12,
            "label": "SNR (dB)"
        },
        {
            "name": "num_bits",
            "type": "range",
            "min": 8,
            "max": 32,
            "step": 1,
            "default": 16,
            "label": "Number of Bits"
        },
        {
            "name": "carrier_cycles",
            "type": "range",
            "min": 3,
            "max": 10,
            "step": 1,
            "default": 4,
            "label": "Carrier Cycles per Bit"
        }
    ]


def lowpass_filter(signal, fs, cutoff, stopband):
    n = len(signal)

    pad = min(n - 1, max(100, n // 2))
    padded = np.pad(signal, (pad, pad), mode="reflect")

    size = len(padded)
    frequencies = np.fft.fftfreq(size, d=1.0 / fs)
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
    filtered = np.fft.ifft(spectrum * response).real

    return filtered[pad:pad + n]


def sample_array(signal, indices):
    return signal[indices]


def decimate_for_plot(t, arrays):
    indices = np.linspace(
        0,
        len(t) - 1,
        min(380, len(t)),
        dtype=int
    )

    x = np.round(t[indices], 6).tolist()

    return x, [
        np.round(arr[indices], 4).tolist()
        for arr in arrays
    ]


def execute(params):
    rng = np.random.default_rng(
        int(params.get("seed", 42))
    )

    snr_db = float(params.get("snr_db", 12))
    num_bits = int(params.get("num_bits", 16))
    carrier_cycles = int(params.get("carrier_cycles", 4))

    num_bits = max(8, min(32, num_bits))
    carrier_cycles = max(3, min(10, carrier_cycles))
    snr_db = max(-5.0, min(30.0, snr_db))

    samples_per_bit = 160
    samples_per_cycle = 40

    fs = 16000.0
    bit_duration = samples_per_bit / fs
    bit_rate = 1.0 / bit_duration

    fc = carrier_cycles * bit_rate

    total_samples = num_bits * samples_per_bit

    t = np.arange(total_samples) / fs

    # -------------------------------------------------
    # STEP 1: TRANSMITTER
    # -------------------------------------------------

    bits = rng.integers(0, 2, num_bits)

    # BPSK mapping:
    # Bit 1 -> +1
    # Bit 0 -> -1

    symbols = 2.0 * bits - 1.0

    baseband = np.repeat(
        symbols.astype(float),
        samples_per_bit
    )

    carrier = np.cos(2.0 * np.pi * fc * t)

    tx_signal = baseband * carrier

    # -------------------------------------------------
    # STEP 2: AWGN CHANNEL
    # -------------------------------------------------

    signal_power = np.mean(tx_signal ** 2)

    snr_linear = 10.0 ** (snr_db / 10.0)

    noise_power = signal_power / max(snr_linear, 1e-9)

    noise = rng.normal(
        0.0,
        math.sqrt(noise_power),
        total_samples
    )

    received = tx_signal + noise

    # -------------------------------------------------
    # STEP 3: COHERENT MIXER
    # -------------------------------------------------

    # Multiply received signal by synchronized carrier.
    # The desired baseband component is produced along
    # with a high-frequency component at twice fc.

    mixer_output = 2.0 * received * carrier

    # -------------------------------------------------
    # STEP 4: LOW-PASS FILTER
    # -------------------------------------------------

    cutoff = 0.75 * bit_rate
    stopband = 1.5 * bit_rate

    filtered = lowpass_filter(
        mixer_output,
        fs,
        cutoff,
        stopband
    )

    # -------------------------------------------------
    # STEP 5: SAMPLING AND DECISION
    # -------------------------------------------------

    # Sample at the middle of every bit interval.

    sample_indices = (
        np.arange(num_bits) * samples_per_bit
        + samples_per_bit // 2
    )

    sampled_values = sample_array(
        filtered,
        sample_indices
    )

    # Decision threshold = 0
    recovered_bits = (
        sampled_values >= 0.0
    ).astype(int)

    recovered_symbols = 2.0 * recovered_bits - 1.0

    recovered_signal = np.repeat(
        recovered_symbols.astype(float),
        samples_per_bit
    )

    # -------------------------------------------------
    # METRICS
    # -------------------------------------------------

    errors = int(np.sum(bits != recovered_bits))

    ber = errors / max(num_bits, 1)

    mse = float(np.mean(
        (baseband - filtered) ** 2
    ))

    correlation = float(
        np.corrcoef(baseband, filtered)[0, 1]
    )

    if not np.isfinite(correlation):
        correlation = 0.0

    correlation = max(-1.0, min(1.0, correlation))

    if ber == 0:
        ber_status = "good"
    elif ber <= 0.1:
        ber_status = "warn"
    else:
        ber_status = "bad"

    # -------------------------------------------------
    # CONSTELLATION
    # -------------------------------------------------

    constellation = [
        {
            "I": round(float(v), 4),
            "Q": 0.0
        }
        for v in sampled_values
    ]

    # -------------------------------------------------
    # PLOT DATA
    # -------------------------------------------------

    x, tx_data = decimate_for_plot(
        t,
        [tx_signal, baseband]
    )

    _, channel_data = decimate_for_plot(
        t,
        [received]
    )

    _, mixer_data = decimate_for_plot(
        t,
        [mixer_output]
    )

    _, filtered_data = decimate_for_plot(
        t,
        [filtered]
    )

    _, recovered_data = decimate_for_plot(
        t,
        [recovered_signal, baseband]
    )

    # -------------------------------------------------
    # RESPONSE
    # -------------------------------------------------

    steps = [

        {
            "step_number": 1,
            "id": "tx",
            "title": "BPSK Transmitted Signal",
            "block_label": "BPSK Modulator",
            "equation": "s(t) = A(2b-1)cos(2πfct)",
            "description": "The transmitter generates random binary bits and maps them to bipolar symbols. Bit 1 produces a carrier with 0-degree phase, while bit 0 produces a carrier with 180-degree phase. The resulting signal is ready for transmission.",
            "x": x,
            "series": [
                {
                    "key": "tx",
                    "name": "BPSK Modulated Signal",
                    "color": "#6366f1",
                    "type": "monotone",
                    "dashed": False,
                    "data": tx_data[0]
                },
                {
                    "key": "message",
                    "name": "Original Message",
                    "color": "#f59e0b",
                    "type": "step",
                    "dashed": True,
                    "data": tx_data[1]
                }
            ],
            "reference_lines": [
                {
                    "y": 0.0,
                    "label": "Zero Level",
                    "color": "#94a3b8"
                }
            ],
            "constellation_data": [
                {
                    "I": 1.0,
                    "Q": 0.0
                },
                {
                    "I": -1.0,
                    "Q": 0.0
                }
            ]
        },

        {
            "step_number": 2,
            "id": "channel",
            "title": "Received Signal with AWGN",
            "block_label": "AWGN Channel",
            "equation": "r(t) = s(t) + n(t)",
            "description": "The transmitted BPSK signal passes through an Additive White Gaussian Noise channel. Random noise is added to the carrier, making the received waveform distorted. Higher SNR produces a cleaner received signal.",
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
            "title": "Coherent Carrier Multiplication",
            "block_label": "Coherent Mixer",
            "equation": "y(t) = 2r(t)cos(2πfct)",
            "description": "The received signal is multiplied by a locally generated carrier synchronized in frequency and phase with the transmitter. This operation produces the desired baseband message and an unwanted high-frequency component around twice the carrier frequency. The high-frequency component must be removed using a low-pass filter.",
            "x": x,
            "series": [
                {
                    "key": "mixer",
                    "name": "Mixer Output",
                    "color": "#8b5cf6",
                    "type": "monotone",
                    "dashed": False,
                    "data": mixer_data[0]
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
            "title": "Low-Pass Filtering",
            "block_label": "LPF Receiver",
            "equation": "m(t) ≈ LPF{2r(t)cos(2πfct)}",
            "description": "The low-pass filter removes the unwanted high-frequency component generated by the mixer while preserving the original baseband information. The output is a bipolar signal. Positive values represent bit 1 and negative values represent bit 0.",
            "x": x,
            "series": [
                {
                    "key": "filtered",
                    "name": "Filtered Baseband Signal",
                    "color": "#10b981",
                    "type": "monotone",
                    "dashed": False,
                    "data": filtered_data[0]
                }
            ],
            "reference_lines": [
                {
                    "y": 0.0,
                    "label": "Decision Threshold",
                    "color": "#f43f5e"
                }
            ],
            "constellation_data": [
                {
                    "I": round(float(v), 4),
                    "Q": 0.0
                }
                for v in sampled_values
            ]
        },

        {
            "step_number": 5,
            "id": "recovered",
            "title": "Recovered Digital Message",
            "block_label": "Bit Detector",
            "equation": "b̂ = 1 if y ≥ 0, otherwise 0",
            "description": "The receiver samples the filtered signal at the middle of each bit interval. A zero-threshold decision device identifies positive samples as bit 1 and negative samples as bit 0. The recovered bipolar waveform is compared with the original transmitted message to evaluate the receiver's performance.",
            "x": x,
            "series": [
                {
                    "key": "recovered",
                    "name": "Recovered Message",
                    "color": "#10b981",
                    "type": "step",
                    "dashed": False,
                    "data": recovered_data[0]
                },
                {
                    "key": "original",
                    "name": "Original Message",
                    "color": "#f59e0b",
                    "type": "step",
                    "dashed": True,
                    "data": recovered_data[1]
                }
            ],
            "reference_lines": [
                {
                    "y": 0.0,
                    "label": "Decision Threshold",
                    "color": "#f43f5e"
                }
            ],
            "constellation_data": constellation
        }
    ]

    return {
        "scheme": "bpsk",
        "category": "Digital",
        "x_label": "Time (s)",
        "metrics": [
            {
                "label": "Bit Error Rate (BER)",
                "value": f"{ber:.4f}",
                "status": ber_status
            },
            {
                "label": "Bit Errors",
                "value": f"{errors}/{num_bits}",
                "status": ber_status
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
