# Project Technical Overview: Interactive Communication Simulator

This document provides a comprehensive breakdown of the project's architecture, function calls, and data flow for presentation and documentation purposes.

---

## 🏗️ 1. High-Level Architecture

The project follows a **Client-Server Architecture** with a decoupled simulation engine:

- **Frontend**: Built with **React** and **Vite**. It handles user interaction, parameter control, and high-performance data visualization using **Recharts**.
- **Backend**: Built with **FastAPI**. It acts as a gateway, managing simulation requests and dynamically executing math scripts.
- **Simulation Engine**: A collection of standalone **Python scripts** using **NumPy**. These scripts are executed in isolated processes for maximum modularity.

---

## 🔄 2. The Core Data Flow

When a user interacts with the application, the following sequence occurs:

1. **Discovery Phase**: 
   - Frontend calls `GET /api/signals/list`.
   - Backend scans the `backend/simulations/` directory for `.py` files and returns a list to populate the UI tabs.

2. **Schema Phase** (For Custom Simulations):
   - When a tab (e.g., QPSK) is clicked, Frontend calls `GET /api/signals/custom/{name}/schema`.
   - Backend imports the script and calls its `get_schema()` function.
   - Frontend receives JSON defining slider ranges and labels, then renders the control panel dynamically.

3. **Execution Phase**:
   - As a user moves a slider, the Frontend sends a `POST` request to `/api/signals/custom/{name}` containing the parameter dictionary.
   - Backend uses a **Python Subprocess** to execute the script's `execute(params)` function.
   - Results are captured from `stdout` as a JSON string.

4. **Visualization Phase**:
   - The Frontend parses the result, formats it for **Recharts**, and renders the Time-Domain waveform and I/Q Constellation scatter plot.

---

## 🛠️ 3. Key Functions & Logic

### Backend: `routers/signals.py`
- `list_simulations()`: Uses `os.listdir` to find simulation files. This makes the system "Plug-and-Play"—add a file, and it instantly works in the UI.
- `get_custom_schema(script_name)`: Uses a clever `subprocess.run` command to import the target script and print its schema to JSON. This prevents the main API from crashing if a simulation script has an error.
- `generate_custom_by_name(script_name, req)`: The "Engine". It passes the user's frontend parameters into the simulation's `execute` function.

### Simulation Scripts (e.g., `qpsk_simulation.py`)
- `get_schema()`: Returns a list of objects defining the "Control Knobs" (min, max, default).
- `execute(params)`: The "Brain".
  - **Vectorization**: Uses NumPy for fast array math (avoiding slow Python loops).
  - **Decimation**: Includes an "Anti-Lag" layer that downsamples signals to ~800 points if they are too long, ensuring the browser doesn't freeze during rendering.

---

## 📈 4. Visualizing the Call Stack

```mermaid
sequenceDiagram
    participant User
    participant Frontend (React)
    participant Backend (FastAPI)
    participant Script (NumPy)

    User->>Frontend: Clicks "QPSK" Tab
    Frontend->>Backend: GET /custom/qpsk/schema
    Backend->>Script: Run get_schema()
    Script-->>Backend: Return Slider Definitions
    Backend-->>Frontend: JSON Schema
    Frontend->>User: Render Sliders

    User->>Frontend: Adjusts Carrier Freq Slider
    Frontend->>Backend: POST /custom/qpsk {freq: 20, ...}
    Backend->>Script: Run execute({freq: 20})
    Script-->>Backend: Return Time & Signal Arrays
    Backend-->>Frontend: JSON Data (with Decimation)
    Frontend->>User: Update Recharts Waveform
```

---

## 🚀 5. Performance Optimizations

1. **NumPy Vectorization**: All signal math is performed on arrays at C-speed, not Python-speed.
2. **Subprocess Isolation**: If a simulation has an infinite loop or crash, the main API server remains alive and healthy.
3. **Lazy Loading**: Schemas are only fetched when a specific simulation is selected, reducing initial load time.
4. **JSON Decimation**: Large datasets are pruned before being sent over the network, reducing bandwidth and browser CPU usage.

---

## 🎯 6. Presentation Talking Points

- **Modularity**: "Our system is entirely modular. You can add a new modulation technique by simply writing a Python script; the UI builds itself automatically."
- **Scalability**: "By using FastAPI and Subprocesses, the backend can handle complex simulations without blocking the main event loop."
- **Real-time Interaction**: "We use a debounced fetching mechanism in React to ensure that as you move a slider, the graph updates smoothly without overloading the server."
