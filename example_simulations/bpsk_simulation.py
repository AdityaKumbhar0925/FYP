import numpy as np

def get_schema():
    return [
        {"name": "duration", "type": "range", "min": 0.1, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
        {"name": "carrier_freq", "type": "range", "min": 1, "max": 100, "step": 1, "default": 20, "label": "Carrier Frequency (Hz)"},
        {"name": "bit_rate", "type": "range", "min": 1, "max": 20, "step": 1, "default": 5, "label": "Bit Rate (bps)"}
    ]

def execute(params):
    duration = float(params.get("duration", 1.0))
    carrier_freq = float(params.get("carrier_freq", 20))
    bit_rate = float(params.get("bit_rate", 5))
    sample_rate = 1000

    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # Generate binary message (square wave) representing digital data
    message_binary = np.where(np.sin(2 * np.pi * bit_rate * t / 2) > 0, 1, 0)
    
    # For Phase Shift, map 0 to -1 and 1 to 1 (polar format)
    polar_message = (message_binary * 2) - 1
    
    # High frequency carrier
    carrier = np.cos(2 * np.pi * carrier_freq * t)
    
    # BPSK signal
    bpsk_signal = polar_message * carrier

    return {
        "time": t.tolist(),
        "signal": bpsk_signal.tolist(),
        "message": message_binary.tolist(),
        "carrier": carrier.tolist()
    }
