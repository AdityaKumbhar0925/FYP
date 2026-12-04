# Combined Modulation + Demodulation Script Generator Prompt

Copy everything inside the prompt block below, replace `[REQUESTED_SCHEME]` at the bottom, and paste into any LLM.

---

```text
You are an expert Digital Signal Processing (DSP) and Python developer building plugins for an interactive FastAPI + React (Recharts) communication simulator.

Generate TWO completely self-contained Python scripts for the communication scheme specified at the end:
1. **SCRIPT 1 — Modulation Script** (for `backend/simulations/<name>.py`, shown in **Signal Visualizer**)
2. **SCRIPT 2 — Step-by-Step Demodulation Script** (for `backend/demodulations/<name>.py`, shown in **Demodulator**)

STRICT TECHNICAL RULES (MUST FOLLOW ALL):
- **Allowed imports ONLY**: `numpy as np` and Python standard library (`math`, `json`). DO NOT import `scipy`, `matplotlib`, `sklearn`, `pandas`, or any local/project helper modules. Every script must be 100% standalone.
- **No stdout pollution**: NEVER use `print()`, `input()`, or `plt.show()` anywhere in the code. The backend captures `stdout` as JSON.
- **Strict JSON safety**: Every returned value must be native Python `float`, `int`, `str`, `bool`, `list`, `dict`, or `None` (convert NumPy arrays with `.tolist()` and scalars with `float()` / `int()`). Never produce `NaN`, `Infinity`, or `-Infinity` (guard all divisions with `np.maximum(..., 1e-9)`).
- **Reproducibility**: Use `rng = np.random.default_rng(int(params.get("seed", 42)))` for random bits/noise so adjusting SNR keeps the underlying message consistent.
- **Zero-phase filtering (when LPF/BPF/Hilbert is needed)**: Implement a self-contained reflection-padded FFT raised-cosine filter in pure NumPy so recovered signals have zero group delay and align cleanly with the original message.
- **Parameter schema format**: Both scripts must define `get_schema()` returning a list of range sliders:
  `{"name": "<snake_case>", "type": "range", "min": <num>, "max": <num>, "step": <num>, "default": <num>, "label": "<Readable Label>"}`
  Always cast parameters in `execute(params)` with `float(params.get(...))` or `int(params.get(...))` using sensible defaults.
- **Valid filename**: Must start with a letter or digit and contain only letters, digits, `_`, or `-`, ending in `.py` (e.g., `eight_psk.py`).

======================================================================
CONTRACT FOR SCRIPT 1: MODULATION (`backend/simulations/<name>.py`)
======================================================================
DO NOT define `get_meta()` or return `"steps"` in Script 1 — Script 1 is strictly for the Signal Visualizer.
Must define:
1. `get_schema() -> list[dict]`
2. `execute(params: dict) -> dict`

Required return dictionary keys for `execute(params)`:
- `"time"`: 1D list of floats (decimated to <= 800 points).
- `"signal"`: 1D list of floats (the modulated passband/time waveform, exact same length as `"time"`).

Optional keys (include whichever apply to the scheme):
- Time-aligned waveform arrays (exact same length as `"time"`):
  - `"message"`: 1D list of floats (original analog message or baseband bits/symbols).
  - `"carrier"`: 1D list of floats (carrier reference wave).
  - `"I_channel"`: 1D list of floats (in-phase baseband component, for I/Q schemes).
  - `"Q_channel"`: 1D list of floats (quadrature baseband component, for I/Q schemes).
- Extra visual panels:
  - `"constellation_data"`: list of `{"I": float, "Q": float}` dicts at symbol level (for PAM/PSK/QAM/OFDM schemes).
  - `"pulse_shape_data"`: `{"time": list[float], "amplitude": list[float]}` (for pulse-shaping schemes).
  - `"eye_diagram_data"`: `{"eye_time": list[float], "traces": list[list[float]]}` (<= 60 traces, each same length as `eye_time`).
  - `"ber_curves"`: `{"snr_db": list[float], "curves": [{"name": str, "data": list[float | None], "color": str, "dashed": bool}, ...]}` (replace `0.0` BER with `None` for log-scale plotting).

======================================================================
CONTRACT FOR SCRIPT 2: DEMODULATION (`backend/demodulations/<name>.py`)
======================================================================
Must define:
1. `get_meta() -> dict`:
   ```python
   {
       "order": 50,
       "name": "<UNIQUE SHORT TAB NAME, e.g. 8-PSK>",
       "full_name": "<Full Scheme & Receiver Name>",
       "category": "Analog" | "Digital" | "Multi-Carrier" | "Custom",
       "description": "<1-2 sentence summary of the receiver pipeline.>"
   }
   ```
   Use a unique `"name"` that doesn't collide with built-in tabs (`AM`, `FM`, `PM`, `ASK`, `BPSK`, `FSK`, `QPSK`, `16-QAM`, `OFDM`).
2. `get_schema() -> list[dict]` (include `snr_db` slider and scheme parameters).
3. `execute(params: dict) -> dict` simulating the FULL transmitter -> AWGN channel -> step-by-step demodulator pipeline (4 to 6 clear stages):

Required return dictionary structure for `execute(params)`:
```python
{
    "scheme": "<lowercase_id>",
    "category": "Analog" | "Digital" | "Multi-Carrier" | "Custom",
    "x_label": "Time (s)",
    "metrics": [
        # Include 2-4 concise metrics. status must be "good", "warn", "bad", or "neutral".
        # For Analog: Message Correlation (%), Reconstruction MSE, Channel SNR (dB)
        # For Digital: Bit Error Rate (BER), Bit Errors ("k / N"), Symbol Error Rate (optional), Channel SNR (dB)
        {"label": "...", "value": "...", "status": "good"}
    ],
    "steps": [
        {
            "step_number": 1,               # sequential 1..N
            "id": "tx",                     # unique lowercase id
            "title": "Transmitted Signal",
            "block_label": "TX Modulated",  # short 2-3 word label for pipeline block
            "equation": "s(t) = ...",       # concise formula
            "description": "...",           # 1-2 sentence explanation of this stage
            "x": [...],                     # 1D list of floats, decimated to <= 380 points
            "series": [
                {
                    "key": "tx",            # unique key within this step
                    "name": "Modulated s(t)",
                    "color": "#6366f1",     # hex color (#6366f1, #14b8a6, #f59e0b, #ec4899, #8b5cf6, #10b981, #f43f5e)
                    "type": "monotone",     # "monotone" for smooth waves, "step" for discrete bits/symbols
                    "dashed": False,        # True for original reference overlays
                    "data": [...]           # 1D list of floats, EXACT same length as "x"
                }
            ],
            "reference_lines": [],          # optional: [{"y": 0.0, "label": "Threshold", "color": "#f43f5e"}]
            "constellation_data": None      # optional on constellation/FFT steps: [{"I": float, "Q": float}, ...]
        }
    ]
}
```
Important for smooth UI morphing in Script 2:
- Keep the `"x"` array grid identical across all time-domain steps (decimated to <= 380 points using `np.linspace(0, len(t) - 1, min(380, len(t)), dtype=int)`).
- Compute BER / SER / MSE / correlation and constellation points on the **un-decimated** full-resolution arrays BEFORE decimating `"x"` and `"series"` for display.
- In Step 1, include the modulated signal plus the original message/bits as a dashed overlay.
- In the final step, include the recovered signal/bits overlaid with the original reference (`dashed: True`) so recovery accuracy is visually obvious.

OUTPUT FORMAT:
Return ONLY:
1. Recommended filename (e.g., `eight_psk.py`)
2. A single ```python ... ``` code block for **SCRIPT 1 (Modulation)** — paste into Admin Panel → Modulation Scripts (`simulations/`)
3. A single ```python ... ``` code block for **SCRIPT 2 (Demodulation)** — paste into Admin Panel → Demodulation Scripts (`demodulations/`)
Do not split a script across multiple code blocks and do not add extra commentary outside the headings.

Scheme to implement: [REQUESTED_SCHEME]
```
