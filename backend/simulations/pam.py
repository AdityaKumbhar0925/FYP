
import numpy as np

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
            "name": "noise_amplitude",
            "type": "range",
            "min": 0,
            "max": 1,
            "step": 0.05,
            "default": 0.1,
            "label": "Noise Amplitude"
        },
        {
            "name": "num_symbols",
            "type": "range",
            "min": 4,
            "max": 20,
            "step": 1,
            "default": 12,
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
        }
    ]


def execute(params):
    M = int(params.get("pam_order", 4))
    symbol_rate = float(params.get("symbol_rate", 2))
    sps = int(params.get("samples_per_symbol", 40))
    noise_amp = float(params.get("noise_amplitude", 0.1))
    num_symbols = int(params.get("num_symbols", 12))
    amplitude = float(params.get("amplitude", 2))

    M = max(2, min(16, M))
    symbol_rate = max(0.1, symbol_rate)
    sps = max(10, sps)
    num_symbols = max(1, num_symbols)

    rng = np.random.default_rng(42)

    # Generate random symbols
    symbol_indices = rng.integers(0, M, num_symbols)

    # Generate equally spaced bipolar PAM levels
    levels = np.arange(M) * 2 - (M - 1)
    levels = levels / (M - 1) * amplitude

    # Map symbols to amplitude levels
    symbol_amplitudes = levels[symbol_indices]

    # Rectangular pulse shaping
    signal = np.repeat(symbol_amplitudes, sps)

    # Generate time axis
    fs = symbol_rate * sps
    time = np.arange(len(signal)) / fs

    # Original message waveform
    message = signal.copy()

    # Add channel noise
    noise = rng.normal(0, noise_amp, len(signal))
    received_signal = signal + noise

    # Normalize constellation levels
    constellation_data = [
        {"I": float(level), "Q": 0.0}
        for level in levels
    ]

    # Decimate all waveform arrays together
    max_points = 800
    stride = max(1, int(np.ceil(len(time) / max_points)))

    time = time[::stride]
    signal = received_signal[::stride]
    message = message[::stride]

    return {
        "time": time.astype(float).tolist(),
        "signal": signal.astype(float).tolist(),
        "message": message.astype(float).tolist(),
        "constellation_data": constellation_data
    }
