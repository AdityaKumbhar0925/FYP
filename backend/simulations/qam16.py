import numpy as np

def get_schema():
    return [
        {"name": "num_symbols", "type": "range", "min": 4, "max": 50, "step": 2, "default": 16, "label": "Number of Symbols"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 30, "step": 1, "default": 20, "label": "SNR (dB)"},
        {"name": "carrier_freq", "type": "range", "min": 1, "max": 10, "step": 1, "default": 4, "label": "Carrier Frequency"},
        {"name": "samples_per_symbol", "type": "range", "min": 10, "max": 50, "step": 5, "default": 30, "label": "Samples per Symbol"}
    ]

def execute(params):
    # Extract parameters
    num_symbols = int(params.get("num_symbols", 100))
    snr_db = float(params.get("snr_db", 20))
    fc = float(params.get("carrier_freq", 5))
    sps = int(params.get("samples_per_symbol", 50))

    # Total samples
    total_samples = num_symbols * sps

    # Time array
    t = np.linspace(0, num_symbols, total_samples)

    # Generate random bits (4 bits per symbol for 16-QAM)
    bits = np.random.randint(0, 2, num_symbols * 4)
    bit_groups = bits.reshape((num_symbols, 4))

    # 16-QAM mapping (Gray-coded)
    mapping_table = {
        (0,0): -3,
        (0,1): -1,
        (1,1):  1,
        (1,0):  3
    }

    I_symbols = np.array([mapping_table[tuple(b[:2])] for b in bit_groups])
    Q_symbols = np.array([mapping_table[tuple(b[2:])] for b in bit_groups])

    # Normalize power
    I_symbols = I_symbols / np.sqrt(10)
    Q_symbols = Q_symbols / np.sqrt(10)

    # Upsample symbols
    I_upsampled = np.repeat(I_symbols, sps)
    Q_upsampled = np.repeat(Q_symbols, sps)

    # Carrier signals
    cos_carrier = np.cos(2 * np.pi * fc * t)
    sin_carrier = np.sin(2 * np.pi * fc * t)

    # 16-QAM modulation
    signal = I_upsampled * cos_carrier - Q_upsampled * sin_carrier

    # Add AWGN noise
    signal_power = np.mean(signal**2)
    snr_linear = 10**(snr_db / 10)
    noise_power = signal_power / snr_linear
    noise = np.sqrt(noise_power) * np.random.randn(len(signal))
    rx_signal = signal + noise

    # --- ANTI-LAG DECIMATION LAYER ---
    # Strictly bound maximum payload render to ~800 points for React/Recharts
    if len(t) > 800:
        step = len(t) // 800
        t = t[::step]
        rx_signal = rx_signal[::step]
        I_upsampled = I_upsampled[::step]
        Q_upsampled = Q_upsampled[::step]

    # Constellation points (symbol-level, not upsampled)
    constellation = [{"I": float(i), "Q": float(q)} for i, q in zip(I_symbols, Q_symbols)]

    return {
        "time": t.tolist(),
        "signal": rx_signal.tolist(),
        "I_channel": I_upsampled.tolist(),
        "Q_channel": Q_upsampled.tolist(),
        "constellation_data": constellation
    }