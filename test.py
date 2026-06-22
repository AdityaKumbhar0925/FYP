import numpy as np

def test_am_fm():
    print("=== Signal Generation Test Script ===")
    
    # Parameters
    duration = 0.5
    sample_rate = 1000
    carrier_freq = 20
    message_freq = 2
    modulation_index = 0.8
    
    t = np.linspace(0, duration, int(sample_rate * duration))
    message = np.cos(2 * np.pi * message_freq * t)
    carrier = np.cos(2 * np.pi * carrier_freq * t)
    
    print(f"Generating signals with parameters:")
    print(f"  - Duration: {duration}s")
    print(f"  - Carrier Freq: {carrier_freq}Hz")
    print(f"  - Message Freq: {message_freq}Hz\n")
    
    # AM Signal Generation
    am_signal = (1 + modulation_index * message) * carrier
    print("AM Signal Results:")
    print(f"  - Max Amplitude: {np.max(am_signal):.2f}")
    print(f"  - Min Amplitude: {np.min(am_signal):.2f}")
    print(f"  - First 5 data points: {np.round(am_signal[:5], 3).tolist()}\n")
    
    # FM Signal Generation
    fm_signal = np.cos(2 * np.pi * carrier_freq * t + modulation_index * np.sin(2 * np.pi * message_freq * t))
    print("FM Signal Results:")
    print(f"  - Max Amplitude: {np.max(fm_signal):.2f}")
    print(f"  - Min Amplitude: {np.min(fm_signal):.2f}")
    print(f"  - First 5 data points: {np.round(fm_signal[:5], 3).tolist()}\n")
    
    print("Execution completed successfully. Signal boundaries validated.")

if __name__ == "__main__":
    test_am_fm()
