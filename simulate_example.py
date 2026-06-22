import numpy as np
import sys
import json

def run_simulation(params):
    # Extract the parameters passed dynamically by the React Admin Panel
    duration = params.get('duration', 0.5)
    sample_rate = params.get('sample_rate', 1000)
    carrier_freq = params.get('carrier_freq', 20)
    message_freq = params.get('message_freq', 2)
    modulation_index = params.get('modulation_index', 0.8)
    
    # 1. Create the time array based on duration & sample_rate
    t = np.linspace(0, duration, int(sample_rate * duration))
    
    # 2. Derive message and carrier components
    message = np.cos(2 * np.pi * message_freq * t)
    carrier = np.cos(2 * np.pi * carrier_freq * t)
    
    # 3. Calculate your custom AM signal
    am_signal = (1 + modulation_index * message) * carrier
    
    # 4. Output the results as a clean JSON literal 
    # If the output strictly starts with valid JSON keys "time" and "signal",
    # the frontend Admin portal will capture it and graph it automatically!
    
    output_dict = {
        "time": t.tolist(),
        "signal": am_signal.tolist()
    }
    
    # Printing the json dumps standard out passes it perfectly to the UI
    print(json.dumps(output_dict))

if __name__ == "__main__":
    # The FastApi backend passes the React UI slider configuration as a JSON string argument.
    if len(sys.argv) > 1:
        try:
            params = json.loads(sys.argv[1])
            run_simulation(params)
        except Exception as e:
            # If JSON parsing fails or something goes wrong, we can return the error.
            print(json.dumps({"error": str(e)}))
    else:
        # Default fallback
        run_simulation({})
