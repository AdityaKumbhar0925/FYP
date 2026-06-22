import numpy as np

def get_schema():
    return [
        {"name": "duration", "type": "range", "min": 0.1, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
        {"name": "carrier_freq", "type": "range", "min": 1, "max": 100, "step": 1, "default": 20, "label": "Carrier Frequency (Hz)"},
        {"name": "message_freq", "type": "range", "min": 1, "max": 50, "step": 1, "default": 2, "label": "Message Frequency (Hz)"},
        {"name": "modulation_index", "type": "range", "min": 0.1, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Modulation Index"}
    ]

def execute(params):
    duration = float(params.get("duration", 1.0))
    carrier_freq = float(params.get("carrier_freq", 20))
    message_freq = float(params.get("message_freq", 2))
    modulation_index = float(params.get("modulation_index", 1.0))
    sample_rate = 1000

    t = np.linspace(0, duration, int(sample_rate * duration))
    message = np.cos(2 * np.pi * message_freq * t)
    carrier = np.cos(2 * np.pi * carrier_freq * t)
    am_signal = (1 + modulation_index * message) * carrier

    return {
        "time": t.tolist(),
        "am_signal": am_signal.tolist()
    }
