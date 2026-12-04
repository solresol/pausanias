# Review · Pausanias 1.31.2

The 3840 × 2560 page repeats the validated, PostgreSQL-exported English verbatim. The renderer uses `graphic_book_corpus.load_translation()` and the portable `graphic_book_fonts` configuration. All measurements use actual serif glyph bounds with a 12 px minimum inset. Joining the measured lines recovers the exact 604-character, 103-word export. Native-size OCR independently recovered the same words and punctuation in order.

| Field | Size | Lines | Measured ink bounds |
| --- | ---: | ---: | --- |
| Passage and region | 37 px | 1 | (110, 90)–(912, 117) |
| Title | 106 px | 1 | (106, 171)–(1272, 254) |
| Complete English | 55 px | 12 | (110, 331)–(1614, 1144) |
| Reconstruction caption | 42 px | 1 | (110, 2305)–(1700, 2346) |
| Relay heading | 32 px | 1 | (110, 2421)–(688, 2444) |
| Relay line | 49 px | 1 | (110, 2476)–(2963, 2524) |

The final proof preserves both faces, the intact sheaf, the prow, the furled yard and the island profile. Native-size inspection shows fine wheat heads and cord, believable hands and textile folds, dimensional limestone and water, and readable timber and rigging. The foreground handoff, midground boat and harbour mouth give the passage three distinct depths. The caption and heading identify the place and the reconstruction. The relay line explicitly includes the transit through Greece and the Athenian leg to Delos. The illustration leaves the contents of the sheaf concealed. Apollo’s temple and Erysichthon’s tomb and return stay in the complete reading. The clothed figures and scene passed the suitability review. All wording was added locally.

The comparison against craft anchors 1.1.4 and 1.1.5 and against 1.29.16, 1.30.1–1.30.4 and 1.31.1 confirmed clear orientation, variety and a different large-scale art and text mass from the preceding two. The upper corner ends before mid-height. The scene runs across the page below it. The slight reduction of the paper field after the first proof clears the bow and gives the nearer face room.

The full local build checked 210 accepted PNGs against catalogue digests and used the existing S3 title-page PNG verified against its manifest digest. It produced 211 illustrated readers and a 212-page PDF including the title page. The contents entry and local Chromium reader loaded the reviewed image, and the Previous and PDF links responded. PDF page 212 was rasterized and checked for full art and lettering. The reader image is byte-identical to the canonical PNG.

| File | SHA-256 |
| --- | --- |
| `graphic_book/images/1/31/2.png` | `9c5e4961f7da8c71754f25b27831c5177677eefbe908bf301329cb823812b03f` |
| `prasiai.png` | `f8cb5801512f3d426cbc49602e9dd9a860774088494ee4158614edb4920a9b18` |

The canonical render reproduced the reviewed proof byte for byte.
