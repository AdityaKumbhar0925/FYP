import numpy as np

def get_schema():
    return [
        {"name": "num_subcarriers", "type": "range", "min": 8, "max": 128, "step": 1, "default": 32, "label": "Number of Subcarriers"},
        {"name": "symbol_count", "type": "range", "min": 1, "max": 20, "step": 1, "default": 5, "label": "OFDM Symbols"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 30, "step": 1, "default": 20, "label": "SNR (dB)"},
        {"name": "cp_len", "type": "range", "min": 0, "max": 32, "step": 1, "default": 8, "label": "Cyclic Prefix Length"}
    ]

def execute(params):
    # Extract parameters
    N = int(params.get("num_subcarriers", 32))
    symbols = int(params.get("symbol_count", 5))
    snr_db = float(params.get("snr_db", 20))
    cp_len = int(params.get("cp_len", 8))

    # Time axis
    total_samples = symbols * (N + cp_len)
    t = np.arange(total_samples)

    # Generate random QPSK symbols
    bits = np.random.randint(0, 2, (symbols, N * 2))
    I = 2 * bits[:, 0::2] - 1
    Q = 2 * bits[:, 1::2] - 1
    qpsk_symbols = (I + 1j * Q) / np.sqrt(2)

    ofdm_time = []

    for sym in qpsk_symbols:
        # IFFT (OFDM modulation)
        ifft_data = np.fft.ifft(sym)

        # Add cyclic prefix
        cp = ifft_data[-cp_len:]
        ofdm_symbol = np.concatenate([cp, ifft_data])

        ofdm_time.extend(ofdm_symbol)

    ofdm_time = np.array(ofdm_time)

    # Add AWGN noise
    signal_power = np.mean(np.abs(ofdm_time)**2)
    snr_linear = 10**(snr_db / 10)
    noise_power = signal_power / snr_linear
    noise = np.sqrt(noise_power / 2) * (np.random.randn(len(ofdm_time)) + 1j*np.random.randn(len(ofdm_time)))
    rx_signal = ofdm_time + noise

    # Constellation (take first symbol after CP removal)
    start = cp_len
    end = cp_len + N
    received_symbol = rx_signal[start:end]
    fft_data = np.fft.fft(received_symbol)

    constellation = [{"I": float(np.real(x)), "Q": float(np.imag(x))} for x in fft_data]

    return {
        "time": t.tolist(),
        "signal": np.real(rx_signal).tolist(),
        "I_channel": np.real(rx_signal).tolist(),
        "Q_channel": np.imag(rx_signal).tolist(),
        "constellation_data": constellation
    }