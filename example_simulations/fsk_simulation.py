import numpy as np

def get_schema():
    return [
        {"name": "duration", "type": "range", "min": 0.1, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
        {"name": "freq_0", "type": "range", "min": 1, "max": 100, "step": 1, "default": 10, "label": "Zero Freq (Hz)"},
        {"name": "freq_1", "type": "range", "min": 1, "max": 100, "step": 1, "default": 30, "label": "One Freq (Hz)"},
        {"name": "bit_rate", "type": "range", "min": 1, "max": 20, "step": 1, "default": 5, "label": "Bit Rate (bps)"}
    ]

def execute(params):
    duration = float(params.get("duration", 1.0))
    freq_0 = float(params.get("freq_0", 10))
    freq_1 = float(params.get("freq_1", 30))
    bit_rate = float(params.get("bit_rate", 5))
    sample_rate = 1000

    t = np.linspace(0, duration, int(sample_rate * duration))
    # Generate binary message representing digital data
    message = np.where(np.sin(2 * np.pi * bit_rate * t / 2) > 0, 1, 0)
    
    # FSK signal jumps between freq_0 and freq_1
    carrier_0 = np.cos(2 * np.pi * freq_0 * t)
    carrier_1 = np.cos(2 * np.pi * freq_1 * t)
    
    fsk_signal = np.where(message == 1, carrier_1, carrier_0)

    return {
        "time": t.tolist(),
        "signal": fsk_signal.tolist(),
        "message": message.tolist()
    }
