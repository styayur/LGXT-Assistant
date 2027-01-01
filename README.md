# LGXT Assistant · 理工学堂助手

[中文](README.zh-CN.md) · [Releases](https://github.com/styayur/LGXT-Assistant/releases) · [Guide](docs/user-guide.md) · [Security](SECURITY.md) · [Verification](docs/VERIFICATION.md)

> **Do not install or use APKs from 3.2.0, 3.2.1 or 4.1.0-web. The first two conflict with their checksums. The Web manifest omits the APK. [Verify backups before uninstalling](docs/android-beta.md).**

Use LGXT Assistant to check 理工学堂 assignments, save study notes and turn question images into editable LaTeX. You can ask a configured AI service about the current question.

**[Download Android 3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android)** · Android 7.0+ · Back up notes before upgrading. Windows builds are historical.

The [3.6.0 APK](docs/releases/v3.6.0-android.md) includes the Pillow module covered by a [security advisory](SECURITY.md#dependency-advisory-exemption-25-december-2026). The reviewed app paths do not call it. The change to later builds does not apply to this download.

## First steps on Android

1. Check the APK against `SHA256SUMS.txt` on the release page. Read the [migration guide](docs/android-beta.md) before removing an older version.
2. Sign in and sync. With an unexpired encrypted session, you can view the last snapshot offline. Refresh when connected to confirm which assignments are complete. The calendar icons export deadlines with a known time to an ICS file.
3. Check the save indicator after editing. Before uninstalling, save drafts and restore any notes you want from the trash. Export and verify a separate backup for each account and for the unassigned library. Phone-specific behaviour remains unverified.

[![Verify](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml)
[![AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)

<img src="docs/screenshots/android-3.6.0-dashboard-fixture.png" width="360" alt="Android 3.6.0 Continuity home with synthetic assignments on the Flet renderer">

Android 3.6.0 · Continuity home, rendered by the app's own Flet engine with synthetic assignments. Android 3.4.0 login on an emulator and two synthetic previews: [login screen](docs/screenshots/android-3.4.0-native-login.png) · [editor preview](docs/screenshots/android-3.4.0-question-fixture.png) · [offline library preview](docs/screenshots/android-3.4.0-library-fixture.png)

## Start with an assignment

The home screen shows unfinished assignments, deadlines, remaining attempts and progress. Tap the filter on the to-do card to choose which courses count. Automatic mode excludes courses marked **未激活** (no book activation code linked). For a loading failure, open **查看未加载的课程** and retry the affected courses.

- Zoom the original question image, edit LaTeX/question/solution notes, and explicitly request question-bound AI or recognition.
- Read local materials offline; export/import backups through the native picker with a previous revision retained. Android has no desktop rich editor, crop tool or Word/PDF export.
- The 3.6 interface stays light across system themes, respects phone safe areas and keeps the save action visible while editing. Optional encrypted session restoration never saves passwords.

For historical Windows tools, see the [user guide](docs/user-guide.md).

## Transport limitation

**On 24 October 2026 the official HTTP endpoint responded. The HTTPS check was inconclusive.** The app blocks HTTP requests until you allow plaintext access. Anyone who intercepts that traffic could read or alter it. The app does not switch protocols or disable certificate checks. Where available, operators can set `LGXT_API_BASE` to a verified HTTPS API.

Android remembers the plaintext choice and shows the connection state in Settings. Changing it requires signing in again. **在此设备恢复会话** is selected by default where secure storage is available. Clear it on a shared device. It saves an encrypted session for up to seven days, including your login name, the platform address, token and cookies. Android never saves your password. The Windows clients keep a visible warning in plaintext mode. See [transport and storage details](SECURITY.md).

Images are restricted to the configured platform host, public destinations and supported raster formats. External hosts, redirects, private IP addresses, invalid images, oversized responses and unsafe data URLs are rejected. Some legitimate external image hosts may therefore be unavailable until independently reviewed.

AI calls are user-initiated and leave the local app. Confirm that the selected service/model supports images in AI settings; custom endpoints are not assumed to have vision. Provider rejection remains possible. No model key or real platform account is included.

## Download by channel

Verify downloads against the published `SHA256SUMS.txt`. See [release channels](docs/release-channels.md).

| Channel | Upgrade version / status | Installation |
| --- | --- | --- |
| Windows desktop | [v4.1.0 beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.1.0) | Windows 10/11 x64, WebView2; run the EXE or fully extract the portable ZIP and keep `_internal` beside its EXE |
| Windows web | [v4.2.0-web beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.2.0-web) | Windows 10/11 x64; launch the Web EXE, retain its console, use its private loopback link in Edge/Chrome; no WebView2 needed |
| Android | [v3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android) | Android 7.0/API 24+, ARM64, with x86_64 for emulation. Same durable certificate: emulator tests confirmed in-place upgrades from the official 3.3.2 and 3.5.0 Betas. Verify external backups before removing 3.2.0/3.2.1. See [migration guide](docs/android-beta.md) |

The Windows Betas have no MSI. A checksum alone cannot establish who signed a file. The warning above applies to the Android attachment on the older Web release.

## Local data and development

Windows documents, conversations and settings live under `%APPDATA%\LGXT-Assistant\desktop`. Close the app before backing up `%APPDATA%\LGXT-Assistant`; exports need their own backup. AI keys use the OS credential store. On HTTPS the Windows clients can also remember the platform password if requested. Android notes use local app storage; API keys stay in memory and old plaintext saved passwords are removed. Logout clears the active platform token.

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

Android references: [guide and backup](docs/android-beta.md) · [evidence and limitations](docs/research/ANDROID_LIMITATIONS.md). Test/debug and fixture APKs are not distributable releases.
