# Kana sheets

Print a hiragana or katakana practice sheet or a dictation sheet, write on it by hand, photograph it, and get every box marked ◯ (good), △ (close to a look-alike) or ✕ (redo), with a score and a short tip.

Everything runs in the browser. Nothing is uploaded.

A bottom menu, like Lesefutter's, has five sections:

- **Practice:** make practice sheets.
- **Dictation:** dictation sheets and the player.
- **Check:** photograph and mark a sheet.
- **Progress:** weakest kana and a sheet from them, a score map of every kana, and the last 30 scans, stored on the device.
- **Guide:** how to use the app, photo and voice tips, and how marking works.

Sheet previews and the marked photo are sized to fit the visible screen in portrait and landscape.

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

## Dictation

The Dictation tab prints a blank numbered sheet and reads the items aloud with the device's own Japanese voice (Web Speech API). Nothing is sent anywhere except to an online voice, which the voice menu marks as "(online)". If the device has no Japanese voice, the item is shown on screen so a partner can read it.

- **Words:** 149 hiragana and 104 katakana beginner words with English meanings, each in a numbered slot of 7 boxes (the longest word is 7 kana). The number of columns depends on box size: 1 column at 16 and 14 mm, 2 at 12 and 10 mm, 3 at 8 mm, 4 at 6 mm. Columns are always full; words repeat only after the whole list has been used.
- **Rows to practise:** the same 16 row chips as Practice. Single kana come only from the chosen rows. Words are limited to those whose every kana is in the chosen rows; small ゃゅょ count as the ya row, っ as the ta row, and ー is always allowed. The info line warns when only a few words fit and they will repeat.
- **Single kana:** a number and one box per item, filling the page: 78 kana at 16 mm up to 612 at 6 mm. を, ぢ and づ are left out because they sound like お, じ and ず. Single kana are spoken in katakana form so は and へ aren't read as particles, and in mixed sets the app says ひらがなの… or カタカナの….
- **Player:** ▶ reads 「N番」 then the item twice. Options: Slow, Auto-advance (pause scales with word length), Show meaning (words only), Show the answer, a voice menu, and loading a printed sheet by its code.
- **Marking:** single kana are marked like practice boxes. Words are aligned to what was written by edit distance, so a missing or extra kana is named without shifting the rest. Small ゃゅょっ are recognised by shape plus size (under 62% of the box). A near miss on the top match inside a word counts as △, not ✕.
- **Sheet code:** row-based dictation sheets use corner markers 240–243 and a fifth code marker. The code is 236⁴ + box size (3 bits) + script set (2) + words/kana (1) + 16 row flags + a 16-bit seed. Older dictation sheets (four code markers, corners 0–3) use the last slot above the practice codes (2³⁰ + 7·2²⁸) and still scan.

Synthetic dictation tests (`dev/test_dict.py`, held-out handwriting fonts):

| Sheet | Correct items accepted (◯ or △) | Items with mistakes marked ✕ |
|---|---|---|
| Words, 16 mm | 84% | 21 of 21 |
| Words, 12 mm (2 columns) | 77% | 36 of 37 (1 △) |
| Words, 6 mm (4 columns) | 61% | 40 of 41 (1 marked ◯) |
| Single kana, 16 mm | 94% | 48 of 50 (2 △) |
| Single kana, 6 mm (612 kana) | 89% | 117 of 120 (3 △) |
| Single kana, rows ka sa ta ga, 12 mm | 97% | 83 of 85 (2 △) |

All blank items were detected. For word dictation, 8 mm boxes or larger work best.

## Printed notebooks (A5, Amazon KDP)

Four 120-page A5 notebooks use the app: **Hiragana**, **Katakana**, **Dictation** and **Complete** (all three). `notebooks/build.py` builds each interior PDF and full-wrap cover PDF for KDP: 5.83 × 8.27 in trim, no bleed, white paper, 0.27 in spine, 0.125 in cover bleed.

- **Page definitions:** every page is defined in the app (`nbDef`, edition 1), and the scanner reads only notebook × 1024 + page from three code markers (two digits plus a checksum). Corner markers 244–247 mark A5 notebook pages. **Never change an existing page's content**, because printed copies depend on it; a new edition needs new notebook numbers.
- **Layout:** 14 mm side margins on both sides, so left and right pages share one layout and stay clear of the spine. Practice pages have 13 rows × 9 boxes at 12 mm, with the model and KanjiVG stroke numbers; the first box is grey on lesson pages. Dictation pages are numbered: 13 words × 7 boxes, or 65 single kana. The app reads dictation pages aloud from *Dictation → Dictating from a Kana Sheets notebook?*.
- **Content:** Hiragana and Katakana each have 18 lesson pages, 10 pages of ゛゜ lessons, 7 reviews, 4 look-alike pages and 75 pages from memory. Dictation has 57 hiragana and 57 katakana pages that grow from two rows to all 71 kana, alternating single kana and words. Complete has 38 pages each of hiragana, katakana and dictation. Pages 1–4 are the title, how-to and charts; 119–120 are a progress log.
- **Test** (`dev/test_notebook.py`): simulated photos with the page bending into the spine. With a 2.5 mm pull, 165 of 165 correct practice boxes and 113 of 114 correct dictation items were accepted, and 30 of 32 wrong boxes plus 18 of 19 dictation mistakes were marked ✕. With a 5 mm pull, no wrong box was marked ◯. Pages taken from the finished PDFs all decode, and their empty boxes stay empty.

## Stroke hints

Each character's detail view shows its stroke order, with a ▶ Play animation and a strip with one frame per stroke (start dots in red). Sheets with 12 mm boxes or larger can show numbered strokes on the model character. The data in `strokes.js` is converted from [KanjiVG](https://kanjivg.tagaini.net/) (© Ulrich Apel, [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)), in the same format as `kanji/strokes.js`.

## Limits

- A photo shows the finished shape only, not stroke order or direction. The stroke hints are there so you can check yourself.
- Matching against reference fonts tops out around 75–77% top-1 on stylised hands. A small CNN trained on handwritten kana (e.g. the ETL character database) would be the next step.

## Files

- `index.html`: the whole app (inline CSS and JS).
- `strokes.js`: KanjiVG stroke paths for all 142 kana (CC BY-SA 3.0).
- `dev/test_dict.py`: the dictation test (words, single kana, misspellings, missing and extra kana, blank rows). It loads js-aruco2 2.0.0 from jsDelivr, jsPDF 2.5.1 from cdnjs on demand, and fonts from Google Fonts.
- `sw.js`, `manifest.webmanifest`, icons: installable PWA that works offline after the first visit.
- `dev/`: the end-to-end test harness (see the docstring in `test_scan.py`).
