# Kana sheets

Print a hiragana or katakana practice sheet, write on it by hand, photograph it, and get every box marked ◯ (good), △ (close to a look-alike) or ✕ (redo), with a score and a short tip.

Everything runs in the browser. Nothing is uploaded.

## How it works

1. **Sheet generation.** An A4 sheet with 10 characters × 7 writing boxes. Six ArUco markers (`ARUCO_MIP_36h12`) sit on it: four corners fix the geometry, and four along the bottom store a 30-bit sheet code (script, prompt mode, tracing box, 16 row flags, 10-bit shuffle seed) in base 236. The scanner rebuilds the character list from that code, so nothing is saved between printing and scanning, and any printer scaling works.
2. **Locating the page.** [js-aruco2](https://www.npmjs.com/package/js-aruco2) detects markers at several image scales. Only codes within 3 bits of a dictionary entry count, and the bottom code markers are matched to their slots by position and chosen by vote. A homography is fitted to all 24 marker corners.
3. **Cropping.** Each box is resampled at 7 px/mm, inset 1.7 mm to avoid grid lines. The paper level and ink threshold are set per box. Small specks are dropped, and so are thin strips touching the edge (grid remnants).
4. **Normalising.** The ink bounding box is scaled to 64×64, thinned (Zhang–Suen) and re-thickened to a uniform stroke, so pencil and pen look alike.
5. **Features.** A 256-dim gradient-orientation histogram (8×8 cells × 4 orientations, square-rooted) plus a 64-dim ink density grid, L2-normalised.
6. **Reference shapes.** Every kana of the target script is rendered in Klee One (two weights), Yomogi, Zen Kurenaido, Kosugi Maru and the system font, each in 7 variants (rotations, widths, shears). They're built in the background when the Check tab opens.
7. **Marking.** Cosine similarity against all 71 characters of the same script.
   - ◯: the target ranks first with similarity ≥ 0.80 and a clear margin.
   - △: it ranks first with less confidence, or is within 0.055 of the top match.
   - ✕: anything else.
   - Tips cover size, centring, proportion, missing or wrong ゛/゜, and common look-alike pairs (シ/ツ, ソ/ン, ぬ/め …).

## Accuracy (synthetic test)

`dev/test_scan.py` fills sheets with two handwriting fonts the app never uses as references, then simulates phone photos. Over 12 sheets (840 boxes):

| Written | ◯ | △ | ✕ |
|---|---|---|---|
| Correct character | 74% | 18% | 7% |
| Wrong character | 0% | 2% | 98% |

Every sheet was decoded and every empty box was detected, including under harsher tilt, blur and shadow. The correct-character rate is 90% ◯ for the more natural-looking test hand and lower for a very bubbly "gal-moji" style. These numbers come from fonts, not real handwriting, so check them against real sheets.

## Limits

- A photo shows the finished shape only, not stroke order or direction.
- Matching against reference fonts tops out around 75–77% top-1 on stylised hands. A small CNN trained on handwritten kana (e.g. the ETL character database) would be the next step.

## Files

- `index.html`: the whole app (inline CSS and JS). It loads js-aruco2 2.0.0 from jsDelivr, jsPDF 2.5.1 from cdnjs on demand, and fonts from Google Fonts.
- `sw.js`, `manifest.webmanifest`, icons: installable PWA that works offline after the first visit.
- `dev/`: the end-to-end test harness (see the docstring in `test_scan.py`).
