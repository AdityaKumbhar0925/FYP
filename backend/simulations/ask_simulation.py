import numpy as np

def get_schema():
    return [
        {"name": "duration", "type": "range", "min": 0.1, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
        {"name": "carrier_freq", "type": "range", "min": 1, "max": 100, "step": 1, "default": 20, "label": "Carrier Frequency (Hz)"},
        {"name": "bit_rate", "type": "range", "min": 1, "max": 20, "step": 1, "default": 5, "label": "Bit Rate (bps)"},
        {"name": "amplitude", "type": "range", "min": 0.1, "max": 5.0, "step": 0.1, "default": 1.0, "label": "Amplitude (V)"}
    ]

def execute(params):
    duration = float(params.get("duration", 1.0))
    carrier_freq = float(params.get("carrier_freq", 20))
    bit_rate = float(params.get("bit_rate", 5))
    amplitude = float(params.get("amplitude", 1.0))
    sample_rate = 1000

    t = np.linspace(0, duration, int(sample_rate * duration))
    # Generate binary message (square wave) representing digital data
    message = np.where(np.sin(2 * np.pi * bit_rate * t / 2) > 0, 1, 0)
    carrier = amplitude * np.cos(2 * np.pi * carrier_freq * t)
    
    # ASK signal (Multiplying Data signal by Carrier Signal)
    ask_signal = message * carrier

    return {
        "time": t.tolist(),
        "signal": ask_signal.tolist(), 
        "message": message.tolist(),
        "carrier": carrier.tolist()
    }
