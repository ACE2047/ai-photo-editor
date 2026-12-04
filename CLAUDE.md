# ai-photo-editor

Personal Python tool to learn photo editing and learn Claude on images. Runs on a MacBook. Plan doc: https://claude.ai/artifact/NwnVsJq4Lxw1qcWmvnVjAo

## How to work with me

- Terse and direct. Short sentences. No em-dashes, no adverbs, no AI-sounding phrasing.
- One component at a time. Explain it in plain language before showing code.
- I know photo and video terms. Skip the basics.
- Iterate. Do not over-specify upfront.
- Free only for now. No Claude API calls until the demo works.

## Inputs

- Camera (Sony, Canon): RAW through rawpy.
- iPhone: JPEG through Pillow. Files are often Display P3, handled in `load.py`.
- Photos arrive on the MacBook by AirDrop.
- I shoot mostly manual. Do not auto-correct manual shots. Report only. Read EXIF to tell manual from auto. `--mode` overrides. Auto white balance is opt-in.

## Design rules

- The loader returns linear light in sRGB primaries. Nothing after it cares about the source.
- Input profiles live in a registry in `src/load.py`. Add log curves there (S-Log2/3, C-Log/2/3, V-Log, F-Log, N-Log, LogC3/4, Log3G10, BMD Film Gen 5, D-Log, Apple Log, L-Log, HLG, PQ). Check each against colour-science. LogC3 needs the exposure index.
- Never guess the input profile from pixels. Read metadata, else take `--input-profile`.
- Adjustment order is fixed: white balance (linear), exposure (linear), convert to display, contrast, saturation.
- Never overwrite an original. Outputs go to `outputs/`.
- Keep large images out of git.
- Video: one grade per scene, never per-frame auto.

## State

Done: `color.py`, `load.py` (sRGB, P3, linear, RAW via rawpy), `adjust.py` (four adjustments, gray-world auto WB, analyze report), `edit.py` (CLI with side-by-side output). Tested on synthetic JPEGs only.

Not tested: real RAW files (Sony ARW, Canon CR3). Run one first and fix what breaks. CR3 support depends on the rawpy version.

## Next

1. Test with real RAW and iPhone JPEGs. Replace the contrast pivot with an S-curve if the slider feels harsh.
2. Histogram matching against a folder of reference photos (style matching, free, `skimage.exposure.match_histograms`).
3. Log curves: Sony and Canon first.
4. Style library: one small JSON per style (name, description, measured numbers). Sources: hand-picked folders, free .xmp presets and .cube LUTs, openly licensed photos. No scraping of image search or social sites. Keep measurements, not images.
5. Claude step later: downscaled copy in, JSON adjustment numbers and a one-line reason each out. Include camera settings in the prompt. Cheap test first: paste into the Claude chat by hand.

## Run

```bash
python src/edit.py photo.jpg --exposure 0.5 --contrast 10
```
