# ai-photo-editor

A small Python tool that edits a photo and explains each edit. I am building it to learn photo editing and to learn how to use Claude on images.

## Plan

Four pieces, built one at a time. Each works alone.

1. Edit engine: load an image, apply white balance, exposure, contrast, and saturation in that order.
2. Claude step: send a downscaled copy to Claude, get the same numbers back as JSON with a one-line reason each.
3. Viewer: save the original and the edit side by side.
4. Later: local masks, HSL, tone curve, grain, batch runs, a UI.

## Inputs

| Source | Format | Loader |
| --- | --- | --- |
| Camera | RAW (CR2, NEF, ARW, DNG) | rawpy |
| iPhone | JPEG | Pillow |

Everything runs on a MacBook. iPhone photos arrive by AirDrop.

## RAW extensions accepted

DNG (including Apple ProRAW), CR2, CR3, CRW, NEF, NRW, ARW, SR2, SRF, RAF, ORF, RW2, PEF, SRW, RWL, 3FR, FFF, IIQ, MEF, MRW, MDC, DCR, KDC, K25, KC2, ERF, MOS, MFW, X3F, GPR, CS1, BAY, J6I, CXI, RAW.

The loader hands each one to rawpy. If rawpy cannot decode a file, the script stops with a plain message. These are rejected up front: NKSC (a sidecar, not an image), RWZ (decompress first), EIP and ARI (not known to work with rawpy).

Tested so far: ARW (Sony a1). Everything else is unverified until a real file runs.

## Layout

```text
src/        code
samples/    small test images
outputs/    edited results (ignored by git)
```

## Rules

- Never overwrite an original.
- Keep large images out of git.
- Build one component at a time and explain it in plain language before the code.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python src/edit.py photo.jpg --exposure 0.5 --contrast 10 --saturation -5
python src/edit.py photo.ARW --wb-temp 8
python src/edit.py photo.jpg --input-profile p3
```

Slider ranges: white balance temp and tint, contrast, and saturation run -100 to 100. Exposure is in stops. Output goes to `outputs/` as `<name>_edit.jpg` and `<name>_compare.jpg` (original and edit side by side).

The script reads EXIF to tell manual from auto shooting. Manual shots get a report only, no auto-fixes. Use `--mode manual` or `--mode auto` to override, and `--auto-wb` to opt in to gray-world white balance.

Input profiles so far: `srgb`, `p3`, `linear`. Camera RAW is decoded to linear by rawpy, and its EXIF is read with exifread. Log curves come next.

A 50 MP RAW takes about 25 seconds and peaks near 4.7 GB of memory (measured on a Sony a1 ARW).
