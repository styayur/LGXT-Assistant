# Assignment upgrade release notes · October 2026

For Android 3.6.0 Beta, see the [migration guide](docs/android-beta.md) and
[security notice](SECURITY.md). Avoid the APKs attached to 3.2.0, 3.2.1 and
4.1.0-web. Verify an external backup before uninstalling.

**Android publication, 25 October 2026:** [v3.3.0-android Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.0-android) is published with a durable signing identity and a reinstall-required migration from historical 3.2.1. [Exact signed-APK/native acceptance](https://github.com/styayur/LGXT-Assistant/actions/runs/40167960538) and fresh draft/published asset verification passed. Source `e402b78e558cc763b0e1fad87991674bb8bc831f`. This status supersedes historical preparation/blocker statements below. See [installation/data migration](docs/android-beta.md) and [signing custody](docs/android-signing.md).

The October upgrade covered [Windows desktop 4.1.0](docs/releases/v4.1.0.md),
[Windows Web 4.2.0](docs/releases/v4.2.0-web.md) and
[Android 3.3.0](docs/releases/v3.3.0-android.md). These are beta feature releases; passing CI does not establish stable maturity. Availability is recorded in [verification](docs/VERIFICATION.md) and on each GitHub release page.

The minor increments reflect additive assignment documents, contextual AI and recognition workflows. Desktop advances from 4.0.1 to 4.1.0; web from 4.1.0-web to 4.2.0-web; Android source from historical 3.2.1 to 3.3.0-android. Old workspace/chat files remain usable. Requiring explicit HTTP compatibility is an intentional security behavior change.

- Assignment workspace with original image, corrected question, LaTeX preview, Tiptap solution and source-selected question AI.
- Whole-image or percentage-crop recognition; edit and approve text/math before applying. Provider-neutral serialization and conservative, user-confirmed vision capability.
- “一键满分” retained with assignment/course/all scope, counted preview, explicit confirmation, sequential progress, cancellation and truthful unknown outcomes.
- HTTP access blocked by default, no downgrade or write replay, isolated image fetches, destination/content/resource checks and patched image/math dependencies.
- Recoverable schema-1 question files, previous-version backup and Markdown/Word/PDF export. Equations in Word/PDF are source; validated embedded editor raster images are also included.
- Separate Android visual/input improvements, zoomable original images, saved notes, contextual AI and recognition; no desktop rich editor/crop/Word/PDF parity claim.

In October 2026, the official HTTP endpoint responded. HTTPS could not be verified. Insecure compatibility transmits passwords/tokens/grades in plaintext and shows a persistent warning. No real account login, grade writes, paid model requests or live OCR accuracy study was performed. Automated model and platform workflows use synthetic fixtures. Unknown models require capability confirmation. No vector retrieval, invented citations, comprehensive OCR, handwriting or diagram guarantee.

No physical ARM64 device acceptance was claimed. Windows packages required
checks against the intended source and tag. Each checksum applies only to the
corresponding release asset. The historical files and tags remain unchanged.

Application license remains AGPL-3.0-only. Tiptap/ProseMirror MIT notices are distributed; prior attribution remains in NOTICE.md.

## Before Android signing approval

The team resolved the OAuthlib blocker at that stage by moving to Flet 1.0.5
and requiring OAuthlib 4.x. The [first wheel attempt](https://github.com/styayur/LGXT-Assistant/actions/runs/40000566710)
could not obtain a supported Pillow 13 wheel for Android. The project built it
from source and ran the [Android 15 x86_64 candidate tests](https://github.com/styayur/LGXT-Assistant/actions/runs/40095767034).
Signing and the migration decision were still pending on 24 October. The
25 October release above records the outcome.

## Android 3.3 preparation update — 2026-10-24

Pillow 13.0.0 Android ARM64/x86_64 wheels and test APKs now build from verified source, using pinned build constraints. Images are fully decoded after structural verification and checked against MIME, byte/pixel/frame limits. Provider request paths enforce vision/image validation and bounded stream events. Mobile adds an offline materials library, atomic document/revision storage, explicit bounded backup import/export and session/view cancellation. Its text preview never loads Markdown image URLs.

Historical Android 3.2.1 has debug certificate SHA-256 `26c318acad5518ef0344e68e54bfb976a9ea23ab1d26a324f1c88c024ee86f49`; its key has not been located. Temporary CI signatures are test-only. A new durable identity for the same package requires explicit acceptance of reinstall/data-backup implications. Build number 4 and source version 3.3.0 do not establish a public release. See [Android research](https://github.com/styayur/LGXT-Assistant/blob/main/docs/research/ANDROID_LIMITATIONS.md), [guide](https://github.com/styayur/LGXT-Assistant/blob/main/docs/android-beta.md) and [verification](https://github.com/styayur/LGXT-Assistant/blob/main/docs/VERIFICATION.md).
