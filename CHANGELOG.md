# Changelog

## Android 3.6.0 Beta · Continuity — 26 December 2026

- Show a scoped, timestamped assignment snapshot before session revalidation. Keep cached rows separate from live completion and partial results.
- Group deadlines in UTC+8 and export one assignment or the selected pending list as an ICS file.
- Separate account libraries from unassigned schema-1 documents. Recover drafts and prior text, search, mark, restore and export Markdown.
- Keep package and signer identity, versionCode 11. [Migration and limitations](docs/releases/v3.6.0-android.md).
- [Published pre-release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android) from `bd12450a5d5fd7e461766c3d45cdfa1f06350dc9`. The APK is 117,494,082 bytes with SHA-256 `475c672446a1b800534265e89e18e44e59e6b502b02b570b67f0b7da4b50421e`. Verified upgrades from 3.5.0 and 3.3.2 on x86_64 emulators. [Evidence and limitations](docs/VERIFICATION.md).

## Android 3.5.0 Beta · Focus — 26 December 2026

- Home no longer carries a permanent plaintext-HTTP banner. Enabling plaintext compatibility explains the risk once, settings keep showing the real connection state and the risk note, and TLS validation, credential storage and network limits are unchanged. Consent state is never presented as a secure connection.
- Course access state (`active` / `inactive` / `restricted` / `unknown`) is tracked separately from assignment load state and from the user's statistics choice. A course without a bound 图书增值码 is recognized from upstream business text as a definite state, not a load failure: it is excluded from home course counts, homework totals and the todo list by default, renders no red error card and no retry button, stays listed in the course tab with a quiet label, and returns to the counted set when a later activation check succeeds. Transport failures, permission errors, timeouts, invalid login and empty assignment lists are never mapped to "not activated".
- The todo card's filter icon is the single entry point for the statistics scope: automatic mode (default) or a manual selection with per-course state badges, a live count, restore-to-automatic and save. All home metrics derive from one effective course set.
- The scope selection persists per account in the existing local store under a versioned key, keyed by stable course identifiers rather than display names, and survives restart, account switch, rename, reorder, added or removed courses, corrupt or unknown identifiers and an explicit reset. An intentionally empty manual selection is preserved; upgrading without a stored choice starts in automatic mode.
- Completion claims are conservative: "all selected courses are finished" requires a non-empty scope with every selected course loaded and nothing outstanding; a partially counted scope says so; genuine load failures are aggregated into one hint with a details list and retry limited to the courses that actually failed.
- Adding 87 Focus regressions (access-state classification, scope selection and persistence, statistics correctness, dashboard wording and rendered UI) on the existing Flet test harness, plus a staged browser renderer acceptance script and synthetic 7-course / 29-assignment fixture. No new runtime dependency, transport rewrite, backend or design-system work.
- Published as [v3.5.0-android](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.5.0-android) from `d9edec1a96aa39dbbf65d2a3489020ede89d084c`: a 117,469,506-byte pre-release APK, SHA-256 `88fa6dac5028ee1391a5a2154d6042f453f208afe769b874496eee72b2d6ff3c`, verified by emulator upgrades from the public 3.3.2 and 3.4.1 Betas. One unreachable Pillow advisory is exempted with recorded evidence. See [verification](docs/VERIFICATION.md) and [release notes](docs/releases/v3.5.0-android.md).

## Android 3.4.1 and 3.4.0 Betas · 20 December 2026

- [3.4.1](docs/releases/v3.4.1-android.md) kept the certificate and standardized the JAR certificate entry. Emulator upgrades passed. The reported vivo installer warning remains unverified on the phone.
- [3.4.0](docs/releases/v3.4.0-android.md) switched to a light interface in both system modes and kept the note save controls visible in the editor.

## Android 3.3.3 Beta · 2 December 2026

[Published Android Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.3-android) from `71e3602adb066461ca15c4e77335452718924deb`. This update followed the [3.3.2 privacy release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.2-android).

- Bound dashboard and course requests with a shared deadline, limited retries and a watchdog so an offline refresh cannot stay on the loading view.
- Keep the encrypted session and last loaded courses when a refresh fails because of DNS, timeout or a server error. Return to login only for explicit logout or a confirmed authentication failure on login, userInfo or myCourses.
- Isolate a failed course, retry it without discarding successful courses, and do not present incomplete coverage as all work complete. A valid empty assignment list stays distinct from a load failure.
- Cancel the in-flight client on logout and ignore a stale dashboard commit after navigation or logout.
- These checks used synthetic account and course data. The original issue was not retested with a real account.

## Earlier login changes

- Keep the authenticated client and display the platform’s response when login fails.
- Ask before sending credentials over HTTP. The initial implementation remembered only that choice. [Android 3.3.1](docs/releases/v3.3.1-android.md) added optional encrypted session restoration. Passwords remain excluded.
- Physical-device login and OCR accuracy remained unverified.

## Android 3.3.0 Beta — 25 October 2026

- Publish [v3.3.0-android](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.0-android) from `e402b78e558cc763b0e1fad87991674bb8bc831f` with the durable Beta certificate. Historical 3.2.1 requires backup and reinstall.
- Build security-patched Pillow 13 for ARM64/x86_64; preserve image/resource validation and full decoding.
- Improve offline notes, backup/recovery, HTTP warnings, cancellation and single-use confirmation. Restore only after the import dialog has closed; duplicate/late events preserve the previous revision.
- Verify the exact release-signed APK in Android 15 x86_64, including HTTP rejection, same-certificate reinstall with notes retained, and export/edit/import recovery. 129 Python tests and 18 native fixture self-checks pass; the release tests used synthetic data. A [separate login check on 20 November](docs/VERIFICATION.md#real-account-apk-follow-through--20-november-2026) covered the exact 3.3.0 and 3.3.1 APKs on an emulator.

## Android 3.3.0 preparation before signing approval

- Build Pillow 13.0.0 Android ARM64/x86_64 wheels from hash-verified source with pinned NDK, CPython support and build constraints; retain full PNG/JPEG/WebP validation without a vulnerable downgrade.
- Fully decode accepted images and enforce response MIME equality. Validate vision capability/images on every provider request path and bound streamed events before parsing.
- Fix cancelled login, late view updates, duplicate submissions and Android lifecycle handling; keep HTTP warnings outside scrolling content.
- Add offline local materials, atomic document/revision saves, visible save state, bounded backup import/export and recovery of damaged stores. Keys remain in session memory; insecure login does not save credentials.
- Add actual APK metadata/signature checks, native Android emulator acceptance, separate synthetic fixture APKs and a twelve-input mock OCR regression corpus.
- Record historical signing fingerprint and the missing upgrade identity. Do not publish test/debug keys or claim an Android 3.3 release before final gates.

## Release verification follow-up

- Resolve draft releases through the supported GitHub CLI lookup and verify source, bytes, checksums, metadata and channel before publication.
- Add a maintainer finalizer that downloads and launches the immutable tagged assets, without overwriting tags or historical assets.
- Record the Android patched-wheel/signing/device blockers and align bilingual channel links.

## 4.1.0 desktop / 4.2.0-web / 3.3.0-android source candidates

- Add assignment-bound original-image, corrected LaTeX, rich solution and source-oriented AI workflows.
- Preserve 一键满分 with scoped preview, confirmation, sequential progress, cancellation and unknown-outcome handling.
- Block default plaintext authentication; isolate and bound trusted image retrieval; prohibit redirects and automatic write replay.
- Add recoverable schema-1 documents and Markdown/Word/PDF exports with explicit source-math limitations.
- Improve the separate Flet Android UI, image zoom, saved notes and explicit contextual recognition/AI.
- Patch Pillow/KaTeX dependencies and document the editor/license decision and channel release gates.
- The Android package was held for signing and device checks until the 25 October 2026 Beta release. Published Windows state is recorded in docs/VERIFICATION.md.

## Earlier governance work

- Document canonical architecture and release-channel boundaries.
- Standardize repository governance, issue forms, dependency automation, and
  Windows/frontend CI.
- Preserve the project-specific licensing notice separately while restoring a
  machine-recognizable GPL-3.0 license file at that point in the project. See [NOTICE.md](NOTICE.md) for the licensing history and [LICENSE](LICENSE) for the current AGPL-3.0-only terms.

## 4.1.0-web

- Add the Windows local browser channel with shared course, workspace, AI chat,
  export, and session recovery behavior.

## 4.0.1

- Add the modern Three-column desktop UI, startup recovery, WebView2 guidance,
  streaming AI responses, session tools, and export compatibility.

## 3.2.1

- Stabilize Android login and the mobile course/assignment flow.
- Modernize the legacy desktop visual system and packaging.
