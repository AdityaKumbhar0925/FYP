import numpy as np
from _dsp_utils import add_awgn, analog_metrics, analytic_signal, step_payload, zero_phase_bpf, zero_phase_lpf


def get_meta():
    return {
        "order": 2,
        "name": "FM",
        "full_name": "Frequency Modulation (Quadrature Discriminator)",
        "category": "Analog",
        "description": "Strips amplitude noise using a bandpass limiter, differentiates instantaneous phase to extract frequency deviation, and low-pass filters to recover the message.",
    }


def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 15, "max": 80, "step": 1, "default": 30, "label": "Carrier Frequency (Hz)"},
        {"name": "message_freq", "type": "range", "min": 0.5, "max": 6, "step": 0.5, "default": 2, "label": "Message Frequency (Hz)"},
        {"name": "modulation_index", "type": "range", "min": 0.5, "max": 8, "step": 0.5, "default": 3.0, "label": "Modulation Index (β)"},
        {"name": "snr_db", "type": "range", "min": 0, "max": 40, "step": 1, "default": 20, "label": "Channel SNR (dB)"},
        {"name": "lpf_cutoff", "type": "range", "min": 1, "max": 20, "step": 0.5, "default": 5, "label": "LPF Cutoff (Hz)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    fc = float(params.get("carrier_freq", 30))
    fm = float(params.get("message_freq", 2))
    beta = float(params.get("modulation_index", 3.0))
    snr_db = float(params.get("snr_db", 20))
    lpf_fc = float(params.get("lpf_cutoff", 5))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1600.0, (fc + (beta + 2) * fm) * 20.0)
    t = np.linspace(0.0, dur, int(round(fs * dur)), endpoint=False)
    m = np.cos(2 * np.pi * fm * t)
    tx = np.cos(2 * np.pi * fc * t + beta * np.sin(2 * np.pi * fm * t))
    rx = add_awgn(tx, snr_db, rng)

    carson_bw = max(2.0 * (beta + 1.0) * fm, 8.0)
    rx_bpf = zero_phase_bpf(rx, fs, fc - carson_bw * 0.7, fc + carson_bw * 0.7)
    z = analytic_signal(rx_bpf)
    z_lim = z / np.maximum(np.abs(z), 1e-6)
    limited_rf = np.real(z_lim)

    z_bb = z_lim * np.exp(-1j * 2 * np.pi * fc * t)
    inst_phase = np.unwrap(np.angle(z_bb))
    dphi_dt = np.gradient(inst_phase, 1.0 / fs)
    delta_f = max(beta * fm, 1e-6)
    raw_disc = dphi_dt / (2.0 * np.pi * delta_f)

    recovered = zero_phase_lpf(raw_disc, fs, lpf_fc)
    recovered = recovered - np.mean(recovered)

    steps = [
        step_payload(
            1, "tx", "Transmitted FM Signal", "TX Modulated",
            "s(t) = cos(2π f_c t + β·sin(2π f_m t))",
            "Instantaneous carrier frequency compresses and expands in proportion to the message amplitude.",
            t,
            [
                {"key": "tx", "name": "FM Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "ref", "name": "Original Message m(t)", "color": "#14b8a6", "dashed": True, "data": m},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"Channel noise at {snr_db:.0f} dB SNR adds both amplitude and phase perturbations to the FM signal.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "limiter", "Bandpass Filter & Hard Limiter", "BPF + Limiter",
            "r_lim(t) = Re{ z(t) / |z(t)| }",
            "Out-of-band noise is filtered using Carson's bandwidth and amplitude spikes are clipped to restore a constant envelope.",
            t,
            [{"key": "lim", "name": "Amplitude-Limited FM", "color": "#ec4899", "data": limited_rf}],
        ),
        step_payload(
            4, "discriminator", "Frequency Discriminator (dφ/dt)", "Phase Diff dφ/dt",
            "m_raw(t) = (1 / 2πΔf) · d/dt [arg(z(t)·e^{-j2πf_ct})]",
            "Differentiating the unwrapped baseband phase converts frequency variations back into amplitude, amplifying high-frequency noise.",
            t,
            [{"key": "disc", "name": "Discriminator Output", "color": "#8b5cf6", "data": raw_disc}],
        ),
        step_payload(
            5, "recovered", "Baseband Low-Pass Filter", "Recovered m̂(t)",
            "m̂(t) = LPF{ m_raw(t) }",
            f"Low-pass filtering at {lpf_fc:.1f} Hz suppresses parabolic FM differentiation noise, recovering m(t).",
            t,
            [
                {"key": "rec", "name": "Demodulated m̂(t)", "color": "#10b981", "data": recovered},
                {"key": "orig", "name": "Original m(t)", "color": "#6366f1", "dashed": True, "data": m},
            ],
        ),
    ]
    return {"scheme": "fm", "category": "Analog", "x_label": "Time (s)", "metrics": analog_metrics(m, recovered, snr_db), "steps": steps}
