# Generation report · Pausanias 1.31.1

3 December 2026, Australia/Sydney · Exchange run `4f49096c38d14694b5183d1187bfdd34`

The parent confirmed the exact saved classical-texts launch selector against the live catalogue. The mounted Pausanias origin and revision `1597fdd9bbcc25e2f015510b94f27cf789b5baf0` matched that catalogue. Python 3.12.14, frozen dependency sync and the existing AWS binding check passed. The clean source checkout fast-forwarded to `fe3e9bfec32fa872a7ccf119fa4644a22b5aa3cb` for the current source history. The exchange verified 209 accepted pages and selected 1.31.1 from the validated PostgreSQL-exported SQLite corpus.

## New page

*Sanctuaries of Attica* pairs a tall reconstruction of the coastal altar and temple at Zoster with a shaded relief of Attica and a continuous reading. The four-column front and partly screened temple flank reflect the correction to the first proof. Craft anchors 1.1.4 and 1.1.5 and the six preceding pages, 1.29.15–1.29.16 and 1.30.1–1.30.4, were inspected. The final layout occurs once in the candidate-and-five window. All 15 measured fields passed, and OCR recovered the complete 112-word export in order with punctuation. A repeat render matched the canonical PNG bytes. The local HTML reader and PDF page 211 passed inspection in the 210-illustration build. [Plan](page_plan.md) · [Review](review.md)

Source commit `0d191b24dcb2e5c0b0b50c105bc9c0ff417856c7` was pushed to `main`. The exchange read back the PNG, both component images and all six source files before checkpointing result `15898c20169d4646814a59fc15b838de`. An independent S3 catalogue read confirmed all eight result-file records and page SHA-256 `8052163a5bbea92809d85b58c238a4f20741d033c4a52527b787b057d9f96328`.

## Optional replacement

The persisted draw was `0.02283706318204315`. The single candidate order excluded the six newest pages, 1.1.4 and 1.1.5, and previously accepted replacements identified from the catalogue and earlier tracked reviews. After those exclusions, 1.26.6 and 1.25.6 were inspected first and had other reading layouts. 1.22.1 was the first with the tall left translation panel and large right scene. The exchange persisted 1.22.1 as pending before art generation.

*Hippolytus in Athens and Troezen* uses unequal aligned pictures over one uninterrupted reading. It passed native-size and thumbnail comparison against the original, 1.21.2–1.21.7 and 1.22.2–1.22.3. The seven measured fields and complete 81-word OCR passed, as did the temporary HTML reader and 211-page PDF with only the candidate substituted at PDF page 129. The original local PNG, render source, plan, prompts and component art retain their checked hashes. [Replacement plan](../1_22_1/revisions/2026-12-03/page_plan.md) · [Replacement review](../1_22_1/revisions/2026-12-03/review.md)

Source commit `2e0409024faf1c39013368a01b6e0732f67b7cc5` was pushed to `main`. The exchange verified the former canonical PNG against its catalogue SHA-256 `a165295968f5a44b93be1dbffcae76e0b6e82ec5ab856c3030806e63af703050` and archived it. The candidate SHA-256 is `43c84ce8558b0265f101fce7bd42bb69407024cf36b1e522dffd9d6d70276b76`. The exchange verified the replacement PNG and its seven new files, then checkpointed `b3a6baaf77fd42bb8b3eab64f476896e`. An independent S3 download matched the archive hash. The catalogue readback confirmed the replacement and all eight file records including that archive. The persisted outcome is `accepted`.

Both checkpoints await Raksasa’s overnight PostgreSQL import and website build.
