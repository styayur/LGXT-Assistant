# Assignment upgrade release notes

The [Windows desktop 4.1.0](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.1.0)
and [Windows Web 4.2.0](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.2.0-web)
Betas shipped on 23 October 2026 UTC. [Android 3.3.0](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.0-android)
followed on 25 October. See the [verification record](https://github.com/styayur/LGXT-Assistant/blob/main/docs/VERIFICATION.md)
for the checks specific to each channel.

The minor increments reflect additive assignment documents, contextual AI and recognition workflows. Desktop advances from 4.0.1 to 4.1.0; web from 4.1.0-web to 4.2.0-web; Android source from historical 3.2.1 to 3.3.0-android. Old workspace/chat files remain usable. Requiring explicit HTTP compatibility is an intentional security behavior change.

- Assignment workspace with original image, corrected question, LaTeX preview, Tiptap solution and source-selected question AI.
- Whole-image or percentage-crop recognition; edit and approve text/math before applying. Provider-neutral serialization and conservative, user-confirmed vision capability.
- “一键满分” retained with assignment/course/all scope, counted preview, explicit confirmation, sequential progress, cancellation and truthful unknown outcomes.
- HTTP access blocked by default, no downgrade or write replay, isolated image fetches, destination/content/resource checks and patched image/math dependencies.
- Recoverable schema-1 question files, previous-version backup and Markdown/Word/PDF export. Equations in Word/PDF are source; validated embedded editor raster images are also included.
- Separate Android visual/input improvements, zoomable original images, saved notes, contextual AI and recognition; no desktop rich editor/crop/Word/PDF parity claim.

At the time of the upgrade, the official HTTP endpoint responded; HTTPS was not verified. Insecure compatibility transmits passwords/tokens/grades in plaintext and shows a persistent warning. The upgrade tests included no real account login, grade writes, paid model requests or live OCR accuracy study was performed. Automated model and platform workflows use synthetic fixtures. Unknown models require capability confirmation. No vector retrieval, invented citations, comprehensive OCR, handwriting or diagram guarantee.

Android signing and emulator acceptance were still pending when the Windows
Betas shipped. Use only the checksum file attached to the corresponding release.
Do not install or use APKs from 3.2.0, 3.2.1 or 4.1.0-web. Check your backups
before uninstalling. See the [migration guide](https://github.com/styayur/LGXT-Assistant/blob/main/docs/android-beta.md).

Application license remains AGPL-3.0-only. Tiptap/ProseMirror MIT notices are distributed; prior attribution remains in NOTICE.md.

## Android build history

The project moved to Flet 1.0.5 and required OAuthlib 4.x to address
the October dependency finding. The [first Android build](https://github.com/styayur/LGXT-Assistant/actions/runs/40000566710)
could not obtain the required Pillow 13 wheel. A source build and
[native checks](https://github.com/styayur/LGXT-Assistant/actions/runs/40095767034)
preceded the 25 October [signed release](https://github.com/styayur/LGXT-Assistant/actions/runs/40167960538).
See the [security policy](../../SECURITY.md) for later advisories.
