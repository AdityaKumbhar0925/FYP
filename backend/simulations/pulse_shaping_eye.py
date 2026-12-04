import numpy as np


def get_schema():
    return [
        {"name": "pam_order", "type": "range", "min": 2, "max": 4, "step": 2, "default": 2, "label": "PAM Order (2 or 4)"},
        {"name": "rolloff", "type": "range", "min": 0.0, "max": 1.0, "step": 0.05, "default": 0.35, "label": "Roll-off Factor (α)"},
        {"name": "num_symbols", "type": "range", "min": 50, "max": 300, "step": 10, "default": 120, "label": "Number of Symbols"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 30, "step": 1, "default": 15, "label": "SNR (dB)"},
        {"name": "sps", "type": "range", "min": 8, "max": 32, "step": 4, "default": 16, "label": "Samples per Symbol"},
        {"name": "filter_span", "type": "range", "min": 4, "max": 16, "step": 2, "default": 8, "label": "Filter Span (symbols)"}
    ]


def raised_cosine(t_norm, beta):
    """
    Compute the raised cosine pulse shape h(t).
    t_norm: time array normalized to symbol period (t / T_sym)
    beta:   roll-off factor (0 = sinc, 1 = full roll-off)

    Formula (Haykin, Sec 6.5):
        h(t) = sinc(t/T) * cos(pi*beta*t/T) / (1 - (2*beta*t/T)^2)
    with special handling at the singularities t=0 and t = +/- T/(2*beta).
    """
    rc = np.zeros_like(t_norm, dtype=float)

    for i in range(len(t_norm)):
        ti = t_norm[i]

        if abs(ti) < 1e-12:
            # At origin: limit gives h(0) = 1
            rc[i] = 1.0

        elif beta > 0 and abs(abs(2.0 * beta * ti) - 1.0) < 1e-8:
            # Singularity at t = +/- T/(2*beta)
            # L'Hopital gives: (pi/4) * sinc(1/(2*beta))
            rc[i] = (np.pi / 4.0) * np.sinc(1.0 / (2.0 * beta))

        else:
            denom = 1.0 - (2.0 * beta * ti) ** 2
            rc[i] = np.sinc(ti) * np.cos(np.pi * beta * ti) / denom

    return rc


def execute(params):
    # ─── Extract Parameters ───────────────────────────────────
    M       = int(params.get("pam_order", 2))
    alpha   = float(params.get("rolloff", 0.35))
    N_sym   = int(params.get("num_symbols", 120))
    snr_db  = float(params.get("snr_db", 15))
    sps     = int(params.get("sps", 16))
    span    = int(params.get("filter_span", 8))

    # ─── Generate Random PAM Symbols ──────────────────────────
    if M <= 2:
        # Binary PAM: {-1, +1}
        symbols = 2.0 * np.random.randint(0, 2, N_sym) - 1.0
    else:
        # 4-PAM: {-3, -1, +1, +3} normalized to unit avg energy
        levels = np.array([-3.0, -1.0, 1.0, 3.0])
        symbols = levels[np.random.randint(0, 4, N_sym)]
        symbols = symbols / np.sqrt(np.mean(levels ** 2))

    # ─── Design Raised Cosine Filter ──────────────────────────
    num_taps = span * sps + 1
    t_filt = np.arange(-(num_taps // 2), num_taps // 2 + 1) / float(sps)
    rc_filter = raised_cosine(t_filt, alpha)

    # Normalize filter to unit energy
    rc_filter = rc_filter / np.sqrt(np.sum(rc_filter ** 2))

    # ─── Upsample and Pulse Shape ─────────────────────────────
    upsampled = np.zeros(N_sym * sps)
    upsampled[::sps] = symbols

    # Convolution with raised cosine (this IS the Nyquist shaping)
    tx_signal = np.convolve(upsampled, rc_filter, mode='same')

    # ─── AWGN Channel ────────────────────────────────────────
    sig_power = np.mean(tx_signal ** 2)
    snr_linear = 10.0 ** (snr_db / 10.0)
    noise_std = np.sqrt(sig_power / snr_linear)
    noise = noise_std * np.random.randn(len(tx_signal))
    rx_signal = tx_signal + noise

    # ─── Construct Eye Diagram Traces ─────────────────────────
    # Each trace covers 2 symbol periods (2*sps samples)
    # Stepping by 1 symbol period creates the classic eye overlay
    window = 2 * sps
    skip = (span // 2) * sps     # skip filter transient at edges
    max_traces = 60

    traces = []
    for start in range(skip, len(rx_signal) - window - skip, sps):
        segment = rx_signal[start : start + window]
        traces.append(segment.tolist())
        if len(traces) >= max_traces:
            break

    # Normalized time axis for one eye window (0 to 2 symbol periods)
    eye_time = np.linspace(0.0, 2.0, window).tolist()

    # ─── Pulse Shape Data (for display) ──────────────────────
    pulse_time = t_filt.tolist()
    pulse_amp = rc_filter.tolist()

    # ─── Decimation for full waveform chart ──────────────────
    t_full = np.arange(len(rx_signal)) / float(sps)
    if len(t_full) > 800:
        dec = len(t_full) // 800
        t_dec = t_full[::dec]
        rx_dec = rx_signal[::dec]
    else:
        t_dec = t_full
        rx_dec = rx_signal

    return {
        "time": t_dec.tolist(),
        "signal": rx_dec.tolist(),
        "eye_diagram_data": {
            "eye_time": eye_time,
            "traces": traces
        },
        "pulse_shape_data": {
            "time": pulse_time,
            "amplitude": pulse_amp
        }
    }
