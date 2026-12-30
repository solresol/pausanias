# Pausanias: Cloudflare hybrid static publishing

This migration keeps the existing URL structure and avoids adding a Workers
paid plan. The generated public site is served mostly by Workers Static
Assets. Only the illustrated book PDF exceeds the 25 MiB asset limit; it is
stored as an immutable SHA-256-addressed object in a dedicated private R2
bucket and served at its existing URL by the Worker. Directory slash redirects,
explicit .html URLs and directory indexes are preserved. The Worker never
loads database data or repository source. The old origin's unlinked SQLite
dump and interrupted-rsync dotfile are deliberately not replicated.

The one-time operator bootstrap creates (or validates) one exact Worker
`pausanias-static`, one private bucket `pausanias-large-media` and a verified
initial immutable version. No production domain or route is attached by
`prepare.py`. The staging worker uses the account's workers.dev URL; compare
all generated paths and test the public route, including 404s and byte ranges,
before attaching the single canonical hostname route.

## Local configuration

Under the existing Raksasa Pausanias service account
`~/.config/pausanias-cloudflare/` mode 0700, provision owner-only regular JSON
files (0600). Do not add these files to Git or use a global account key:
- `worker-token.json`: account-owned token scoped to Individual Workers Editor
  for this Worker only, with its token id and value.
- `r2-token.json`: account-owned Bucket Item Write token scoped to this one R2
  bucket, with token id and value (S3 API uses token ID and SHA-256 token value).
- `metrics-token.json`: separate, read-only aggregate R2 storage-metadata token,
  only to enforce the conservative account free-tier ceiling.
- `verified-release.json`: verified active immutable Worker version,
  corresponding PDF key and manifest SHA-256, plus the previous verified
  release and retired object keys, if any. The service refuses publication if
  the active version changed outside this journal.
- `publish-mode`: one of `merah`, `staging`, `dual`, or `cloudflare`.

The existing cron stays at 05:15 local. The default remains `merah` until the
operator bootstraps the credentials and journal and chooses another mode.
`staging` and `dual` also maintain Merah. `cloudflare` publishes only to
Cloudflare and no longer depends on Merah.

## Release sequence

`prepare.py` validates a fully built public site tree (no dotfiles, database
dumps, unexpected extensions, symlinks, empty/missing required PDF), hashes
each file, generates only missing directory indexes, and caps Static Assets
at 20,000 files of at most 25 MiB each. No source database or research working
directory is uploaded. The immutable PDF is uploaded using S3 multipart,
downloaded and hashed in full; a prospective oversized update stops rather
than create unplanned charges. The local cap is 500,000,000 bytes for all
Pausanias PDF objects including at most active, previous and staged; the
aggregate R2 cap is 9.5 GB. If storage grows beyond either cap, the cron will
report failure and the last public release stays active.

For the one-time administrator-led cutover, manually run the publisher with
`--mode production-canary` while the canonical route is still unattached.
This creates the production-enabled version and verifies it at the staging
workers.dev URL. The daily cron never selects this operator-only mode.

The publisher uploads a new Worker version, then deploys exactly its returned
version ID at 100% using the scoped token (does not modify routes or DNS).
It reads back the active deployment, hashes representative HTTP files and
aliases, checks the SHA-256-specific PDF ETag, range endpoint and forbidden 404s.
The canonical hostname already uses Cloudflare Web Analytics; verification
accepts exactly one established host analytics beacon injected immediately
before the HTML body close, while hashing every other byte. Stage checks
remain byte-exact without this exception. No zone analytics setting is changed.

API readback can precede edge propagation. During deployment and rollback,
a 200 response matching the outgoing file or directory index digest exactly
allows retries every three seconds for a 60-second window. Each retry runs
the full verification from the beginning. Other errors retain the three-attempt
limit. Neither a cache HIT nor a known old digest counts as success. The
publisher checks the active version again before recording the release.

On verification
failure it rolls back to the prior verified version only if the active version
is still the failed version. An unexpected concurrent change stops safely.

After successful verification it atomically updates the private release
journal and manifest. Only exact content-addressed keys that belong to
superseded verified releases can be pruned, retaining the active and
immediately previous PDF and preserving all Git/S3 source content. Failed
unverified orphan objects need operator review, not broad bucket deletion.
The canonical site keeps its stable PDF URL.

While rolling out, retain the current Merah content and proxied origin DNS,
attach only the exact Pausanias Worker route after verification. The Worker
forwards valid GET/HEAD ACME challenge requests to the retained origin during
this period. To restore the legacy service, remove only that exact Worker
route while Merah remains current, or deploy the previous known verified
Worker version (which still has its PDF object). Do not remove Merah's site
until separately authorized after a normal daily publish has succeeded.

## Tests

`node --test deploy/cloudflare/test_worker.mjs`

`uv run pytest tests/test_cloudflare_prepare.py tests/test_cloudflare_publish.py`
