import numpy as np

def get_schema():
    return [
        {"name": "num_bits", "type": "range", "min": 100, "max": 50000, "step": 100, "default": 5000, "label": "Number of Bits"},
        {"name": "snr_min", "type": "range", "min": 0, "max": 10, "step": 1, "default": 0, "label": "SNR Min (dB)"},
        {"name": "snr_max", "type": "range", "min": 5, "max": 30, "step": 1, "default": 20, "label": "SNR Max (dB)"},
        {"name": "snr_points", "type": "range", "min": 5, "max": 50, "step": 1, "default": 20, "label": "SNR Points"}
    ]

def execute(params):
    # Extract parameters
    num_bits = int(params.get("num_bits", 5000))
    snr_min = float(params.get("snr_min", 0))
    snr_max = float(params.get("snr_max", 20))
    snr_points = int(params.get("snr_points", 20))

    # Time axis (used as SNR axis here)
    snr_db = np.linspace(snr_min, snr_max, snr_points)
    t = snr_db.copy()

    # Generate random bits
    bits = np.random.randint(0, 2, num_bits)

    # BPSK mapping: 0 -> -1, 1 -> +1
    symbols = 2 * bits - 1

    ber = []

    for snr in snr_db:
        snr_linear = 10**(snr / 10)

        # Noise variance for BPSK (Eb/N0)
        noise_std = np.sqrt(1 / (2 * snr_linear))

        noise = noise_std * np.random.randn(num_bits)
        rx = symbols + noise

        # Detection
        detected = (rx > 0).astype(int)

        # BER calculation
        errors = np.sum(bits != detected)
        ber.append(errors / num_bits)

    ber = np.array(ber)

    # For UI compatibility (same length arrays)
    signal = ber

    # Optional: a dummy message waveform (just original bits repeated/truncated)
    msg = bits[:len(t)] if len(bits) >= len(t) else np.pad(bits, (0, len(t) - len(bits)))

    # Decimation block (ANTI-LAG)
    if len(t) > 800:
        factor = len(t) // 800
        t = t[::factor]
        signal = signal[::factor]
        msg = msg[::factor]

    return {
        "time": t.tolist(),
        "signal": signal.tolist(),
        "Message": msg.tolist()
    }