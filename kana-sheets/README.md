# Kana sheets

Print a hiragana or katakana practice sheet, write on it by hand, photograph it, and get every box marked ◯ (good), △ (close to a look-alike) or ✕ (redo), with a score and a short tip.

Everything runs in the browser. Nothing is uploaded.

## How it works

1. **Sheet generation.** An A4 sheet in one of six box sizes: 16 mm (13 characters × 10 boxes, default), 14 mm (15 × 11), 12 mm (18 × 13), 10 mm (22 × 16), 8 mm (27 × 21) or 6 mm (36 × 28). At 12 mm and up, the model character can show KanjiVG strokes with numbered start points. Six ArUco markers (`ARUCO_MIP_36h12`) sit on it: four corners fix the geometry, and four along the bottom store the sheet code in base 236: script, prompt mode, tracing box, 16 row flags and a shuffle seed. Codes below 2³⁰ are the original 22 mm sheets (no longer offered, still scanned). Above that, a 3-bit size slot sits on top of a 28-bit payload with an 8-bit seed: 1 = 12 mm, 2 = 10, 3 = 8, 4 = 6, 5 = 14, 6 = 16. The scanner rebuilds the character list from that code, so nothing is saved between printing and scanning, and any printer scaling works.
2. **Locating the page.** [js-aruco2](https://www.npmjs.com/package/js-aruco2) detects markers at several image scales. Only codes within 3 bits of a dictionary entry count, and the bottom code markers are matched to their slots by position and chosen by vote. A homography is fitted to all 24 marker corners.
3. **Cropping.** Each box is resampled at 7–14 px/mm depending on its size (about 70–130 px across), inset 8% of the box to avoid grid lines. Photos are kept at up to 4096 px on the long side so 6 mm boxes keep enough detail. The paper level and ink threshold are set per box. Small specks are dropped, and so are thin strips touching the edge (grid remnants).
4. **Normalising.** The ink bounding box is scaled to 64×64, thinned (Zhang–Suen) and re-thickened to a uniform stroke, so pencil and pen look alike.
5. **Features.** A 256-dim gradient-orientation histogram (8×8 cells × 4 orientations, square-rooted) plus a 64-dim ink density grid, L2-normalised.
6. **Reference shapes.** Every kana of the target script is rendered in Klee One (two weights), Yomogi, Zen Kurenaido, Kosugi Maru and the system font, each in 7 variants (rotations, widths, shears). They're built in the background when the Check tab opens.
7. **Marking.** Cosine similarity against all 71 characters of the same script.
   - ◯: the target ranks first with similarity ≥ 0.80 and a clear margin.
   - △: it ranks first with less confidence, or is within 0.055 of the top match.
   - ✕: anything else.
   - Tips cover size, centring, proportion, missing or wrong ゛/゜, and common look-alike pairs (シ/ツ, ソ/ン, ぬ/め …).

## Accuracy (synthetic test)

`dev/test_scan.py` fills sheets with two handwriting fonts the app never uses as references, then simulates phone photos. Over 12 sheets with the original 22 mm boxes (840 boxes):

| Written | ◯ | △ | ✕ |
|---|---|---|---|
| Correct character | 74% | 18% | 7% |
| Wrong character | 0% | 2% | 98% |

Every sheet was decoded and every empty box was detected, including under harsher tilt, blur and shadow.

By box size, 3 sheets each:

| Box size | Correct: ◯ / △ / ✕ | Wrong: ✕ / △ / ◯ |
|---|---|---|
| 16 mm | 79% / 11% / 10% | 99% / 1% / 0% |
| 14 mm | 72% / 17% / 11% | 97% / 1% / 2% |
| 12 mm | 75% / 15% / 10% | 98% / 2% / 0% |
| 10 mm | 78% / 14% / 8% | 94% / 6% / 0% |
| 8 mm | 70% / 20% / 10% | 96% / 4% / 0% |
| 6 mm | 66% / 23% / 11% | 96% / 4% / 0.4% |

At 6 mm the photo needs to be close and sharp: the sheet should fill the frame. The correct-character rate is 90% ◯ for the more natural-looking test hand and lower for a very bubbly "gal-moji" style. These numbers come from fonts, not real handwriting, so check them against real sheets.

## Stroke hints

Each character's detail view shows its stroke order, with a ▶ Play animation and a strip with one frame per stroke (start dots in red). Sheets with 12 mm boxes or larger can show numbered strokes on the model character. The data in `strokes.js` is converted from [KanjiVG](https://kanjivg.tagaini.net/) (© Ulrich Apel, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)), in the same format as `kanji/strokes.js`.

## Limits

- A photo shows the finished shape only, not stroke order or direction. The stroke hints are there so you can check yourself.
- Matching against reference fonts tops out around 75–77% top-1 on stylised hands. A small CNN trained on handwritten kana (e.g. the ETL character database) would be the next step.

## Files

- `index.html`: the whole app (inline CSS and JS).
- `strokes.js`: KanjiVG stroke paths for all 142 kana (CC BY-SA 3.0). It loads js-aruco2 2.0.0 from jsDelivr, jsPDF 2.5.1 from cdnjs on demand, and fonts from Google Fonts.
- `sw.js`, `manifest.webmanifest`, icons: installable PWA that works offline after the first visit.
- `dev/`: the end-to-end test harness (see the docstring in `test_scan.py`).
