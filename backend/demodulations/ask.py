import numpy as np
from _dsp_utils import add_awgn, digital_metrics, step_payload, zero_phase_lpf


def get_meta():
    return {
        "order": 4,
        "name": "ASK",
        "full_name": "Amplitude Shift Keying (Coherent Detector)",
        "category": "Digital",
        "description": "Multiplies the noisy OOK/ASK waveform with a synchronized carrier, integrates over each bit interval, and slices against a 0.5 amplitude threshold.",
    }


def get_schema():
    return [
        {"name": "carrier_freq", "type": "range", "min": 10, "max": 80, "step": 1, "default": 24, "label": "Carrier Frequency (Hz)"},
        {"name": "bit_rate", "type": "range", "min": 2, "max": 20, "step": 1, "default": 6, "label": "Bit Rate (bps)"},
        {"name": "amplitude", "type": "range", "min": 0.5, "max": 3.0, "step": 0.1, "default": 1.0, "label": "Carrier Amplitude (V)"},
        {"name": "snr_db", "type": "range", "min": -5, "max": 30, "step": 1, "default": 12, "label": "Channel SNR (dB)"},
        {"name": "duration", "type": "range", "min": 0.5, "max": 2.0, "step": 0.1, "default": 1.0, "label": "Duration (s)"},
    ]


def execute(params):
    fc = float(params.get("carrier_freq", 24))
    bit_rate = float(params.get("bit_rate", 6))
    amp = float(params.get("amplitude", 1.0))
    snr_db = float(params.get("snr_db", 12))
    dur = float(params.get("duration", 1.0))
    rng = np.random.default_rng(int(params.get("seed", 42)))

    fs = max(1200.0, fc * 24.0)
    num_bits = max(2, int(round(dur * bit_rate)))
    sps = max(12, int(round(fs / bit_rate)))
    total = num_bits * sps
    t = np.arange(total) / fs

    bits = rng.integers(0, 2, size=num_bits)
    msg_wave = np.repeat(bits.astype(float), sps)
    tx = amp * msg_wave * np.cos(2 * np.pi * fc * t)
    rx = add_awgn(tx, snr_db, rng)

    mixed = (2.0 / max(amp, 1e-6)) * rx * np.cos(2 * np.pi * fc * t)
    lpf_cutoff = min(fc * 0.65, max(2.2 * bit_rate, 5.0))
    baseband = zero_phase_lpf(mixed, fs, lpf_cutoff)

    bit_scores = mixed.reshape(num_bits, sps).mean(axis=1)
    rx_bits = (bit_scores > 0.5).astype(int)
    rec_wave = np.repeat(rx_bits.astype(float), sps)

    steps = [
        step_payload(
            1, "tx", "Transmitted ASK (OOK) Signal", "TX Modulated",
            "s(t) = A·b(t)·cos(2π f_c t), b(t) ∈ {0, 1}",
            f"Transmitting {num_bits} random bits at {bit_rate:.0f} bps by gating the carrier on and off.",
            t,
            [
                {"key": "tx", "name": "ASK Signal s(t)", "color": "#6366f1", "data": tx},
                {"key": "ref", "name": "Original Bits b(t)", "color": "#14b8a6", "type": "step", "dashed": True, "data": msg_wave},
            ],
        ),
        step_payload(
            2, "channel", "Received Signal (After AWGN Channel)", "AWGN Channel",
            "r(t) = s(t) + n(t)",
            f"Noise at {snr_db:.0f} dB SNR fills the '0' intervals and distorts the '1' carrier bursts.",
            t,
            [{"key": "rx", "name": "Received r(t)", "color": "#f59e0b", "data": rx}],
        ),
        step_payload(
            3, "mixer", "Coherent Carrier Mixing", "Mixer × 2cos",
            "v(t) = (2/A)·r(t)·cos(2π f_c t)",
            "Multiplying by a synchronized local oscillator shifts the signal energy to DC plus a 2f_c harmonic.",
            t,
            [{"key": "mix", "name": "Mixed Signal v(t)", "color": "#ec4899", "data": mixed}],
        ),
        step_payload(
            4, "lpf", "Low-Pass / Matched Filter Output", "LPF + Threshold",
            "y(t) = LPF{ v(t) },  threshold = 0.5",
            "Low-pass filtering removes the 2f_c double-frequency component so '1' bits settle near 1.0 and '0' bits near 0.0.",
            t,
            [{"key": "bb", "name": "Filtered Baseband", "color": "#8b5cf6", "data": baseband}],
            reference_lines=[{"y": 0.5, "label": "Threshold = 0.5", "color": "#f43f5e"}],
        ),
        step_payload(
            5, "decision", "Bit Slicing & Recovered Bitstream", "Bit Decision",
            "b̂[k] = 1 if mean_bit(v) > 0.5 else 0",
            "Integrate-and-dump sampling over each bit period produces crisp recovered bits compared against original b(t).",
            t,
            [
                {"key": "rec", "name": "Recovered Bits b̂(t)", "color": "#10b981", "type": "step", "data": rec_wave},
                {"key": "orig", "name": "Original Bits b(t)", "color": "#6366f1", "type": "step", "dashed": True, "data": msg_wave},
            ],
        ),
    ]
    return {"scheme": "ask", "category": "Digital", "x_label": "Time (s)", "metrics": digital_metrics(bits, rx_bits, snr_db), "steps": steps}
