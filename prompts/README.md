# LLM Script Generation Prompts

Use these prompts with any LLM (Gemini, ChatGPT, Claude, etc.) to generate ready-to-paste Python scripts for **CommLearn**.

## Files in This Folder

- **[combined_mod_demod_prompt.md](./combined_mod_demod_prompt.md)**: Generates **both** a Modulation script (`backend/simulations/`) and a matching Step-by-Step Demodulation script (`backend/demodulations/`) in one shot.
- **[modulation_script_prompt.md](./modulation_script_prompt.md)**: Generates only a Modulation / Signal Analysis script for `backend/simulations/`.
- **[demodulation_script_prompt.md](./demodulation_script_prompt.md)**: Generates only a Step-by-Step Demodulation script for `backend/demodulations/`.

## Important: Keep the Two Categories Separate

- **Modulation Scripts (`backend/simulations/`)** must return `time` and `signal` arrays (plus optional `message`, `carrier`, `I_channel`, `Q_channel`, `constellation_data`, `pulse_shape_data`, `eye_diagram_data`, `ber_curves`).
- **Demodulation Scripts (`backend/demodulations/`)** must return `steps` (pipeline stages) and `metrics` (plus `get_meta()`).
- Never publish a `steps`-only demodulation script inside **Modulation Scripts (`simulations/`)**, or a waveform-only modulation script inside **Demodulation Scripts (`demodulations/`)**.
- Filenames must start with a letter or digit and contain only letters, digits, `_`, or `-`, ending in `.py` (e.g., `eight_psk.py`).

## How to Add Generated Scripts to the Website

1. Copy the prompt from `combined_mod_demod_prompt.md` (or one of the single-script prompts).
2. Replace `[REQUESTED_SCHEME]` at the bottom with the scheme you want (e.g., `8-PSK`, `SSB-AM`, `DPSK`, `OQPSK`, `64-QAM`, `DSSS-BPSK`, or `M-PAM`).
3. Switch to **Admin Mode** in the navbar and open **Admin Panel**.
4. **Add the Modulation script**:
   - Select **Modulation Scripts (`simulations/`)** → **Code Editor**, enter the filename (e.g., `eight_psk.py`), and paste Script 1.
   - Click **Test Script** to verify output and preview the waveform, **Save Draft** to store without exposing it yet, or **Publish** to make it live in the **Signal Visualizer**.
5. **Add the Demodulation script**:
   - Select **Demodulation Scripts (`demodulations/`)** → **Code Editor**, enter the filename (e.g., `eight_psk.py`), and paste Script 2.
   - Click **Test Script** to preview every receiver stage, then click **Publish** to make it live in the **Demodulator**.
6. You can click **Unpublish** anytime in **Admin Panel → Scripts in Folder** to hide a script from students without deleting its file.
