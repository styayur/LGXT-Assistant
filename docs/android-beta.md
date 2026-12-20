# Android 3.4.1 Beta

This Beta passed in-place upgrade checks from the official 3.3.2 and 3.4.0 Betas with the existing durable signing identity. Historical 3.2.0/3.2.1 requires backup and reinstall. Download only from the [v3.4.1-android Pre-release / Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.4.1-android). Actions artifacts labeled test-only or fixture are not release builds.

The Beta requires Android 7.0/API 24 or later and ARM64. x86_64 is included for emulator testing; this does not establish phone compatibility. Package: `io.github.styayur.lgxt_assistant_mobile`; versionName: `3.4.1`; versionCode: `9`. Local document schema and exported backups remain version 1.

The Android interface stays light with either system appearance. On **学习待办**, the count and completion bar cover loaded work only. Retry any unavailable courses before relying on the totals. Use the bottom navigation for courses, offline notes and settings.

1. Open the release tagged `v3.4.1-android`, verify it says **Pre-release / Beta**, and download only its Android APK, guide, notices and SHA256SUMS.
2. Compare the APK's SHA-256 with that release's checksum. For maintainers, run Android SDK `apksigner verify --print-certs` and compare the published durable certificate fingerprint.
3. Back up your notes first. Keep your official 3.3.2, 3.3.3 or 3.4.0 Beta installed. Install 3.4.1 over it to preserve notes and preferences. Historical 3.2.0/3.2.1 uses different certificates and requires the backup/reinstall procedure below. Allow installation from your chosen file manager only after protecting your data.
4. Launch the app. HTTP authentication stays blocked until you explicitly allow plaintext compatibility. The first login asks once; that choice can be remembered and revoked in settings. Compatibility mode transmits credentials and grades in plaintext and does not make HTTP safe. The warning remains visible throughout navigation. Optional **在此设备恢复会话** stores only tokens and same-origin cookies in Android Keystore-backed encrypted storage, never passwords. Startup validates the session with the platform before showing authenticated data. Expired sessions require login; network failure keeps offline notes available. Logout removes the encrypted session. Session storage is excluded from note exports and Android automatic backup; use the explicit note backup.
5. Select a course, assignment and question. Inspect/zoom the original image, correct the LaTeX source, and save the question/solution to local materials. The save timestamp confirms a completed local write.
6. AI analysis sends the current question/context and, optionally, its image to the endpoint you configure. Confirm model vision support before image recognition. Keys stay in session memory. Review provider privacy/cost policies. Stopping local reception does not guarantee cancellation of billing.
7. Use **本地资料** or **离线打开本地资料** to read saved notes without logging in. Use **导出备份** before uninstalling. **导入备份 / 恢复** validates a schema-1 JSON backup and asks before replacing matching documents. A previous revision is retained.

### If an installer reports a missing developer certificate

Keep the existing app installed and export your notes first. Download the APK directly from the release in a browser and open the **completed** file from Downloads. The 3.4.1 APK is 117,702,978 bytes. Check its size and compare its SHA-256 with the release checksum before trying again. If they differ, discard the incomplete download. If the warning persists, keep your data and device protections in place. Report the exact message, OS build, installed app version, file size and hash without account or device identifiers.

3.4.1 uses the same signing key and package as 3.3.2. Its JAR certificate is at `META-INF/CERT.RSA`. The SDK checks v1 separately from v2 and v3. No certificate needs to be installed in Android's trust store. Physical vivo S30 and OriginOS behavior remain unverified.

Use the login account accepted by the official portal; a student number is not necessarily the login account. If the platform rejects the credentials, check them on the portal before retrying. Do not include account/student identifiers, passwords, token values, private responses or personal-page screenshots in public issues.

Mobile displays editable LaTeX/Markdown source. The desktop rich editor, image cropper, Word/PDF export and native equation typesetting are unavailable on Android. Save edits before navigating away or terminating the process. The exact 3.3.1 public APK passed authorized real login, encrypted-session cold restoration and persistent logout on Android 15/x86_64. See the [dated verification](VERIFICATION.md). Real-account login, session restoration and logout in 3.4.1 remain NOT_VERIFIED. Physical phones/vendor keyboards, live grade operations, paid-provider compatibility and OCR accuracy are not thereby verified. Partial platform course-load failures remain visible.

Historical 3.2.0 APK certificate SHA-256: `5292c0f518b1509952455aae35a3c4fd4db8356cc1d7f920d5fae39a61bfee25`. Historical 3.2.1 APK certificate SHA-256: `26c318acad5518ef0344e68e54bfb976a9ea23ab1d26a324f1c88c024ee86f49`. Its original private key has not been located. The approved durable Beta certificate SHA-256 is `0ec0084b65aff166d379206ca244ea54904511e95573b15fd2159bd4bd604114`. These are different identities; Android will reject an in-place update from 3.2.0/3.2.1. VersionCode 9 does not bypass signature checking.

See [research and decisions](research/ANDROID_LIMITATIONS.md), [security policy](../SECURITY.md) and [executed verification](VERIFICATION.md). Application license: AGPL-3.0-only; preserve accompanying third-party notices.

## Back up, verify, reinstall and restore

1. In an installed build that supports question documents, use **本地资料 → 导出备份** before uninstalling. Open the exported JSON independently, confirm it has `schemaVersion: 1` and the expected `documents`, and inspect representative question/solution contents. An empty/malformed file is not a verified backup.
2. Keep that file outside app-private storage (for example, Downloads plus another protected copy). Question-document exports include supported question/solution/source/image fields; they do **not** include usernames, passwords, API keys, every preference or all application state.
3. Only after verifying the external backup, uninstall the old application. Uninstalling deletes its private notes/data/preferences; reinstalling cannot recover an absent backup.
4. Install the signed `v3.4.1-android` Beta, verify its certificate/checksum, open **离线打开本地资料**, then **导入备份 / 恢复** and confirm replacement.
5. Open restored documents and compare their text, formulas and any embedded images with your backup. Retain the external backup until restoration is confirmed.

The original 3.2.0/3.2.1 source predates question-document storage and the JSON backup feature; it does not contain an export button. Do not assume this guide adds one to an old installation. If a modified/intermediate build contains valuable notes but has no export facility, preserve them through that build's existing export/device backup facilities or manual copies before uninstalling. Do not uninstall while the data is unverified. Historical saved login preferences are not migrated or exported.

See [signing custody and release gates](android-signing.md) for the public identity and maintainer procedure.

## Dated input/privacy follow-up

The20November [strict synthetic diagnosis](input-fidelity.md) passed native8positive+3negative and six browser25ms cases. It also confirmed and backported a separate SDK privacy-configuration forwarding defect while retaining autofill and password protection options. These tests do not attribute the original computer-input anomaly. The historical3.3.1 real-account receipt remains scoped to its unchanged public APK. The3.3.2 signed/native/publication gates passed with their own exact-byte evidence; these test-only APKs are not installers.
