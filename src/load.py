"""Load a photo and return linear light in one working space.

Camera RAW goes through rawpy. Everything else goes through Pillow.
The rest of the pipeline never needs to know which one it was.

Input profiles live in PROFILES. Each entry turns display-encoded values
into linear sRGB. Log curves (S-Log3, C-Log3, and so on) get added here later.
"""
import io
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from color import P3_TO_SRGB, apply_matrix, srgb_decode

# Every RAW extension on the list I use. rawpy (LibRaw) gets a try at each one.
# Only .arw is tested so far. Others fail with a clear message if LibRaw cannot read them.
RAW_EXTS = {
    ".dng", ".ari", ".cr2", ".cr3", ".crw", ".cs1", ".bay", ".eip", ".erf", ".cxi",
    ".raf", ".gpr", ".3fr", ".fff", ".kc2", ".dcr", ".k25", ".kdc", ".mos", ".rwl",
    ".mfw", ".mef", ".mdc", ".mrw", ".nef", ".nrw", ".orf", ".rw2", ".pef", ".iiq",
    ".raw", ".rwz", ".j6i", ".srw", ".x3f", ".arw", ".sr2", ".srf",
}

# Not images, or containers LibRaw is not known to read. Fail early with a plain message.
NOT_DECODABLE = {
    ".nksc": "a Nikon Capture NX-D sidecar file, not an image. Point at the NEF or NRW instead.",
    ".rwz": "a Rawzor compressed file. Decompress it with Rawzor first.",
    ".eip": "an Enhanced Image Package. rawpy is not known to read it. Export a DNG first.",
    ".ari": "ARRIRAW. rawpy is not known to read it. Convert with ARRI's tools first.",
}


def _decode_srgb(a):
    return srgb_decode(a)


def _decode_p3(a):
    return apply_matrix(srgb_decode(a), P3_TO_SRGB)


def _decode_linear(a):
    return a.astype(np.float32)


PROFILES = {
    "srgb": _decode_srgb,
    "p3": _decode_p3,
    "linear": _decode_linear,
}


@dataclass
class LoadedImage:
    linear: np.ndarray
    profile: str
    source: str  # "raw" or "pillow"
    meta: dict = field(default_factory=dict)


def load_image(path, profile=None):
    """Return a LoadedImage. `profile` overrides detection for non-RAW files."""
    path = Path(path)
    ext = path.suffix.lower()
    if ext in NOT_DECODABLE:
        raise ValueError(f"{path.name} is {NOT_DECODABLE[ext]}")
    if ext in RAW_EXTS:
        return _load_raw(path)
    return _load_pillow(path, profile)


def _load_raw(path):
    import rawpy

    try:
        with rawpy.imread(str(path)) as raw:
            rgb16 = raw.postprocess(
                use_camera_wb=True,
                no_auto_bright=True,
                gamma=(1, 1),
                output_bps=16,
                output_color=rawpy.ColorSpace.sRGB,
            )
    except rawpy.LibRawError as err:
        raise ValueError(
            f"rawpy could not decode {path.name} ({type(err).__name__}). "
            "The format or this camera may be unsupported by your rawpy version. "
            "Try `pip install --upgrade rawpy`, or export a DNG from the camera maker's software."
        ) from err
    linear = rgb16.astype(np.float32) / 65535.0
    return LoadedImage(
        linear=linear, profile="linear", source="raw", meta=_read_raw_exif(path)
    )


def _first(tag):
    """First value of an exifread tag, or None."""
    try:
        return tag.values[0]
    except Exception:
        return None


def _ratio(v):
    try:
        return float(v.num) / float(v.den)
    except Exception:
        return _num(v)


def _read_raw_exif(path):
    """Read EXIF from a RAW file. rawpy does not expose it and Pillow cannot open ARW.

    Returns the same keys as _read_exif. Returns {} if exifread is missing or fails.
    """
    try:
        import exifread

        with open(path, "rb") as f:
            tags = exifread.process_file(f, details=False)
    except Exception:
        return {}

    wb = _first(tags.get("EXIF WhiteBalance"))
    meta = {
        "make": str(tags["Image Make"]) if "Image Make" in tags else None,
        "model": str(tags["Image Model"]) if "Image Model" in tags else None,
        "iso": _first(tags.get("EXIF ISOSpeedRatings")),
        "shutter_s": _ratio(_first(tags.get("EXIF ExposureTime"))),
        "aperture": _ratio(_first(tags.get("EXIF FNumber"))),
        "exposure_program": _first(tags.get("EXIF ExposureProgram")),
        "exposure_mode": _first(tags.get("EXIF ExposureMode")),
        "wb_mode": {0: "auto", 1: "manual"}.get(wb, "unknown"),
    }
    return {k: v for k, v in meta.items() if v is not None}


def _icc_name(icc):
    if not icc:
        return ""
    try:
        from PIL import ImageCms

        name = ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(icc)))
        return (name or "").strip()
    except Exception:
        # Fall back to a raw byte search, ASCII and UTF-16.
        for enc in ("ascii", "utf-16-be"):
            if "Display P3".encode(enc) in icc:
                return "Display P3"
        return ""


def _load_pillow(path, profile):
    img = Image.open(path)
    icc = img.info.get("icc_profile")
    meta = _read_exif(img)
    img = ImageOps.exif_transpose(img).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0

    detected = "p3" if "p3" in _icc_name(icc).lower() else "srgb"
    name = (profile or detected).lower()
    if name not in PROFILES:
        raise ValueError(f"Unknown input profile '{name}'. Known: {sorted(PROFILES)}")
    return LoadedImage(
        linear=PROFILES[name](arr), profile=name, source="pillow", meta=meta
    )


def _num(v):
    try:
        return float(v)
    except Exception:
        return None


def _read_exif(img):
    """Pull the fields that matter for manual versus auto."""
    try:
        exif = img.getexif()
        sub = exif.get_ifd(0x8769)  # Exif sub-IFD
    except Exception:
        return {}

    program = sub.get(0x8822)  # ExposureProgram, 1 = manual
    exp_mode = sub.get(0xA402)  # ExposureMode, 0 auto, 1 manual
    wb = sub.get(0xA403)  # WhiteBalance, 0 auto, 1 manual

    meta = {
        "make": exif.get(0x010F),
        "model": exif.get(0x0110),
        "iso": sub.get(0x8827),
        "shutter_s": _num(sub.get(0x829A)),
        "aperture": _num(sub.get(0x829D)),
        "exposure_program": program,
        "exposure_mode": exp_mode,
        "wb_mode": {0: "auto", 1: "manual"}.get(wb, "unknown"),
    }
    return {k: v for k, v in meta.items() if v is not None}


def resolve_mode(meta, override=None):
    """Return 'manual', 'auto', or 'unknown'. The override wins."""
    if override in ("manual", "auto"):
        return override
    program = meta.get("exposure_program")
    exp_mode = meta.get("exposure_mode")
    if program == 1 or exp_mode == 1:
        return "manual"
    if program is None and exp_mode is None:
        return "unknown"
    return "auto"
