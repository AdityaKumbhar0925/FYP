import numpy as np
from math import erfc, sqrt, exp, pi, sin


def get_schema():
    return [
        {"name": "num_bits", "type": "range", "min": 1000, "max": 50000, "step": 1000, "default": 10000, "label": "Bits per Scheme"},
        {"name": "snr_min", "type": "range", "min": 0, "max": 5, "step": 1, "default": 0, "label": "SNR Min (dB)"},
        {"name": "snr_max", "type": "range", "min": 10, "max": 25, "step": 1, "default": 18, "label": "SNR Max (dB)"},
        {"name": "snr_points", "type": "range", "min": 5, "max": 30, "step": 1, "default": 19, "label": "SNR Points"}
    ]


# ═══════════════════════════════════════════════════════════
# THEORETICAL BER FORMULAS
# Reference: Proakis "Digital Communications" 5th Ed.
# All on an Eb/N0 basis (snr_lin = Eb/N0 in linear)
# ═══════════════════════════════════════════════════════════

def ber_bpsk_theory(snr_lin):
    """Pb = 0.5 * erfc(sqrt(Eb/N0))  — Eq. 4.3-13"""
    return 0.5 * erfc(sqrt(snr_lin))

def ber_qpsk_theory(snr_lin):
    """Same as BPSK on per-bit basis  — Eq. 4.4-15"""
    return 0.5 * erfc(sqrt(snr_lin))

def ber_8psk_theory(snr_lin):
    """Gray-coded 8-PSK approximation  — Eq. 4.4-31
       Pb ≈ (1/3) * erfc(sqrt(3*Eb/N0) * sin(pi/8))"""
    return (1.0 / 3.0) * erfc(sqrt(3.0 * snr_lin) * sin(pi / 8.0))

def ber_16qam_theory(snr_lin):
    """Gray-coded 16-QAM approximation  — Eq. 4.3-30
       Pb ≈ (3/8) * erfc(sqrt(2*Eb/N0 / 5))"""
    return (3.0 / 8.0) * erfc(sqrt(2.0 * snr_lin / 5.0))

def ber_dpsk_theory(snr_lin):
    """Differentially coherent BPSK  — Eq. 4.4-47
       Pb = 0.5 * exp(-Eb/N0)"""
    return 0.5 * exp(-snr_lin)

def ber_fsk_nc_theory(snr_lin):
    """Non-coherent binary FSK  — Eq. 4.4-53
       Pb = 0.5 * exp(-Eb/N0 / 2)"""
    return 0.5 * exp(-snr_lin / 2.0)


# ═══════════════════════════════════════════════════════════
# MONTE CARLO SIMULATION FUNCTIONS
# Each function takes N bits and a linear SNR value,
# returns the simulated BER for that operating point.
# ═══════════════════════════════════════════════════════════

def sim_bpsk(N, snr_lin):
    """BPSK:  bits → {-1, +1}, threshold detection at 0."""
    bits = np.random.randint(0, 2, N)
    s = 2.0 * bits - 1.0
    sigma = sqrt(1.0 / (2.0 * snr_lin))
    rx = s + sigma * np.random.randn(N)
    detected = (rx > 0).astype(int)
    return np.sum(bits != detected) / float(N)


def sim_qpsk(N, snr_lin):
    """QPSK:  I/Q arms each carry 1 bit, detected independently."""
    N_sym = N // 2
    bits_I = np.random.randint(0, 2, N_sym)
    bits_Q = np.random.randint(0, 2, N_sym)
    I = 2.0 * bits_I - 1.0
    Q = 2.0 * bits_Q - 1.0
    sigma = sqrt(1.0 / (2.0 * snr_lin))
    rx_I = I + sigma * np.random.randn(N_sym)
    rx_Q = Q + sigma * np.random.randn(N_sym)
    det_I = (rx_I > 0).astype(int)
    det_Q = (rx_Q > 0).astype(int)
    errors = np.sum(bits_I != det_I) + np.sum(bits_Q != det_Q)
    return errors / float(2 * N_sym)


def sim_8psk(N, snr_lin):
    """Gray-coded 8-PSK:  3 bits/symbol, nearest-phase detection."""
    k = 3
    N_sym = N // k
    bits = np.random.randint(0, 2, N_sym * k)
    bit_groups = bits.reshape(N_sym, k)

    # Gray mapping: 3-bit binary (decimal) → phase index 0..7
    #   000→0  001→1  010→3  011→2  100→7  101→6  110→4  111→5
    gray_to_phase = np.array([0, 1, 3, 2, 7, 6, 4, 5])
    bit_dec = bit_groups[:, 0] * 4 + bit_groups[:, 1] * 2 + bit_groups[:, 2]
    phase_idx = gray_to_phase[bit_dec]
    phases = 2.0 * pi * phase_idx / 8.0

    # Symbol amplitude: Es = k*Eb = 3 (for Eb=1)
    amplitude = sqrt(3.0)
    I = amplitude * np.cos(phases)
    Q = amplitude * np.sin(phases)

    sigma = sqrt(1.0 / (2.0 * snr_lin))
    rx_I = I + sigma * np.random.randn(N_sym)
    rx_Q = Q + sigma * np.random.randn(N_sym)

    # Nearest-phase detection
    rx_phase = np.arctan2(rx_Q, rx_I)
    rx_phase[rx_phase < 0] += 2.0 * pi
    det_phase_idx = np.round(rx_phase * 4.0 / pi).astype(int) % 8

    # Reverse mapping: phase index → 3-bit Gray code
    phase_to_bits = np.array([
        [0, 0, 0],   # phase 0
        [0, 0, 1],   # phase 1
        [0, 1, 1],   # phase 2
        [0, 1, 0],   # phase 3
        [1, 1, 0],   # phase 4
        [1, 1, 1],   # phase 5
        [1, 0, 1],   # phase 6
        [1, 0, 0],   # phase 7
    ])
    det_bits = phase_to_bits[det_phase_idx].flatten()
    errors = np.sum(bits != det_bits)
    return errors / float(len(bits))


def sim_16qam(N, snr_lin):
    """Gray-coded 16-QAM:  4 bits/symbol, nearest-point detection."""
    k = 4
    N_sym = N // k
    bits = np.random.randint(0, 2, N_sym * k)
    bit_groups = bits.reshape(N_sym, k)

    # Gray-coded PAM-4 mapping (2 bits → level)
    #   00→-3   01→-1   10→+3   11→+1
    gray_pam = np.array([-3.0, -1.0, 3.0, 1.0])
    I_dec = bit_groups[:, 0] * 2 + bit_groups[:, 1]
    Q_dec = bit_groups[:, 2] * 2 + bit_groups[:, 3]
    I_raw = gray_pam[I_dec]
    Q_raw = gray_pam[Q_dec]

    # Normalize: Es = k*Eb = 4, raw avg energy = 10
    scale = sqrt(4.0 / 10.0)
    I = I_raw * scale
    Q = Q_raw * scale

    sigma = sqrt(1.0 / (2.0 * snr_lin))
    rx_I = I + sigma * np.random.randn(N_sym)
    rx_Q = Q + sigma * np.random.randn(N_sym)

    # De-normalize and quantize to nearest {-3, -1, +1, +3}
    rx_I_raw = rx_I / scale
    rx_Q_raw = rx_Q / scale
    det_I_idx = np.clip(np.round((rx_I_raw + 3.0) / 2.0), 0, 3).astype(int)
    det_Q_idx = np.clip(np.round((rx_Q_raw + 3.0) / 2.0), 0, 3).astype(int)

    # Reverse Gray PAM: quantized index → 2-bit code
    #   idx 0→00   idx 1→01   idx 2→11   idx 3→10
    pam_to_bits = np.array([[0, 0], [0, 1], [1, 1], [1, 0]])
    det_I_bits = pam_to_bits[det_I_idx]
    det_Q_bits = pam_to_bits[det_Q_idx]
    det_bits = np.column_stack([det_I_bits, det_Q_bits]).reshape(-1)

    errors = np.sum(bits != det_bits)
    return errors / float(len(bits))


def sim_dpsk(N, snr_lin):
    """Differentially coherent BPSK (DBPSK):
       Differential encode → AWGN → multiply-and-detect."""
    bits = np.random.randint(0, 2, N)

    # Differential encoding: c[k] = c[k-1] * d[k]
    # where d = +1 for bit 0, -1 for bit 1
    d = 1.0 - 2.0 * bits
    c = np.concatenate([[1.0], np.cumprod(d)])

    sigma = sqrt(1.0 / (2.0 * snr_lin))
    rx = c + sigma * np.random.randn(N + 1)

    # Differential decoding: product of consecutive samples
    z = rx[1:] * rx[:-1]
    detected = (z < 0).astype(int)

    errors = np.sum(bits != detected)
    return errors / float(N)


def sim_fsk_nc(N, snr_lin):
    """Non-coherent binary FSK:
       Two orthogonal channels, envelope detection."""
    bits = np.random.randint(0, 2, N)
    sigma = sqrt(1.0 / (2.0 * snr_lin))

    # Signal on each channel (amplitude 1 on the active channel)
    s0 = np.where(bits == 0, 1.0, 0.0)
    s1 = np.where(bits == 1, 1.0, 0.0)

    # Complex noise on each orthogonal channel
    n0 = sigma * (np.random.randn(N) + 1j * np.random.randn(N))
    n1 = sigma * (np.random.randn(N) + 1j * np.random.randn(N))

    # Non-coherent: compare envelopes |r0| vs |r1|
    env0 = np.abs(s0 + n0)
    env1 = np.abs(s1 + n1)
    detected = (env1 > env0).astype(int)

    errors = np.sum(bits != detected)
    return errors / float(N)


# ═══════════════════════════════════════════════════════════
# MAIN EXECUTION
# ═══════════════════════════════════════════════════════════

def execute(params):
    num_bits = int(params.get("num_bits", 10000))
    snr_min  = float(params.get("snr_min", 0))
    snr_max  = float(params.get("snr_max", 18))
    snr_pts  = int(params.get("snr_points", 19))

    snr_db  = np.linspace(snr_min, snr_max, snr_pts)
    snr_lin = 10.0 ** (snr_db / 10.0)

    # ─── Theoretical BER Curves ──────────────────────────────
    bpsk_th  = [ber_bpsk_theory(s)   for s in snr_lin]
    qpsk_th  = [ber_qpsk_theory(s)   for s in snr_lin]
    psk8_th  = [ber_8psk_theory(s)   for s in snr_lin]
    qam16_th = [ber_16qam_theory(s)  for s in snr_lin]
    dpsk_th  = [ber_dpsk_theory(s)   for s in snr_lin]
    fsk_th   = [ber_fsk_nc_theory(s) for s in snr_lin]

    # ─── Monte Carlo Simulations ─────────────────────────────
    bpsk_sim  = [sim_bpsk(num_bits, s)   for s in snr_lin]
    qpsk_sim  = [sim_qpsk(num_bits, s)   for s in snr_lin]
    psk8_sim  = [sim_8psk(num_bits, s)   for s in snr_lin]
    qam16_sim = [sim_16qam(num_bits, s)  for s in snr_lin]
    dpsk_sim  = [sim_dpsk(num_bits, s)   for s in snr_lin]
    fsk_sim   = [sim_fsk_nc(num_bits, s) for s in snr_lin]

    # Replace zero BER with None (cannot plot log(0))
    def clean(arr):
        return [v if v > 0 else None for v in arr]

    return {
        "time": snr_db.tolist(),
        "signal": clean(bpsk_sim),
        "ber_curves": {
            "snr_db": snr_db.tolist(),
            "curves": [
                {"name": "BPSK (Sim)",      "data": clean(bpsk_sim),  "color": "#22c55e", "dashed": False},
                {"name": "BPSK (Theory)",    "data": bpsk_th,          "color": "#22c55e", "dashed": True},
                {"name": "QPSK (Sim)",       "data": clean(qpsk_sim),  "color": "#6366f1", "dashed": False},
                {"name": "QPSK (Theory)",    "data": qpsk_th,          "color": "#6366f1", "dashed": True},
                {"name": "8-PSK (Sim)",      "data": clean(psk8_sim),  "color": "#f59e0b", "dashed": False},
                {"name": "8-PSK (Theory)",   "data": psk8_th,          "color": "#f59e0b", "dashed": True},
                {"name": "16-QAM (Sim)",     "data": clean(qam16_sim), "color": "#ef4444", "dashed": False},
                {"name": "16-QAM (Theory)",  "data": qam16_th,         "color": "#ef4444", "dashed": True},
                {"name": "DPSK (Sim)",       "data": clean(dpsk_sim),  "color": "#ec4899", "dashed": False},
                {"name": "DPSK (Theory)",    "data": dpsk_th,          "color": "#ec4899", "dashed": True},
                {"name": "NC-FSK (Sim)",     "data": clean(fsk_sim),   "color": "#06b6d4", "dashed": False},
                {"name": "NC-FSK (Theory)",  "data": fsk_th,           "color": "#06b6d4", "dashed": True},
            ]
        }
    }
