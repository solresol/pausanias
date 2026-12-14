# Pausanias graphic book · 14 December 2026 Australia/Sydney

The launch specified the saved classical-texts selector `7512863f-09f4-4e48-8323-0b0fc383a354~asenvcfg_90a558a103808191ac872767429b7689`. The parent verified it in the live catalogue with its Pausanias mount. The shell matched the selected Cloud instance. Its source configuration and published version matched the recorded classical-texts provenance. The Pausanias, Zenobius and Prosodia Catholica origins and initial revisions also matched the recorded mount fingerprints. [Recorded classical-texts provenance](../1_29_8/page_plan.md)

The clean Pausanias checkout fast-forwarded from `1597fdd9bbcc25e2f015510b94f27cf789b5baf0` to `87b5dca6ba48e61ca7e5b977ac5437e488bbefdc` on the verified `solresol/pausanias` origin. The required Python reported 3.12.14, frozen dependency sync passed, and the existing AWS binding authenticated a signed read of the expected S3 SQLite header.

Run `dce1b7203acb4670871c57e5701a123e` claimed the export dated 13 December at 18:15:40 UTC. The validated corpus held 3,170 passages and 3,170 translations. The standard hydrate command verified 220 accepted PNGs. Both `begin` and post-hydration `next` selected **1.32.6**.

*The spring of Macaria* places two ordered reading fields in opposite corners of a continuous painting of the spring and reedbeds. It passed native-size review against 1.1.4 and 1.1.5, equal-width review against 1.31.6 and 1.32.1–1.32.5, and measured fitting of all seven text fields. Independent OCR verified all 149 words and punctuation from both the PNG and the final page of the 222-page PDF. The 221-reader local build passed desktop and narrow-viewport Chromium checks. [Page plan](page_plan.md) · [Visual and output review](review.md)

Source commit `d8d45b9114e2dfcd0dd0919b569f31ecfaec4297` was pushed and verified on `origin/main`. The exchange read back the PNG and five source and component files before conditionally checkpointing result `400883cfeb204634847fae9d69bb96c2`. A separate S3 catalogue read and object downloads verified the page, the five files and the pending import status. Page SHA-256 `fb6886248cd5ca4955f45f971106b748bb0b6fd5a6113faeeda0c3178f18964f`.

The single persisted replacement draw was `0.3034078568163149`. It exceeded the 0.20 threshold. S3 confirmed the outcome `skipped` with an empty target. The checkpoint awaits the next overnight PostgreSQL import and website publication on raksasa.
