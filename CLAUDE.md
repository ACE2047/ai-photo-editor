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

Done: `color.py`, `load.py` (sRGB, P3, linear, RAW via rawpy, RAW EXIF via exifread), `adjust.py` (four adjustments, gray-world auto WB, analyze report), `edit.py` (CLI with side-by-side output).

Test files live in `samples/`: `IMG_7914.jpg` (iPhone original, has GPS) and `Sony-a1-raw-00012.arw` (personal use only). Both are git-ignored. Never push either. See `samples/README.md`.

Tested: synthetic JPEGs, one iPhone JPEG (EXIF and P3 had been stripped, so those paths are unverified on a phone file), and a Sony a1 ARW (50 MP, loads in about 24 s, manual exposure and settings read correctly).

RAW extension list (from me) is in `RAW_EXTS` in `src/load.py`. rawpy tries each. `NOT_DECODABLE` rejects NKSC, RWZ, EIP, ARI with a plain message. Only ARW is verified. Every other extension is unverified until a real file runs.

Not tested: Canon CR3 (depends on the rawpy version), iPhone JPEG with intact EXIF and Display P3, log footage.

Known issues:
- Contrast uses a pivot stretch. At +14 on the iPhone photo it crushed shadows from 0% to 1.2%. Replace with an S-curve.
- The report uses one median level. On frames where one area dominates (a sidewalk, a night sky) it says little about the subject. Add a subject-weighted or percentile measure.
- Pillow cannot open ARW. RAW EXIF comes from exifread. Sony flags exposure program and mode; white balance mode is separate (the a1 sample was manual exposure with auto white balance).

## Next

1. Replace the contrast pivot with an S-curve. Then test on the iPhone JPEG and the Sony ARW.
2. Histogram matching against a folder of reference photos (style matching, free, `skimage.exposure.match_histograms`).
3. Log curves: Sony and Canon first.
4. Style library: one small JSON per style (name, description, measured numbers). Sources: hand-picked folders, free .xmp presets and .cube LUTs, openly licensed photos. No scraping of image search or social sites. Keep measurements, not images.
5. Claude step later: downscaled copy in, JSON adjustment numbers and a one-line reason each out. Include camera settings in the prompt. Cheap test first: paste into the Claude chat by hand.

## Run

```bash
python src/edit.py photo.jpg --exposure 0.5 --contrast 10
```
