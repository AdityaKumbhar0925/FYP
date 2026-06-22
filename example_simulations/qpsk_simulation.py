import numpy as np

def get_schema():
    return [
        {"name": "duration", "type": "range", "min": 0.1, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
        {"name": "carrier_freq", "type": "range", "min": 1, "max": 100, "step": 1, "default": 20, "label": "Carrier Frequency (Hz)"},
        {"name": "symbol_rate", "type": "range", "min": 1, "max": 20, "step": 1, "default": 5, "label": "Symbol Rate (sps)"},
        {"name": "noise_level", "type": "range", "min": 0.0, "max": 0.5, "step": 0.05, "default": 0.1, "label": "Channel Noise"}
    ]

def execute(params):
    duration = float(params.get("duration", 1.0))
    carrier_freq = float(params.get("carrier_freq", 20))
    symbol_rate = float(params.get("symbol_rate", 5))
    noise_level = float(params.get("noise_level", 0.1))
    sample_rate = 1000

    t = np.linspace(0, duration, int(sample_rate * duration))
    
    num_symbols = int(duration * symbol_rate)
    if num_symbols == 0: num_symbols = 1
    
    # Generate pure random symbols for realistic scatter maps
    raw_symbols = np.random.randint(0, 4, num_symbols)
    symbols_stretched = np.repeat(raw_symbols, int(sample_rate / symbol_rate))
    
    if len(symbols_stretched) < len(t):
        symbols_stretched = np.pad(symbols_stretched, (0, len(t) - len(symbols_stretched)), 'edge')
    else:
        symbols_stretched = symbols_stretched[:len(t)]
    
    phases = [np.pi/4, 3*np.pi/4, 5*np.pi/4, 7*np.pi/4]
    phase_mapped = np.array([phases[s] for s in symbols_stretched])
    
    # Create distinct constellation coordinates via unique discrete evaluation plus channel noise
    unique_phases = np.array([phases[s] for s in raw_symbols])
    noisy_I = np.cos(unique_phases) + np.random.normal(0, noise_level, len(unique_phases))
    noisy_Q = np.sin(unique_phases) + np.random.normal(0, noise_level, len(unique_phases))
    constellation_data = [{"I": float(noisy_I[i]), "Q": float(noisy_Q[i])} for i in range(len(unique_phases))]
    
    I_channel = np.cos(phase_mapped)
    Q_channel = np.sin(phase_mapped)
    qpsk_signal = np.cos(2 * np.pi * carrier_freq * t + phase_mapped)

    return {
        "time": t.tolist(),
        "signal": qpsk_signal.tolist(),
        "Message": symbols_stretched.tolist(), 
        "I_channel": I_channel.tolist(),
        "Q_channel": Q_channel.tolist(),
        "constellation_data": constellation_data
    }
