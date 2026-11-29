# Generation report · Pausanias 1.30.1

29 November 2026 UTC · Exchange run `2b2ae148d52446969e26aa008861e593`

The saved classical-texts launch and mounted checkout were verified. Pausanias fast-forwarded to `cced703f23bddc3d24f8c61b18c5d1e203ad796e`. Python 3.12.14, the frozen dependency sync, and the authenticated S3 catalogue read passed. The exchange claimed the snapshot, hydrated 205 accepted pages, and selected 1.30.1 from the validated PostgreSQL export of 3,170 passages.

## Page and checks

*Eros and Anteros* pairs close reconstructions of the altar at the Academy entrance and the altar within Athens. The facing folios passed the visual, orientation, historical and composition checks with anchors 1.1.4 and 1.1.5 and preceding pages 1.29.11–1.29.16. All eight fields fit their measured bounds. OCR recovered all 152 English words in the original order. The local Chromium reader loaded the canonical page and linked back to 1.29.16. The book built with 206 illustrations and the title sheet, and PDF page 207 passed visual inspection. [Page plan](page_plan.md) · [Review](review.md)

## Checkpoint and replacement

- Source commit `cd9a5ee9a02346b2b5d7445cde2854522b0d8c7b` was pushed to `main` and verified against the remote.
- Result `7bb47670e3fa425d9e326a6239b25a1a` checkpointed the accepted PNG and seven accompanying files. The exchange verified the immutable downloads before checkpointing. A fresh S3 catalogue read confirmed the result, accepted image, and all recorded checksums.
- The persisted draw was `0.6946610066680462`, above the `0.20` threshold. The S3 catalogue recorded `skipped` with an empty target.
- The result is pending the overnight Raksasa PostgreSQL import and website publication.
