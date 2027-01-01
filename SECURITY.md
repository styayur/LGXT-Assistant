# Security policy

> **Do not install or use APKs from 3.2.0, 3.2.1 or 4.1.0-web. The first two conflict with their checksums. The Web manifest omits the APK. [Verify backups before uninstalling](docs/android-beta.md).**

The [Android 3.6.0 Beta](docs/releases/v3.6.0-android.md) still contains
the Pillow module discussed [below](#dependency-advisory-exemption-25-december-2026).
Review the [migration guide](docs/android-beta.md) before changing versions.
Keep private backups outside app storage.

Current application license: AGPL-3.0-only. Report vulnerabilities privately through [GitHub security advisories](https://github.com/styayur/LGXT-Assistant/security/advisories/new). Never include passwords, tokens, AI keys, student identifiers, private course content or unredacted conversations in public issues.

## Platform transport evidence (24 October 2026, Singapore)

Credential-free `HEAD http://lgxt.wutp.com.cn/api` returned 302 to the same HTTP endpoint with a trailing slash. `HEAD https://lgxt.wutp.com.cn/api` failed during TLS handshake (Windows curl/Schannel error 35). Browser retrieval did not establish a usable HTTPS API. This proves neither universal HTTPS unavailability nor a working secure replacement. No username/password or token was sent during investigation.

The platform API defaults to HTTP. Authentication and platform data requests
require explicit consent to plaintext traffic. Operators with a verified
HTTPS service can set `LGXT_API_BASE` before starting the process. The client
does not change the scheme, disable certificate checks, fall back to HTTP
or follow redirects. A rejected login may display a short platform message.

HTTP traffic can be intercepted or altered. The Windows React and Tk clients
display a persistent warning. Android 3.5.0 and later explain the risk when
you enable compatibility and display the actual transport in Settings.
Changing this setting requires signing in again.

## Data on the device

- **Android.** The device-session option is selected by default when secure
  storage is available. Clear it before signing in on a shared device.
  The [encrypted session](mobile/src/session_state.py) includes the API address,
  username, token, cookies and timestamps. It expires locally after at most
  seven days. The app checks the API address and expiry before displaying a
  cached dashboard. It checks with the server before resuming live access.
  A network error can leave the saved session available for a later retry.
  Logout requests deletion of the saved session. The app keeps AI keys only
  in memory and never saves the platform password.
- **Local study data.** Account libraries and dashboard snapshots use separate
  app-private files without additional app encryption. Exported JSON can
  include question identifiers, images, selected sources, answers and saved
  discussions. Protect these files even though session credentials are excluded.
- **Windows.** Users can ask the client to remember platform credentials over
  HTTPS. The [React bridge](desktop/bridge.py) and [Tk login](ui/login.py)
  disable password saving for plaintext login. Windows stores saved credentials
  and AI keys in the operating system credential store.

## Image and editor boundaries

- Only HTTP(S), exact configured platform hostname, default ports, no userinfo/fragment, and globally routable DNS results are permitted. Plain HTTP requires the same explicit opt-in. No arbitrary external image hosts are trusted.
- An isolated image session sends no LGXT Authorization, cookies, ambient proxy or netrc credentials. No redirects are followed. DNS destinations are checked; the trusted platform DNS itself remains an infrastructure trust assumption.
- Stream responses with finite connect/read timeouts, 8 MB encoded-byte limit, 20 million decoded pixels and one frame. Decode and verify PNG, JPEG and WebP with Pillow under the [restrictions below](#dependency-advisory-exemption-25-december-2026). Reject SVG and non-image responses. Failures do not include sensitive URLs.
- Question analysis and image recognition both send [question context](mobile/src/question_documents.py)
  to the configured service. This can include the course and assignment names,
  question ID, original and corrected text, LaTeX, solution, prior discussion
  and selected source excerpts. Recognition includes the question image.
  Analysis can include an image when selected.
- AI image attachments are base64-decoded with strict MIME/content/size checks before provider serialization. Text fields, source lists, model output and document versions are bounded and validated.
- Markdown does not execute raw HTML. KaTeX uses `trust:false`, `maxExpand:1000`, `maxSize:20`. Automatic remote chat images are blocked. Rich editor imports escape raw HTML, reject remote image links and strip pasted HTML images. Model output is untrusted; recognition accepts exactly `text` and `latex` strings.
- File imports are explicit, bounded and local. Export IDs/names are cleaned to prevent path traversal. PDF markup escapes external question names and answers. Exports never fetch model-supplied image URLs.

## Dependency advisory exemption (25 December 2026)

`GHSA-rr9w-vmjp-9cg9` / `CVE-2026-137940` (published 2026-12-22) reports that Pillow `<=13.0.0` raises a hardware divide exception when `PIL.ImageMath` evaluates an integer division or modulo of `INT32_MIN` by `-1`, which a crafted mode-`I` TIFF can supply. CVSS 4.0 `AV:L/AC:H/AT:P/PR:N/UI:P` with availability impact only; no confidentiality or integrity impact. On 25 December 2026 the upstream correction in [Pillow #10641](https://github.com/python-pillow/Pillow/pull/10641) had yet to reach a PyPI release. Recheck the advisory and the selected version before each build.

For new Android builds, the Pillow source recipe removes the unused native
`PIL._imagingmath` extension. Wheel and final APK checks reject the module
and its Flet loader references. Both image opens restrict decoder selection.
The 3.6.0 Beta still contains the native module in both ABIs. This change
does not fix that download, PyPI wheels, desktop packages or the upstream
version alert. Keep the alert open until a verified dependency update.

The original review found no application calls to `PIL.ImageMath`. It
covered the mobile and desktop clients, Web entry point, assignment tasks,
exports and document code. The Android recipe omits libtiff. For the current
decoder restrictions see [the tests](tests/test_decoder_scope.py) and
[Android build recipe](scripts/build_android_wheels.sh).

The [workspace audit](.github/workflows/security.yml), [Android dependency
audit](.github/workflows/android-security.yml), both [APK audit steps](.github/workflows/android-apk.yml)
and wheel build exempt this advisory ID. Remove the exemption when a fixed
version is available or if a path starts using ImageMath or decoding TIFF.
These audit flags do not dismiss Dependabot alerts. Review the mobile
manifest and requirements separately when updating the dependency.

## Request and batch semantics

Read-only POST endpoints are explicitly enumerated; they have at most two retries by default, configurable 0–3, exponential delay with jitter and bounded Retry-After handling. When Retry-After exceeds the supported waiting budget, return the rate limit without retrying early. Short-lived list caches suppress repeat requests. Question retrieval is sampling, not documented pagination; sequential collection is bounded and never promises a complete question bank.

Writes and paid AI generation are never automatically replayed. Submission timeout, connection loss, malformed confirmation, redirect or 5xx produces `verification_required`. A platform acknowledgment is `succeeded`, not independent verification of final grade. No reliable verification endpoint or idempotency support has been established. Check the platform before repeating ambiguous writes.

Batch previews list exact affected assignments and target score. A five-minute, one-use preview token gates React batch execution. Legacy uses the same domain plan and executor with an explicit confirmation. Writes are sequential (one in flight); cancellation stops future writes and does not roll back committed changes. The Windows audit retains at most 500 timestamp/hashed-item/status/score entries and stores no account names, credentials or response text.

## Local service

The browser server remains bound to `127.0.0.1`, uses a random per-run credential, checks Host and exact Origin and accepts only a fixed RPC allowlist. Browser launch credentials are moved from the fragment into sessionStorage and removed from the address bar. They are not kept in localStorage. No LAN exposure, permissive CORS or credential logging was added. Remote AI HTTP is rejected except explicit loopback model services.

## Supported artifacts and limitations

New Windows releases require source tests, UI checks, dependency/security scans, exact-tag builds and real packaged startup checks. Historical binaries do not acquire these fixes. Android source checks are separate from signing/device verification; without those gates, no production Android release is published. See [verification](docs/VERIFICATION.md) and [channel policy](docs/release-channels.md).

## Android signing history

The [3.3.0 Beta](docs/releases/v3.3.0-android.md) introduced the durable
signing identity on 25 October 2026. The [earlier signing and wheel
blockers](RELEASE_NOTES.md#before-android-signing-approval) describe
preparation for that release. Follow the [signing procedure](docs/android-signing.md)
for a new build. A later source change cannot update an existing APK.
