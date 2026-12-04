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
