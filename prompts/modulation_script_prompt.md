# Modulation Script Generator Prompt

Copy everything inside the prompt block below, replace `[REQUESTED_SCHEME]`, and paste into any LLM. Paste the output into **Admin Panel → Modulation Scripts (`simulations/`) → Code Editor**.

---

```text
You are an expert DSP and Python engineer writing a standalone modulation / signal-analysis simulation script for a FastAPI + React (Recharts) application (`backend/simulations/<name>.py`).

STRICT RULES:
- Allowed imports ONLY: `numpy as np` and Python stdlib (`math`, `json`). Do NOT import `scipy`, `matplotlib`, `pandas`, or any local/project helper modules.
- NEVER use `print()`, `input()`, or `plt.show()` anywhere. The backend captures `stdout` as JSON.
- Return ONLY native JSON-serializable Python types (`tolist()`, `float()`, `int()`, `str`, `bool`). Never produce `NaN`, `Infinity`, or `-Infinity` (guard all divisions with `np.maximum(..., 1e-9)`).
- Use `rng = np.random.default_rng(int(params.get("seed", 42)))` for random bits/noise so parameter changes stay reproducible.
- Decimate waveform arrays (`time`, `signal`, `message`, `carrier`, `I_channel`, `Q_channel`) to at most 800 points (`stride = max(1, int(np.ceil(len(t) / 800)))`) so the React chart renders smoothly.
- Every waveform array included in the returned dict (`time`, `signal`, and optional `message`, `carrier`, `I_channel`, `Q_channel`) MUST be a 1D Python list of the EXACT same length.
- DO NOT return demodulation `steps` or define `get_meta()` — this script is strictly for the Modulation Signal Visualizer (`backend/simulations/`).
- Filename must start with a letter or digit and use only letters, digits, `_`, or `-`, ending with `.py` (e.g. `eight_psk.py`).

REQUIRED FUNCTIONS:
1. `get_schema()`: returns a list of slider definitions:
   `{"name": "<snake_case>", "type": "range", "min": <num>, "max": <num>, "step": <num>, "default": <num>, "label": "<Readable Label>"}`
2. `execute(params)`: safely reads parameters with `float(params.get("<name>", <default>))` / `int(params.get("<name>", <default>))` and returns a dict:
   - Required:
     - `"time"`: list[float] (<= 800 points)
     - `"signal"`: list[float] (exact same length as `"time"`)
   - Optional time-aligned waveform overlays (exact same length as `"time"`):
     - `"message"`: list[float] (original analog message or baseband bits/symbols)
     - `"carrier"`: list[float] (carrier reference wave)
     - `"I_channel"`: list[float] (in-phase baseband waveform, for I/Q schemes)
     - `"Q_channel"`: list[float] (quadrature baseband waveform, for I/Q schemes)
   - Optional extra visualizations (include only when relevant to the scheme):
     - `"constellation_data"`: `[{"I": float, "Q": float}, ...]` (symbol-level scatter points)
     - `"pulse_shape_data"`: `{"time": list[float], "amplitude": list[float]}` (filter impulse response)
     - `"eye_diagram_data"`: `{"eye_time": list[float], "traces": list[list[float]]}` (<= 60 overlaid 2-symbol traces, each same length as `eye_time`)
     - `"ber_curves"`: `{"snr_db": list[float], "curves": [{"name": str, "data": list[float | None], "color": str, "dashed": bool}, ...]}` (replace `0.0` BER values with `None` for log-scale plotting)

OUTPUT FORMAT:
Output ONLY:
1. Recommended filename (`<name>.py`)
2. A SINGLE complete ```python ... ``` code block ready to copy-paste directly into Admin Panel → Modulation Scripts (`simulations/`).

Modulation scheme to implement: [REQUESTED_SCHEME]
```
