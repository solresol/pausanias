# Pausanias graphic book · 21 December 2026 Australia/Sydney

The parent launched this run with the published `classical-texts` selector `7512863f-09f4-4e48-8323-0b0fc383a354~asenvcfg_90a558a103808191ac872767429b7689`. The live runtime reported the current published source version, and the mounted Pausanias, Zenobius, Prosodia Catholica, Word Garden and other classical-text checkouts matched the expected GitHub origins. The clean Pausanias checkout fast-forwarded from `1597fdd9bbcc25e2f015510b94f27cf789b5baf0` to `9f5944e3990e5fa9af8bce5c47d5f03a0c4e3d59` on `origin/main`.

The environment’s Python 3.12.14, frozen `uv` sync and authenticated read of the S3 export passed before the claim. Run `1a7aade47bb44f66ba4155881b5c54ba` claimed the export dated `2026-12-20T18:15:40.914675+00:00`, containing 3,170 passages and 3,170 translations. Hydration verified 227 accepted pages with the exchange. The catalogue selected 1.33.6 before and after hydration.

## New illustration · 1.33.6

*Mount Atlas* separates a near view of the reported crocodiles and the muddy spring from a distant interpretive view of the Atlantic-facing ridge. They flank a continuous paper band with two measured reading columns. The candidate was reviewed alongside anchors 1.1.4 and 1.1.5, and compared at thumbnail scale with 1.32.7 and 1.33.1–1.33.5. The composition occurs once in the candidate-plus-five window, and that window has no tall left translation sidebar. The coastal framing was revised to retain the crest and breakers. The complete 104-word reading fits at 56 px, and OCR recovered the full text with punctuation. [Page plan](page_plan.md) · [Review](review.md)

The local build produced 228 illustrated HTML readers and a 229-page PDF with the cover. Desktop and narrow Chromium checks verified the index link, loaded image, and previous-passage navigation. The reader uses a byte-identical copy of the reviewed PNG. The final PDF page showed both plate crops and all text.

Source commit `974fbe070aaae8f9e51466f548e1d144c8fc21d2` was pushed to `origin/main`. Result `4de197149d2a497ca09a0209a15b1a4d` checkpointed the PNG with SHA-256 `76382e567f39eb7fa7900d752d5824ce950a236354cc2b3efc6a7909a9e53926`. The exchange verified the immutable page and nine result files by downloading them from S3 and comparing their checksums. A separate S3 read confirmed the catalogue entry, pending import status and all ten immutable objects.

## Optional replacement

The persisted draw was `0.7405688666720194`, above the 0.20 threshold. The outcome was recorded as `skipped`, with no target selected. The new page awaits PostgreSQL import and website publication on raksasa’s next overnight run.
