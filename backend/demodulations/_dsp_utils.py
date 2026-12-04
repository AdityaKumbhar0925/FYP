"""Shared pure-NumPy DSP and step-formatting helpers for demodulation scripts."""

from typing import Any, Dict, List, Optional
import numpy as np


def zero_phase_lpf(x: np.ndarray, fs: float, cutoff: float) -> np.ndarray:
    """Zero-phase raised-cosine FFT low-pass filter with reflection padding."""
    n = len(x)
    if n < 4:
        return x.copy()
    pad = min(n // 2, 250)
    x_pad = np.pad(x, pad, mode="reflect")
    freqs = np.fft.rfftfreq(len(x_pad), d=1.0 / fs)
    f_pass = max(0.5, cutoff * 0.85)
    f_stop = max(f_pass + 0.5, cutoff * 1.3)

    h = np.zeros_like(freqs)
    h[freqs <= f_pass] = 1.0
    trans = (freqs > f_pass) & (freqs < f_stop)
    h[trans] = 0.5 * (1.0 + np.cos(np.pi * (freqs[trans] - f_pass) / (f_stop - f_pass)))

    y_pad = np.fft.irfft(np.fft.rfft(x_pad) * h, n=len(x_pad))
    return y_pad[pad : pad + n]


def zero_phase_bpf(x: np.ndarray, fs: float, f_low: float, f_high: float) -> np.ndarray:
    """Zero-phase raised-cosine FFT band-pass filter with reflection padding."""
    n = len(x)
    if n < 4:
        return x.copy()
    pad = min(n // 2, 250)
    x_pad = np.pad(x, pad, mode="reflect")
    freqs = np.fft.rfftfreq(len(x_pad), d=1.0 / fs)

    f_low = max(0.2, f_low)
    f_high = min(fs * 0.48, max(f_low + 2.0, f_high))
    bw_edge = max(1.0, 0.2 * (f_high - f_low))

    h = np.zeros_like(freqs)
    pass_mask = (freqs >= f_low) & (freqs <= f_high)
    h[pass_mask] = 1.0

    low_trans = (freqs >= max(0.0, f_low - bw_edge)) & (freqs < f_low)
    h[low_trans] = 0.5 * (1.0 + np.cos(np.pi * (f_low - freqs[low_trans]) / bw_edge))

    high_trans = (freqs > f_high) & (freqs <= f_high + bw_edge)
    h[high_trans] = 0.5 * (1.0 + np.cos(np.pi * (freqs[high_trans] - f_high) / bw_edge))

    y_pad = np.fft.irfft(np.fft.rfft(x_pad) * h, n=len(x_pad))
    return y_pad[pad : pad + n]


def analytic_signal(x: np.ndarray) -> np.ndarray:
    """Compute complex analytic signal via reflection-padded FFT Hilbert transform."""
    n = len(x)
    pad = min(n // 2, 250)
    x_pad = np.pad(x, pad, mode="reflect")
    m = len(x_pad)
    spec = np.fft.fft(x_pad)
    h = np.zeros(m)
    if m % 2 == 0:
        h[0] = h[m // 2] = 1.0
        h[1 : m // 2] = 2.0
    else:
        h[0] = 1.0
        h[1 : (m + 1) // 2] = 2.0
    z_pad = np.fft.ifft(spec * h)
    return z_pad[pad : pad + n]


def add_awgn(sig: np.ndarray, snr_db: float, rng: np.random.Generator, is_complex: bool = False) -> np.ndarray:
    """Add Additive White Gaussian Noise to achieve the target SNR in dB."""
    sig_power = float(np.mean(np.abs(sig) ** 2))
    if sig_power <= 1e-12:
        sig_power = 1.0
    noise_power = sig_power / (10.0 ** (snr_db / 10.0))
    if is_complex:
        noise = np.sqrt(noise_power / 2.0) * (
            rng.standard_normal(len(sig)) + 1j * rng.standard_normal(len(sig))
        )
    else:
        noise = np.sqrt(noise_power) * rng.standard_normal(len(sig))
    return sig + noise


def decimate(x: np.ndarray, arrays: List[np.ndarray], max_points: int = 380):
    """Downsample arrays uniformly so frontend charts stay responsive."""
    n = len(x)
    if n <= max_points:
        return [round(float(v), 4) for v in x], [[round(float(v), 4) for v in a] for a in arrays]
    idx = np.linspace(0, n - 1, max_points, dtype=int)
    return (
        [round(float(v), 4) for v in x[idx]],
        [[round(float(v), 4) for v in a[idx]] for a in arrays],
    )


def step_payload(
    step_num: int,
    step_id: str,
    title: str,
    block_label: str,
    equation: str,
    description: str,
    x_arr: np.ndarray,
    series_defs: List[Dict[str, Any]],
    reference_lines: Optional[List[Dict[str, Any]]] = None,
    constellation_data: Optional[List[Dict[str, Any]]] = None,
    max_points: int = 380,
) -> Dict[str, Any]:
    """Format a single demodulation pipeline stage payload."""
    raw_arrays = [s["data"] for s in series_defs]
    x_dec, dec_arrays = decimate(x_arr, raw_arrays, max_points=max_points)
    series_out = []
    for s_def, d_arr in zip(series_defs, dec_arrays):
        series_out.append({
            "key": s_def["key"],
            "name": s_def["name"],
            "color": s_def["color"],
            "type": s_def.get("type", "monotone"),
            "dashed": bool(s_def.get("dashed", False)),
            "data": d_arr,
        })
    return {
        "step_number": step_num,
        "id": step_id,
        "title": title,
        "block_label": block_label,
        "equation": equation,
        "description": description,
        "x": x_dec,
        "series": series_out,
        "reference_lines": reference_lines or [],
        "constellation_data": constellation_data,
    }


def analog_metrics(ref: np.ndarray, rec: np.ndarray, snr_db: float) -> List[Dict[str, str]]:
    """Compute correlation and MSE metrics for analog demodulation."""
    mse = float(np.mean((ref - rec) ** 2))
    ref_std = float(np.std(ref))
    rec_std = float(np.std(rec))
    corr = float(np.corrcoef(ref, rec)[0, 1]) if ref_std > 1e-9 and rec_std > 1e-9 else 0.0
    corr = max(-1.0, min(1.0, corr))
    return [
        {"label": "Message Correlation", "value": f"{corr * 100:.1f}%", "status": "good" if corr > 0.9 else ("warn" if corr > 0.7 else "bad")},
        {"label": "Reconstruction MSE", "value": f"{mse:.4f}", "status": "good" if mse < 0.05 else ("warn" if mse < 0.2 else "bad")},
        {"label": "Channel SNR", "value": f"{snr_db:.0f} dB", "status": "neutral"},
    ]


def digital_metrics(tx_bits: np.ndarray, rx_bits: np.ndarray, snr_db: float, ser: Optional[float] = None) -> List[Dict[str, str]]:
    """Compute BER, bit errors, and optional SER metrics for digital demodulation."""
    errors = int(np.sum(tx_bits != rx_bits))
    total = int(len(tx_bits))
    ber = errors / max(total, 1)
    metrics = [
        {"label": "Bit Error Rate (BER)", "value": f"{ber:.4f}", "status": "good" if ber == 0 else ("warn" if ber < 0.1 else "bad")},
        {"label": "Bit Errors", "value": f"{errors} / {total}", "status": "good" if errors == 0 else "bad"},
    ]
    if ser is not None:
        metrics.append({"label": "Symbol Error Rate", "value": f"{ser:.4f}", "status": "good" if ser == 0 else "warn"})
    metrics.append({"label": "Channel SNR", "value": f"{snr_db:.0f} dB", "status": "neutral"})
    return metrics
