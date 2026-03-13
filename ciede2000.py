"""
Pure-Python implementation of:
  - sRGB → CIELAB conversion  (D65 illuminant)
  - CIEDE2000 colour-difference formula  (Sharma et al., 2005)
"""

import math


def rgb_to_lab(r: float, g: float, b: float) -> tuple[float, float, float]:
    """Convert sRGB values (0–255) to CIELAB (D65 illuminant).

    Args:
        r: Red channel, 0–255 (integer or float).
        g: Green channel, 0–255 (integer or float).
        b: Blue channel, 0–255 (integer or float).

    Returns:
        Tuple (L*, a*, b*).

    Raises:
        ValueError: If any channel is outside [0, 255].
    """
    for name, val in (("r", r), ("g", g), ("b", b)):
        if not (0 <= val <= 255):
            raise ValueError(f"Channel '{name}' must be in [0, 255], got {val!r}")

    def _linearize(c: float) -> float:
        """Apply sRGB inverse companding (gamma removal)."""
        c = c / 255.0
        if c <= 0.04045:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    rl, gl, bl = _linearize(r), _linearize(g), _linearize(b)

    # Linear sRGB → XYZ (D65, IEC 61966-2-1)
    X = rl * 0.4124564 + gl * 0.3575761 + bl * 0.1804375
    Y = rl * 0.2126729 + gl * 0.7151522 + bl * 0.0721750
    Z = rl * 0.0193339 + gl * 0.1191920 + bl * 0.9503041

    # Normalize by D65 white point
    X /= 0.95047
    Y /= 1.00000
    Z /= 1.08883

    def _f(t: float) -> float:
        if t > 0.008856:
            return t ** (1.0 / 3.0)
        return 7.787037 * t + 16.0 / 116.0

    L = 116.0 * _f(Y) - 16.0
    a = 500.0 * (_f(X) - _f(Y))
    b_val = 200.0 * (_f(Y) - _f(Z))

    return L, a, b_val


def ciede2000_delta(
    L1: float, a1: float, b1: float,
    L2: float, a2: float, b2: float,
) -> float:
    """Calculate the CIEDE2000 colour difference ΔE₀₀ between two CIELAB colours.

    Reference: Sharma, G., Wu, W., & Dalal, E. N. (2005).
    "The CIEDE2000 Color-Difference Formula: Implementation Notes,
    Supplementary Test Data, and Mathematical Observations."
    Color Research & Application, 30(1), 21–30.

    Args:
        L1, a1, b1: First colour in CIELAB.
        L2, a2, b2: Second colour in CIELAB.

    Returns:
        ΔE₀₀ ≥ 0.
    """
    # Step 1 – Compute C* and a' ----------------------------------------
    C1 = math.sqrt(a1 ** 2 + b1 ** 2)
    C2 = math.sqrt(a2 ** 2 + b2 ** 2)
    C_avg = (C1 + C2) / 2.0
    C_avg7 = C_avg ** 7
    G = 0.5 * (1.0 - math.sqrt(C_avg7 / (C_avg7 + 25.0 ** 7)))

    a1p = a1 * (1.0 + G)
    a2p = a2 * (1.0 + G)

    C1p = math.sqrt(a1p ** 2 + b1 ** 2)
    C2p = math.sqrt(a2p ** 2 + b2 ** 2)

    h1p = math.degrees(math.atan2(b1, a1p)) % 360.0
    h2p = math.degrees(math.atan2(b2, a2p)) % 360.0

    # Step 2 – Compute ΔL', ΔC', ΔH' ------------------------------------
    dLp = L2 - L1
    dCp = C2p - C1p

    if C1p * C2p == 0.0:
        dhp = 0.0
    elif abs(h2p - h1p) <= 180.0:
        dhp = h2p - h1p
    elif h2p - h1p > 180.0:
        dhp = h2p - h1p - 360.0
    else:
        dhp = h2p - h1p + 360.0

    dHp = 2.0 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2.0))

    # Step 3 – Compute CIEDE2000 -----------------------------------------
    Lp_avg = (L1 + L2) / 2.0
    Cp_avg = (C1p + C2p) / 2.0

    if C1p * C2p == 0.0:
        hp_avg = h1p + h2p
    elif abs(h1p - h2p) <= 180.0:
        hp_avg = (h1p + h2p) / 2.0
    elif h1p + h2p < 360.0:
        hp_avg = (h1p + h2p + 360.0) / 2.0
    else:
        hp_avg = (h1p + h2p - 360.0) / 2.0

    T = (1.0
         - 0.17 * math.cos(math.radians(hp_avg - 30.0))
         + 0.24 * math.cos(math.radians(2.0 * hp_avg))
         + 0.32 * math.cos(math.radians(3.0 * hp_avg + 6.0))
         - 0.20 * math.cos(math.radians(4.0 * hp_avg - 63.0)))

    SL = 1.0 + 0.015 * (Lp_avg - 50.0) ** 2 / math.sqrt(20.0 + (Lp_avg - 50.0) ** 2)
    SC = 1.0 + 0.045 * Cp_avg
    SH = 1.0 + 0.015 * Cp_avg * T

    Cp_avg7 = Cp_avg ** 7
    RC = 2.0 * math.sqrt(Cp_avg7 / (Cp_avg7 + 25.0 ** 7))
    d_theta = 30.0 * math.exp(-((hp_avg - 275.0) / 25.0) ** 2)
    RT = -math.sin(math.radians(2.0 * d_theta)) * RC

    delta_E = math.sqrt(
        (dLp / SL) ** 2
        + (dCp / SC) ** 2
        + (dHp / SH) ** 2
        + RT * (dCp / SC) * (dHp / SH)
    )

    return delta_E
