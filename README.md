# LGXT Assistant · 理工学堂助手

> **Do not install or use APKs from 3.2.0, 3.2.1 or 4.1.0-web. The first two conflict with their checksums. The Web manifest omits the APK. [Verify backups before uninstalling](docs/android-beta.md).**

A task-focused assistant for handling assignments on 理工学堂, from submission and image-to-LaTeX to AI-assisted problem solving and export.

**[Download Android 3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android)** · Android 7.0+ · Back up notes before upgrading. Windows builds are historical.

**Android 3.6.0 Beta · [Continuity](docs/releases/v3.6.0-android.md)**. With an unexpired encrypted session, open the last snapshot offline and refresh when connected. Cached totals cannot confirm completion. Use the calendar icons to export timed deadlines as ICS. Notes autosave locally. Back up each account and the separate unassigned library before uninstalling. Manufacturer-specific behaviour is unverified.

[中文](README.zh-CN.md) · [Releases](https://github.com/styayur/LGXT-Assistant/releases) · [Guide](docs/user-guide.md) · [Security](SECURITY.md) · [Verification](docs/VERIFICATION.md)

[![Verify](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml)
[![AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)

<img src="docs/screenshots/android-3.6.0-dashboard-fixture.png" width="360" alt="Android 3.6.0 Continuity home with synthetic assignments on the Flet renderer">

Android 3.6.0 · Continuity home, rendered by the app's own Flet engine with synthetic assignments. Historical signed-APK emulator captures: [login screen](docs/screenshots/android-3.4.0-native-login.png) · [editor preview](docs/screenshots/android-3.4.0-question-fixture.png) · [offline library preview](docs/screenshots/android-3.4.0-library-fixture.png)

## Start with an assignment

Android puts unfinished assignments, platform deadlines, remaining attempts and loaded progress first, counted over the courses you choose. A course whose 图书增值码 is not bound is reported as not activated instead of as a load failure, so it adds no error card, no meaningless retry button and no distortion to the totals; genuine partial course-load failures stay visible and are aggregated with a detail list. Open a task directly from the phone home screen.

- Zoom the original question image, edit LaTeX/question/solution notes, and explicitly request question-bound AI or recognition.
- Read local materials offline; export/import backups through the native picker with a previous revision retained. Android has no desktop rich editor, crop tool or Word/PDF export.
- The 3.6 interface stays light across system themes, respects phone safe areas and keeps the save action visible while editing. Optional encrypted session restoration never saves passwords.

For historical Windows tools, see the [user guide](docs/user-guide.md).

## Transport limitation

**The official HTTP endpoint responds, but HTTPS could not be verified on 24 October 2026.** Login and authenticated requests over HTTP stay blocked until an explicit plaintext compatibility choice. That choice can be remembered; passwords are never saved. Android can optionally retain an origin-bound token/cookie session in device encrypted storage and validates it with the platform on restart. The app does not rewrite the HTTP platform address to HTTPS and does not disable certificate validation. Plaintext traffic can be intercepted or altered. The React and legacy Tk interfaces keep a persistent warning. Since 3.5.0, Android explains the risk once when plaintext compatibility is first enabled and the settings page always reports the actual connection state, so acknowledging the risk is never presented as an encrypted connection. Prefer a verified HTTPS API configured through LGXT_API_BASE where available. See [transport evidence and policy](SECURITY.md).

Images are restricted to the configured platform host, public destinations and supported raster formats. External hosts, redirects, private IP addresses, invalid images, oversized responses and unsafe data URLs are rejected. Some legitimate external image hosts may therefore be unavailable until independently reviewed.

AI calls are user-initiated and leave the local app. Confirm that the selected service/model supports images in AI settings; custom endpoints are not assumed to have vision. Provider rejection remains possible. No model key or real platform account is included.

## Download by channel

Verify downloads against the published `SHA256SUMS.txt`. See [release channels](docs/release-channels.md).

| Channel | Upgrade version / status | Installation |
| --- | --- | --- |
| Windows desktop | [v4.1.0 beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.1.0) | Windows 10/11 x64, WebView2; run the EXE or fully extract the portable ZIP and keep `_internal` beside its EXE |
| Windows web | [v4.2.0-web beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.2.0-web) | Windows 10/11 x64; launch the Web EXE, retain its console, use its private loopback link in Edge/Chrome; no WebView2 needed |
| Android | [v3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android) | Android 7.0/API 24+, ARM64, with x86_64 for emulation. Same durable certificate: emulator tests confirmed in-place upgrades from the official 3.3.2 and 3.5.0 Betas. Verify external backups before removing 3.2.0/3.2.1. See [migration guide](docs/android-beta.md) |

New Windows asset names identify channel, version and platform; check every download against that release's `SHA256SUMS.txt`. No MSI or signing trust is claimed. Historical tags/assets remain unchanged, including an old Android asset attached to a web release; use [v3.2.1](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.2.1) only for historical Android reference.

## Local data and development

Windows documents, conversations and settings live under `%APPDATA%\LGXT-Assistant\desktop`. Close the app before backing up `%APPDATA%\LGXT-Assistant`; exports need their own backup. AI keys use the OS credential store. Android notes use local app storage; API keys stay in memory and old plaintext saved passwords are removed. Logout clears the active platform token.

Use Python 3.13 and Node.js 22 or later supported by Vite:

```powershell
py -3.13 -m pip install -r requirements.txt -r requirements-dev.txt
npm ci --prefix frontend
npm run build --prefix frontend
py -3.13 default.pyw        # WebView2 desktop
py -3.13 web_app.py         # loopback browser channel
py -3.13 default.pyw --legacy
```

[Architecture](docs/architecture.md) · [Editor decision and licenses](docs/editor-decision.md) · [Validation commands](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

Application source is [AGPL-3.0-only](LICENSE), copyright StyAyur. [Historical attribution and third-party notices](NOTICE.md) are preserved. Report vulnerabilities privately through [GitHub security advisories](https://github.com/styayur/LGXT-Assistant/security/advisories/new). [Issues](https://github.com/styayur/LGXT-Assistant/issues) are for non-sensitive bug reports.

Historical 3.3.0 native Android 15 emulator captures: [login](docs/screenshots/android-native-login.png) · [fixture keyboard](docs/screenshots/android-native-keyboard-fixture.png) · [fixture saved note](docs/screenshots/android-native-saved-fixture.png). These do not establish physical ARM64 compatibility.

Android preparation: [guide and backup](docs/android-beta.md) · [evidence and limitations](docs/research/ANDROID_LIMITATIONS.md). Test/debug and fixture APKs are not distributable releases.
