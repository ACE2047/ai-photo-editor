"""The four adjustments, in a fixed order.

  1. white balance   linear light, per-channel gain
  2. exposure        linear light, multiply by 2 ** stops
  3. contrast        display space, stretch around a pivot
  4. saturation      display space, push channels away from luma

Slider ranges:
  temp, tint, contrast, saturation   -100 to 100
  exposure                           stops, for example -2.0 to 2.0
"""
import numpy as np

from color import LUMA_709, srgb_encode


def white_balance(linear, temp=0.0, tint=0.0):
    """Positive temp is warmer (more red, less blue).
    Positive tint is more magenta (less green).
    """
    t = temp / 100.0
    n = tint / 100.0
    gains = np.array(
        [2.0 ** (0.5 * t), 2.0 ** (-0.25 * n), 2.0 ** (-0.5 * t)], dtype=np.float32
    )
    return linear * gains


def gray_world_gains(linear):
    """Gains that make the three channel means equal (matched to green)."""
    means = linear.reshape(-1, 3).mean(axis=0)
    return (means[1] / np.maximum(means, 1e-6)).astype(np.float32)


def auto_white_balance(linear):
    return linear * gray_world_gains(linear)


def exposure(linear, stops=0.0):
    return linear * np.float32(2.0 ** stops)


def contrast(display, amount=0.0, pivot=0.5):
    k = 1.0 + amount / 100.0
    return np.clip(pivot + (display - pivot) * k, 0.0, 1.0)


def saturation(display, amount=0.0):
    s = 1.0 + amount / 100.0
    luma = (display @ LUMA_709)[..., None]
    return np.clip(luma + (display - luma) * s, 0.0, 1.0)


def apply_edit(linear, temp=0.0, tint=0.0, stops=0.0, contrast_amt=0.0,
               saturation_amt=0.0, auto_wb=False):
    """Run the full chain. Returns display-encoded float32, 0 to 1."""
    lin = auto_white_balance(linear) if auto_wb else linear
    lin = white_balance(lin, temp, tint)
    lin = exposure(lin, stops)
    disp = srgb_encode(lin)
    disp = contrast(disp, contrast_amt)
    disp = saturation(disp, saturation_amt)
    return disp.astype(np.float32)


def analyze(linear):
    """Report only. Nothing here changes the image."""
    disp = srgb_encode(linear)
    peak = disp.max(axis=-1)
    luma = linear @ LUMA_709
    median = float(np.median(luma))
    return {
        "clipped_highlights_pct": float((peak >= 0.995).mean() * 100.0),
        "crushed_shadows_pct": float((peak <= 0.005).mean() * 100.0),
        "median_vs_mid_gray_stops": float(np.log2(max(median, 1e-6) / 0.18)),
    }
