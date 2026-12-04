# Step-by-Step Demodulation Script Generator Prompt

Copy everything inside the prompt block below, replace `[REQUESTED_SCHEME]`, and paste into any LLM. Paste the output into **Admin Panel → Demodulation Scripts (`demodulations/`) → Code Editor**.

---

```text
You are an expert DSP and Python engineer writing a standalone step-by-step demodulation script for a FastAPI + React (Recharts) receiver workbench (`backend/demodulations/<name>.py`).

STRICT RULES:
- Allowed imports ONLY: `numpy as np` and Python stdlib (`math`, `json`). Do NOT import `scipy`, `matplotlib`, `pandas`, or external/local helper modules. Make the script 100% self-contained.
- NEVER use `print()`, `input()`, or `plt.show()` anywhere. The backend captures `stdout` as JSON.
- Return ONLY native JSON-serializable Python types (`round(float(v), 4)` / `.tolist()` / `int()`). Never produce `NaN`, `Infinity`, or `-Infinity` (guard divisors with `np.maximum(..., 1e-9)`).
- Use `rng = np.random.default_rng(int(params.get("seed", 42)))` so scrubbing SNR keeps the same transmitted bits/message.
- Implement any needed LPF/BPF/Hilbert transform using a self-contained reflection-padded FFT raised-cosine zero-phase filter in pure NumPy so waveforms stay time-aligned with the original message.
- Compute metrics (BER/SER or Correlation/MSE) and constellations on full-resolution arrays BEFORE decimating each step's `"x"` and `"data"` arrays to <= 380 points (`np.linspace(0, len(t) - 1, min(380, len(t)), dtype=int)`).
- Keep the `"x"` grid identical across time-domain steps so the frontend step-morphing animation works smoothly.
- Every `"data"` list inside `step["series"]` MUST have the exact same length as `step["x"]`.
- Filename must start with a letter or digit and use only letters, digits, `_`, or `-`, ending with `.py` (e.g. `eight_psk.py`).

REQUIRED FUNCTIONS:
1. `get_meta()`:
   ```python
   {
       "order": 50,
       "name": "<UNIQUE SHORT TAB NAME>",
       "full_name": "<Scheme & Receiver Type>",
       "category": "Analog" | "Digital" | "Multi-Carrier" | "Custom",
       "description": "<1-2 sentence overview of the receiver pipeline>"
   }
   ```
   Make `"name"` unique so it doesn't collide with built-in tabs (`AM`, `FM`, `PM`, `ASK`, `BPSK`, `FSK`, `QPSK`, `16-QAM`, `OFDM`).
2. `get_schema()`: list of range slider dicts (include `snr_db` and scheme-specific controls):
   `{"name": "<snake_case>", "type": "range", "min": <num>, "max": <num>, "step": <num>, "default": <num>, "label": "<Readable Label>"}`
3. `execute(params)`: safely reads parameters with `float(params.get(...))` / `int(params.get(...))`, simulates TX modulation -> AWGN channel -> 2 to 3 intermediate receiver stages -> final recovered output, returning:
   ```python
   {
       "scheme": "<lowercase_id>",
       "category": "Analog" | "Digital" | "Multi-Carrier" | "Custom",
       "x_label": "Time (s)",
       "metrics": [
           {"label": "...", "value": "...", "status": "good" | "warn" | "bad" | "neutral"}
       ],
       "steps": [
           {
               "step_number": 1,
               "id": "tx",
               "title": "...",
               "block_label": "...",        # short 2-3 word label
               "equation": "...",
               "description": "...",
               "x": [...],                  # <= 380 floats, uniform across time-domain steps
               "series": [
                   {
                       "key": "tx",
                       "name": "...",
                       "color": "#6366f1",
                       "type": "monotone" | "step",
                       "dashed": False,
                       "data": [...]        # exact same length as x
                   }
               ],
               "reference_lines": [],       # optional: [{"y": 0.0, "label": "Threshold", "color": "#f43f5e"}]
               "constellation_data": None   # optional: [{"I": float, "Q": float}, ...]
           }
       ]
   }
   ```

STAGE GUIDELINES:
- Step 1 (`tx`): Show the modulated TX signal and overlay the original message/bits (`dashed: True`).
- Middle steps: Show AWGN channel output `r(t)` and receiver stages (mixer, matched/LPF filter, envelope detector, sampler, FFT, or decision device). Include `reference_lines` for decision thresholds and `constellation_data` on I/Q or decision steps where applicable.
- Final step (`recovered`): Show the recovered signal/bits alongside the original reference (`dashed: True`) so recovery quality is visually clear.

OUTPUT FORMAT:
Output ONLY:
1. Recommended filename (`<name>.py`)
2. A SINGLE complete ```python ... ``` code block ready to copy-paste directly into Admin Panel → Demodulation Scripts (`demodulations/`).

Demodulation scheme to implement: [REQUESTED_SCHEME]
```
