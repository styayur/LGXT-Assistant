# Canonical architecture and channel boundaries

## Android Continuity

The Flet view stack owns navigation and cancellation. Dashboard commits are fenced by account, view and request generation. `session_state.py` verifies the lifetime and origin of an encrypted session before local snapshot use. The app then calls the platform to validate that session before requesting fresh course data. `continuity.py` projects allowlisted course and assignment fields into a bounded snapshot under an origin/account digest. Only a completion bit survives from the grade. Partial failures retain older rows separately from live totals. `deadlines.py` normalizes explicit times and serializes RFC 5545 events. Transport, retries and provider validation remain shared.

`notebook.py` serializes draft writes and debounced saves by editor generation. Each account has separate schema-1 stores for notes, drafts and dashboard state. The original store continues to hold unassigned notes, login preferences and Focus scope. No automatic ID adoption occurs. JSON import validates the entire document set before atomic replace. Backup selection, application-private storage, and offline visibility are described in the [Android guide](android-beta.md). A local namespace is not encryption. See the [release history](../CHANGELOG.md).

LGXT Assistant shares Python domain code across clients. Android is the
active client. Keep shared changes compatible with the historical Windows
clients.

## Current channels

| Channel | Entrypoint | UI boundary | Release status |
| --- | --- | --- | --- |
| Windows desktop | `default.pyw` | `desktop/` bridge + built `frontend/` React UI | Historical releases |
| Windows web | `web_app.py` | built `frontend/` served by the local Python process | Historical releases |
| Android | `mobile/src/main.py` | Flet client | 3.6.0 Continuity on the [Android Beta channel](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android). Historical 3.2.1 requires reinstall |
| Legacy Tk | `default.pyw --legacy` | `ui/` package | Compatibility support; not the target for new product work |

Android uses Flet and Python. The app imports the shared transport, provider and document modules directly from `mobile/src`; no Windows binary dependency is shipped to Android. The Android build compiles its own Pillow 13 wheel using the pinned source recipe in `scripts/build_android_wheels.sh`, supplied through `PIP_FIND_LINKS`. The recipe disables unused font/TIFF extensions and preserves PNG/JPEG/WebP decoding. Desktop requirements remain platform-compatible.

Mobile work captures session/view generations so stale worker completions cannot navigate a newer page. Navigation and background lifecycle events stop local AI reception. A separate fixture entry is copied only into a test APK; the ordinary APK keeps the production entry. Emulator reruns may reuse a candidate only after app/dependency source comparison.

Local notes use schema-1 app-private JSON, bounded to 32 MiB. Writes flush then atomically replace; the current document and previous revision commit together. The offline entry on the login screen opens only the unassigned library. Access to account notes requires login or restoration of a valid local session. Each library has its own backup. Corrupt/future data is preserved rather than silently reset. See [Android research](research/ANDROID_LIMITATIONS.md) for limits and [Android guide](android-beta.md) for backup behavior.

## Core domain

`api.py`, `tasks.py`, `exporter.py`, `config.py`, and the desktop storage/service modules own platform login, course/assignment retrieval, export orchestration, preferences, and local persistence. UI clients should call these boundaries instead of duplicating remote protocol or storage behavior.

## UI boundary

- `frontend/src/` is the React UI source for desktop and web.
- `desktop/bridge.py` is the trust boundary between the local web view and Python.
- `mobile/src/main.py` owns Android navigation and mobile-specific rendering.
- `ui/` owns the legacy Tk interface and should receive compatibility fixes only unless a migration is explicitly planned.

## Persistence boundary

Desktop data lives under `%APPDATA%\LGXT-Assistant`. Credentials use the operating-system credential store, not plain project files. Web mode must not silently create a second competing source of truth; shared storage behavior must be explicit and documented.

## External service boundary

The LGXT platform is accessed through the user's own account. AI requests go only to the provider configured by the user, using that provider's endpoint and key. The local web service binds to loopback by default and is not a public server.

## Extension points

- New AI providers should use the existing provider abstraction rather than branching in every React component.
- New export formats belong behind the exporter/service boundary.
- New channels must document storage, credential, packaging, and release-version behavior before implementation.
- New legacy features must not bypass the current desktop/web bridge.

## Release boundary

Channel versions may differ. Release asset names must identify platform and channel, and release notes must state known limitations. The [Android signing procedure](android-signing.md) verifies the signed build
before tagging its exact source. The publisher validates the tag and the draft
assets before making a Beta public.

The [app manifest](../mobile/pyproject.toml) and [mobile requirements](../mobile/requirements.txt)
specify Flet and secure storage 1.2.2. The [APK workflow](../.github/workflows/android-apk.yml)
still selects Flet CLI 1.1.4 and Flutter 3.47.9 for the reviewed
[privacy backport](../scripts/apply_flutter_autofill_backport.py).
Check SDK and application compatibility on the actual APK before release.
The synthetic browser run uses the app’s Flet version and cannot validate
the Android build toolchain.


## Assignment document upgrade (schema 1)

`mobile/src/lgxt_transport.py`, `model_transport.py` and `question_documents.py` are the canonical portable Python modules. Root `api.py` / `question_documents.py` and `desktop/models.py` re-export them, so Flet packaging contains the same transport, provider and document validation as Windows. They do not depend on desktop storage or Tk. `tasks.py` owns sampling, batch planning and the sequential executor; `desktop/bridge.py` owns one-use confirmations, job cancellation, provider serialization and atomic Store integration.

React keeps its existing course/source navigation, workspace files and chat. `QuestionDocument.jsx` adds an original/corrected/solution/AI boundary inside the assignment page. `SolutionEditor.jsx` uses MIT Tiptap and local KaTeX math nodes; Markdown is the canonical recoverable representation. Flet keeps its own controls and mobile notes UI, using the shared modules rather than embedding a second HTTP implementation.

Question files are keyed by SHA-256 of course/work/question IDs. Schema 1 records source image/text, recognition, corrections, solution Markdown, explicitly selected source excerpts, platform answer and timestamps. Saves are atomic with a previous-version copy. Unsupported versions are refused without overwriting. Existing workspace/conversation files are unchanged. Source references name only actual supplied context; no retrieval/citation service or vector database is implied.

See [Security](../SECURITY.md) for transport rules, [editor decisions](editor-decision.md) for conversion limitations and [the guide](user-guide.md) for instructions. Platform success acknowledgment is distinct from independent final-grade verification, which is not available.

Flet 1.0 migration uses current Button/BoxFit/dialog APIs and a bounded atomic `mobile/src/local_store.py` under the durable FLET_APP_STORAGE_DATA directory. Legacy SharedPreferences migration reads only the saved username and removes the old password; no credential is written there.
