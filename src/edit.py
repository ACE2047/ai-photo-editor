"""Edit one photo and save the result next to the original.

Example:
  python src/edit.py photo.jpg --exposure 0.5 --contrast 10 --saturation -5

Outputs go to outputs/ by default. The original is never touched.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from adjust import analyze, apply_edit
from color import srgb_decode, srgb_encode
from load import PROFILES, load_image, resolve_mode

DEFAULT_OUT = Path(__file__).resolve().parent.parent / "outputs"


def to_image(display):
    return Image.fromarray((np.clip(display, 0, 1) * 255 + 0.5).astype(np.uint8))


def side_by_side(left, right, max_edge=1200, gap=16):
    scale = min(1.0, max_edge / max(left.size))
    size = (max(1, round(left.width * scale)), max(1, round(left.height * scale)))
    a = left.resize(size, Image.LANCZOS)
    b = right.resize(size, Image.LANCZOS)
    canvas = Image.new("RGB", (size[0] * 2 + gap, size[1]), (24, 24, 24))
    canvas.paste(a, (0, 0))
    canvas.paste(b, (size[0] + gap, 0))
    return canvas


def print_report(title, report):
    print(
        f"{title}: highlights clipped {report['clipped_highlights_pct']:.2f}%, "
        f"shadows crushed {report['crushed_shadows_pct']:.2f}%, "
        f"median {report['median_vs_mid_gray_stops']:+.2f} stops from mid gray"
    )


def main(argv=None):
    p = argparse.ArgumentParser(description="Edit a photo with four adjustments.")
    p.add_argument("photo")
    p.add_argument("--wb-temp", type=float, default=0.0, help="-100 to 100, positive is warmer")
    p.add_argument("--wb-tint", type=float, default=0.0, help="-100 to 100, positive is magenta")
    p.add_argument("--exposure", type=float, default=0.0, help="stops")
    p.add_argument("--contrast", type=float, default=0.0, help="-100 to 100")
    p.add_argument("--saturation", type=float, default=0.0, help="-100 to 100")
    p.add_argument("--auto-wb", action="store_true", help="opt in to gray-world white balance")
    p.add_argument("--input-profile", choices=sorted(PROFILES), default=None)
    p.add_argument("--mode", choices=["manual", "auto"], default=None,
                   help="override what EXIF says about manual versus auto")
    p.add_argument("--out-dir", default=str(DEFAULT_OUT))
    args = p.parse_args(argv)

    src = Path(args.photo)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    edit_path = out_dir / f"{src.stem}_edit.jpg"
    compare_path = out_dir / f"{src.stem}_compare.jpg"

    try:
        loaded = load_image(src, args.input_profile)
    except ValueError as err:
        sys.exit(f"Error: {err}")
    mode = resolve_mode(loaded.meta, args.mode)

    print(f"Source: {loaded.source}, input profile: {loaded.profile}, shot mode: {mode}")
    if loaded.meta:
        shown = {k: v for k, v in loaded.meta.items() if k in ("model", "iso", "shutter_s", "aperture", "wb_mode")}
        if shown:
            print("Camera settings:", shown)
    print_report("Before", analyze(loaded.linear))

    if mode == "manual" and not args.auto_wb:
        print("Manual shot: no auto-corrections applied.")

    edited = apply_edit(
        loaded.linear,
        temp=args.wb_temp,
        tint=args.wb_tint,
        stops=args.exposure,
        contrast_amt=args.contrast,
        saturation_amt=args.saturation,
        auto_wb=args.auto_wb,
    )
    print_report("After ", analyze(srgb_decode(edited)))

    before_img = to_image(srgb_encode(loaded.linear))
    after_img = to_image(edited)
    after_img.save(edit_path, quality=95)
    side_by_side(before_img, after_img).save(compare_path, quality=92)
    print(f"Saved {edit_path}")
    print(f"Saved {compare_path}")


if __name__ == "__main__":
    main()
