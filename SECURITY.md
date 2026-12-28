# Security policy

> **Do not install or use APKs from 3.2.0, 3.2.1 or 4.1.0-web. The first two conflict with their checksums. The Web manifest omits the APK. [Verify backups before uninstalling](docs/android-beta.md).**

**Android publication, 25 October 2026:** [v3.3.0-android Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.0-android) is published with a durable signing identity and a reinstall-required migration from historical 3.2.1. [Exact signed-APK/native acceptance](https://github.com/styayur/LGXT-Assistant/actions/runs/40167960538) and fresh draft/published asset verification passed. Source `e402b78e558cc763b0e1fad87991674bb8bc831f`. This status supersedes historical preparation/blocker statements below. See [installation/data migration](docs/android-beta.md) and [signing custody](docs/android-signing.md).

Current application license: AGPL-3.0-only. Report vulnerabilities privately through [GitHub security advisories](https://github.com/styayur/LGXT-Assistant/security/advisories/new). Never include passwords, tokens, AI keys, student identifiers, private course content or unredacted conversations in public issues.

## Platform transport evidence (24 October 2026, Singapore)

Credential-free `HEAD http://lgxt.wutp.com.cn/api` returned 302 to the same HTTP endpoint with a trailing slash. `HEAD https://lgxt.wutp.com.cn/api` failed during TLS handshake (Windows curl/Schannel error 35). Browser retrieval did not establish a usable HTTPS API. This proves neither universal HTTPS unavailability nor a working secure replacement. No username/password or token was sent during investigation.

The known official HTTP base remains accurately recorded. Every HTTP API operation is blocked unless the user explicitly opts into insecure compatibility. That choice may be remembered; passwords are never persisted. Android may optionally save the origin-bound token and same-origin cookies in Keystore-backed encrypted storage for up to seven days, with server validation before restoration. No plaintext session fallback exists. The HTTP platform address is not rewritten to HTTPS, and certificate validation is not disabled. No HTTPS-to-HTTP fallback exists. A verified HTTPS base may be configured by the operator; certificates are always validated normally. Redirects on authentication, reads, writes, images and model generation are disabled, including an HTTP-to-HTTPS upgrade. Error messages do not echo exception URLs, tokens or request bodies. A short platform msg is shown so a rejected login can be distinguished from a network failure.

In insecure mode the React and legacy Tk interfaces display persistent warnings. Android 3.5.0 and later keep the notice out of the home layout instead: the risk is explained once when plaintext compatibility is first enabled, and the settings page always reports the actual transport (`HTTP 明文（未加密）` or `HTTPS 已加密`) beside the same risk sentence, so acknowledging the risk is never presented as an encrypted connection. Passwords are never saved; optional Android tokens/cookies use device encrypted storage and are removed on logout; Android removes historical plaintext saved passwords and holds AI keys only in memory. Logout clears tokens, cookies/cache, pending batch previews and the saved platform credential. AI keys on Windows remain in the OS credential store. These controls cannot make HTTP confidential: users who opt in accept interception/tampering risk.

## Image and editor boundaries

- Only HTTP(S), exact configured platform hostname, default ports, no userinfo/fragment, and globally routable DNS results are permitted. Plain HTTP requires the same explicit opt-in. No arbitrary external image hosts are trusted.
- An isolated image session sends no LGXT Authorization, cookies, ambient proxy or netrc credentials. No redirects are followed. DNS destinations are checked; the trusted platform DNS itself remains an infrastructure trust assumption.
- Stream responses with finite connect/read timeouts, 8 MB encoded-byte limit, 20 million decoded pixels and one frame. Decode/verify PNG/JPEG/WebP with patched Pillow; reject SVG and non-image responses. Failures do not include sensitive URLs.
- AI image attachments are base64-decoded with strict MIME/content/size checks before provider serialization. Text fields, source lists, model output and document versions are bounded and validated.
- Markdown does not execute raw HTML. KaTeX uses `trust:false`, `maxExpand:1000`, `maxSize:20`. Automatic remote chat images are blocked. Rich editor imports escape raw HTML, reject remote image links and strip pasted HTML images. Model output is untrusted; recognition accepts exactly `text` and `latex` strings.
- File imports are explicit, bounded and local. Export IDs/names are cleaned to prevent path traversal. PDF markup escapes external question names and answers. Exports never fetch model-supplied image URLs.

## Dependency advisory exemption (25 December 2026)

`GHSA-rr9w-vmjp-9cg9` / `CVE-2026-137940` (published 2026-12-22) reports that Pillow `<=13.0.0` raises a hardware divide exception when `PIL.ImageMath` evaluates an integer division or modulo of `INT32_MIN` by `-1`, which a crafted mode-`I` TIFF can supply. CVSS 4.0 `AV:L/AC:H/AT:P/PR:N/UI:P` with availability impact only; no confidentiality or integrity impact. Upstream has the correction in python-pillow/Pillow#10641 but has not released it, and 13.0.0 remains the newest Pillow on PyPI, so no upgrade resolves the advisory.

For new Android builds, the Pillow source recipe removes the unused native
`PIL._imagingmath` extension. Wheel and final APK checks reject the module
and its Flet loader references. Both image opens restrict decoder selection.
The 3.6.0 Beta still contains the native module in both ABIs. This change
does not fix that download, PyPI wheels, desktop packages or the upstream
version alert. Keep the alert open until a verified dependency update.

The following is the original reachability assessment, limited to reviewed paths: no module in `mobile/`, `desktop/`, `web_app.py`, `tasks.py`, `exporter.py`, `question_documents.py` or `scripts/` imports or calls `ImageMath`, no other Pillow module references it, and the image paths accept only PNG, JPEG and WebP after MIME equality checks while rejecting SVG and non-image responses. The Android wheels deliberately omit libtiff, so a TIFF cannot be decoded on that channel at all.

Exactly this one advisory ID is therefore ignored in the four CI audit invocations (`.github/workflows/security.yml`, `.github/workflows/android-security.yml`, both `android-apk.yml` audit steps) and in `scripts/build_android_wheels.sh`. No other advisory is ignored, no severity threshold, Bandit rule, npm audit or signature check is changed, and no runtime security behaviour is altered. Remove the flag once Pillow ships a release containing the fix, or immediately if any code path begins to use `ImageMath` or to decode TIFF. The ignore flag covers the CI audits only, so the two Dependabot alerts for this same advisory (`#4` on `mobile/pyproject.toml`, `#5` on `mobile/requirements.txt`) stay open on the repository as the re-review reminder; they are documented, not dismissed.

## Request and batch semantics

Read-only POST endpoints are explicitly enumerated; they have at most two retries by default, configurable 0–3, exponential delay with jitter and bounded Retry-After handling. When Retry-After exceeds the supported waiting budget, return the rate limit without retrying early. Short-lived list caches suppress repeat requests. Question retrieval is sampling, not documented pagination; sequential collection is bounded and never promises a complete question bank.

Writes and paid AI generation are never automatically replayed. Submission timeout, connection loss, malformed confirmation, redirect or 5xx produces `verification_required`. A platform acknowledgment is `succeeded`, not independent verification of final grade. No reliable verification endpoint or idempotency support has been established. Check the platform before repeating ambiguous writes.

Batch previews list exact affected assignments and target score. A five-minute, one-use preview token gates React batch execution. Legacy uses the same domain plan and executor with an explicit confirmation. Writes are sequential (one in flight); cancellation stops future writes and does not roll back committed changes. The Windows audit retains at most 500 timestamp/hashed-item/status/score entries and stores no account names, credentials or response text.

## Local service

The browser server remains bound to `127.0.0.1`, uses a random per-run credential, checks Host and exact Origin and accepts only a fixed RPC allowlist. Browser launch credentials are moved from the fragment into sessionStorage and removed from the address bar. They are not kept in localStorage. No LAN exposure, permissive CORS or credential logging was added. Remote AI HTTP is rejected except explicit loopback model services.

## Supported artifacts and limitations

New Windows releases require source tests, UI checks, dependency/security scans, exact-tag builds and real packaged startup checks. Historical binaries do not acquire these fixes. Android source checks are separate from signing/device verification; without those gates, no production Android release is published. See [verification](docs/VERIFICATION.md) and [channel policy](docs/release-channels.md).

The Android OAuthlib audit blocker was resolved by migrating to Flet 1.0.5 and requiring OAuthlib >=4,<5. The mobile control flows and atomic local notes store are regression-tested; no advisory is ignored. Android release signing remains unresolved; native candidate acceptance is tracked in docs/VERIFICATION.md. No Android 3.3 release is published.

Android candidate build evidence: [run 40000566710](https://github.com/styayur/LGXT-Assistant/actions/runs/40000566710) reached arm64 dependency packaging, but Flet’s wheel index offers Pillow 12.2/12.3 and no security-required Pillow >=13 wheel. No insecure downgrade was used. That historical binary-dependency failure is superseded by the source-built Pillow 13 candidates in the Android preparation record. Native Android 15 x86_64 acceptance passed (run 40095767034); durable signing and the historical-upgrade decision still gate publication.

## Android 3.3 preparation update — 2026-10-24

Pillow 13.0.0 Android ARM64/x86_64 wheels and test APKs now build from verified source, using pinned build constraints. Images are fully decoded after structural verification and checked against MIME, byte/pixel/frame limits. Provider request paths enforce vision/image validation and bounded stream events. Mobile adds an offline materials library, atomic document/revision storage, explicit bounded backup import/export and session/view cancellation. Its text preview never loads Markdown image URLs.

Historical Android 3.2.1 has debug certificate SHA-256 `26c318acad5518ef0344e68e54bfb976a9ea23ab1d26a324f1c88c024ee86f49`; its key has not been located. Temporary CI signatures are test-only. A new durable identity for the same package requires explicit acceptance of reinstall/data-backup implications. Build number 4 and source version 3.3.0 do not establish a public release. See [Android research](https://github.com/styayur/LGXT-Assistant/blob/main/docs/research/ANDROID_LIMITATIONS.md), [guide](https://github.com/styayur/LGXT-Assistant/blob/main/docs/android-beta.md) and [verification](https://github.com/styayur/LGXT-Assistant/blob/main/docs/VERIFICATION.md).
