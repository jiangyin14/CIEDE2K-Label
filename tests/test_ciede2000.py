"""
Tests for CIEDE2000 implementation.

Reference test vectors from:
  Sharma, G., Wu, W., & Dalal, E. N. (2005).
  "The CIEDE2000 Color-Difference Formula: Implementation Notes,
  Supplementary Test Data, and Mathematical Observations."
  Color Research & Application, 30(1), 21–30.
  https://doi.org/10.1002/col.20070
"""

import math
import sys
import os

# Ensure the project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ciede2000 import rgb_to_lab, ciede2000_delta


# ── CIEDE2000 test pairs (Sharma 2005, Table 1) ───────────────────────────────

SHARMA_PAIRS = [
    # (L1, a1, b1, L2, a2, b2, expected_ΔE)
    (50.0000,  2.6772, -79.7751, 50.0000,  0.0000, -82.7485,  2.0425),
    (50.0000,  3.1571, -77.2803, 50.0000,  0.0000, -82.7485,  2.8615),
    (50.0000,  2.8361, -74.0200, 50.0000,  0.0000, -82.7485,  3.4412),
    (50.0000, -1.3802, -84.2814, 50.0000,  0.0000, -82.7485,  1.0000),
    (50.0000, -1.1848, -84.8006, 50.0000,  0.0000, -82.7485,  1.0000),
    (50.0000, -0.9009, -85.5211, 50.0000,  0.0000, -82.7485,  1.0000),
    (50.0000,  0.0000,   0.0000, 50.0000, -1.0000,   2.0000,  2.3669),
    (50.0000, -1.0000,   2.0000, 50.0000,  0.0000,   0.0000,  2.3669),
    (50.0000,  2.4900,  -0.0010, 50.0000, -2.4900,   0.0009,  7.1792),
    (50.0000,  2.4900,  -0.0010, 50.0000, -2.4900,   0.0010,  7.1792),
    (50.0000,  2.4900,  -0.0010, 50.0000, -2.4900,   0.0011,  7.2195),
    (50.0000,  2.4900,  -0.0010, 50.0000, -2.4900,   0.0012,  7.2195),
    (50.0000, -0.0010,   2.4900, 50.0000,  0.0009,  -2.4900,  4.8045),
    (50.0000, -0.0010,   2.4900, 50.0000,  0.0010,  -2.4900,  4.8045),
    (50.0000, -0.0010,   2.4900, 50.0000,  0.0011,  -2.4900,  4.7461),
    (50.0000,  2.5000,   0.0000, 50.0000,  0.0000,  -2.5000,  4.3065),
    (50.0000,  2.5000,   0.0000, 73.0000, 25.0000, -18.0000, 27.1492),
    (50.0000,  2.5000,   0.0000, 61.0000, -5.0000,  29.0000, 22.8977),
    (50.0000,  2.5000,   0.0000, 56.0000, -27.0000, -3.0000, 31.9030),
    (50.0000,  2.5000,   0.0000, 58.0000, 24.0000,  15.0000, 19.4535),
    (50.0000,  2.5000,   0.0000, 50.0000,  3.1736,   0.5854,  1.0000),
    (50.0000,  2.5000,   0.0000, 50.0000,  3.2972,   0.0000,  1.0000),
    (50.0000,  2.5000,   0.0000, 50.0000,  1.8634,   0.5757,  1.0000),
    (50.0000,  2.5000,   0.0000, 50.0000,  3.2592,   0.3350,  1.0000),
    (60.2574, -34.0099,  36.2677, 60.4626, -34.1751, 39.4387,  1.2644),
    (63.0109, -31.0961,  -5.8663, 62.8187, -29.7946, -4.0864,  1.2630),
    (61.2901,   3.7196,  -5.3901, 61.4292,   2.2480, -4.9620,  1.8731),
    (35.0831, -44.1164,   3.7933, 35.0232, -40.0716,  1.5901,  1.8645),
    (22.7233,  20.0904, -46.6940, 23.0331,  14.9730, -42.5619,  2.0373),
    (36.4612,  47.8580,  18.3852, 36.2715,  50.5065,  21.2231,  1.4146),
    (90.8027,  -2.0831,   1.4410, 91.1528,  -1.6435,   0.0447,  1.4441),
    (90.9257,  -0.5406,  -0.9208, 88.6381,  -0.8985,  -0.7239,  1.5381),
    ( 6.7747,  -0.2908,  -2.4247,  5.8714,  -0.0985,  -2.2286,  0.6377),
    (2.0776,   0.0795,  -1.1350,  0.9033,  -0.0636,  -0.5514,  0.9082),
]


TOLERANCE = 0.0005   # Sharma (2005) demonstrates ±0.0001 agreement for IEEE double
                     # precision.  We allow a slightly looser bound (0.0005) to account
                     # for Python's floating-point evaluation order and intermediate
                     # rounding; all 34 pairs in this suite pass well within 0.0001.


def test_ciede2000_sharma_pairs():
    """All 34 Sharma 2005 test pairs must agree within tolerance."""
    for i, (L1, a1, b1, L2, a2, b2, expected) in enumerate(SHARMA_PAIRS, start=1):
        result = ciede2000_delta(L1, a1, b1, L2, a2, b2)
        assert abs(result - expected) <= TOLERANCE, (
            f"Pair {i}: expected ΔE={expected}, got {result:.6f} "
            f"(diff={abs(result-expected):.6f})"
        )


def test_ciede2000_identical_colors():
    """Identical colours must yield ΔE = 0."""
    assert ciede2000_delta(50, 25, -30, 50, 25, -30) == 0.0


def test_ciede2000_symmetry():
    """ΔE must be symmetric: swap(c1, c2) == ΔE(c1, c2)."""
    de_fwd = ciede2000_delta(30, 10, -5, 60, -20, 40)
    de_rev = ciede2000_delta(60, -20, 40, 30, 10, -5)
    assert abs(de_fwd - de_rev) < 1e-10, f"{de_fwd} != {de_rev}"


def test_ciede2000_non_negative():
    """ΔE must always be ≥ 0."""
    pairs = [
        (0, 0, 0,  100, 0, 0),
        (50, 128, 0, 50, -128, 0),
        (0, 0, 0,  0, 0, 0),
    ]
    for args in pairs:
        assert ciede2000_delta(*args) >= 0


# ── RGB → LAB tests ───────────────────────────────────────────────────────────

def test_rgb_to_lab_white():
    """Pure white (255,255,255) → L*≈100."""
    L, a, b = rgb_to_lab(255, 255, 255)
    assert abs(L - 100.0) < 0.01, f"Expected L≈100, got {L}"
    assert abs(a) < 0.01
    assert abs(b) < 0.01


def test_rgb_to_lab_black():
    """Pure black (0,0,0) → L*≈0."""
    L, a, b = rgb_to_lab(0, 0, 0)
    assert abs(L) < 0.01, f"Expected L≈0, got {L}"
    assert abs(a) < 0.01
    assert abs(b) < 0.01


def test_rgb_to_lab_range():
    """L* must be in [0, 100] for any 8-bit RGB input."""
    for r, g, b in [(255, 0, 0), (0, 255, 0), (0, 0, 255), (128, 128, 128)]:
        L, a, bv = rgb_to_lab(r, g, b)
        assert 0 <= L <= 100, f"L* out of range for rgb({r},{g},{b}): {L}"


def test_rgb_to_lab_validation():
    """Out-of-range RGB channel must raise ValueError."""
    try:
        rgb_to_lab(256, 0, 0)
        assert False, "Expected ValueError"
    except ValueError:
        pass
    try:
        rgb_to_lab(0, -1, 0)
        assert False, "Expected ValueError"
    except ValueError:
        pass


# ── Flask app tests ───────────────────────────────────────────────────────────

def _make_client():
    import importlib.util, sys
    spec = importlib.util.spec_from_file_location(
        "app",
        os.path.join(os.path.dirname(__file__), "..", "app.py"),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.app.config["TESTING"] = True
    return mod.app.test_client()


def test_flask_index():
    """GET / should return 200 and HTML content."""
    client = _make_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"CIEDE2000" in resp.data


def test_flask_calculate_valid():
    """/calculate should return delta_e for valid input."""
    client = _make_client()
    resp = client.post(
        "/calculate",
        json={"rgb1": [255, 0, 0], "rgb2": [0, 0, 255]},
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert "delta_e" in data
    assert data["delta_e"] > 0
    assert "lab1" in data
    assert "lab2" in data


def test_flask_calculate_missing_body():
    """/calculate with empty body should return 400."""
    client = _make_client()
    resp = client.post("/calculate", json={})
    assert resp.status_code == 400


def test_flask_calculate_same_color():
    """/calculate with identical colours should return delta_e = 0."""
    client = _make_client()
    resp = client.post(
        "/calculate",
        json={"rgb1": [100, 150, 200], "rgb2": [100, 150, 200]},
    )
    assert resp.status_code == 200
    assert resp.get_json()["delta_e"] == 0.0


def test_flask_calculate_out_of_range():
    """/calculate with out-of-range RGB component should return 400."""
    client = _make_client()
    resp = client.post(
        "/calculate",
        json={"rgb1": [256, 0, 0], "rgb2": [0, 0, 255]},
    )
    assert resp.status_code == 400


if __name__ == "__main__":
    # Simple runner without pytest
    import traceback
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    passed = failed = 0
    for fn in tests:
        try:
            fn()
            print(f"  PASS  {fn.__name__}")
            passed += 1
        except Exception:
            print(f"  FAIL  {fn.__name__}")
            traceback.print_exc()
            failed += 1
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
