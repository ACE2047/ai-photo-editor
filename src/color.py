"""Color helpers: the sRGB transfer curve and gamut matrices.

Working convention for the whole project:
  linear   float32 array, shape (H, W, 3), linear light, sRGB primaries
  display  float32 array, shape (H, W, 3), sRGB-encoded, 0 to 1
"""
import numpy as np

# Rec. 709 luma weights, used for saturation and for brightness reports.
LUMA_709 = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

# Linear Display P3 to linear sRGB.
P3_TO_SRGB = np.array(
    [
        [1.2249401, -0.2249404, 0.0],
        [-0.0420569, 1.0420571, 0.0],
        [-0.0196376, -0.0786361, 1.0982735],
    ],
    dtype=np.float32,
)


def srgb_decode(x):
    """sRGB-encoded values to linear light."""
    x = np.clip(np.asarray(x, dtype=np.float32), 0.0, None)
    low = x / 12.92
    high = ((x + 0.055) / 1.055) ** 2.4
    return np.where(x <= 0.04045, low, high).astype(np.float32)


def srgb_encode(x):
    """Linear light to sRGB-encoded values. Clips to 0..1."""
    x = np.clip(np.asarray(x, dtype=np.float32), 0.0, 1.0)
    low = x * 12.92
    high = 1.055 * np.power(x, 1.0 / 2.4) - 0.055
    return np.where(x <= 0.0031308, low, high).astype(np.float32)


def apply_matrix(rgb, m):
    """Multiply every pixel's RGB by a 3x3 matrix."""
    return np.einsum("...c,dc->...d", rgb, m).astype(np.float32)
