# Android 3.6.0 Beta · Continuity

> **Do not install or use APKs from 3.2.0, 3.2.1 or 4.1.0-web. The first two conflict with their checksums. The Web manifest omits the APK. Verify backups outside the app before uninstalling.**

Use the [official Android release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android). Only the signed release APK is for installation. Check SHA-256 before opening the file. Preserve an independent copy of every library before upgrading.
The 3.6.0 APK contains the Pillow module covered by a [security advisory](https://github.com/styayur/LGXT-Assistant/blob/main/SECURITY.md#dependency-advisory-exemption-25-december-2026).
Later build changes do not apply to this download.

## Your dashboard and notes

Enable encrypted session restoration to view a saved dashboard while the server is being contacted. A snapshot older than 24 hours is stale. It cannot certify that homework is complete. Refresh after reconnecting. Unknown or missing times are excluded from ICS export. Times without offsets use UTC+8, and the next three calendar days count as upcoming. The calendar icons export a single assignment or visible pending assignments in scope. Reimport behaviour depends on the receiving calendar.

Notes autosave after 1.2 seconds of inactivity. Check the save indicator before force stopping. On error keep the editor open and retry after checking space and permissions. Reopen drafts from the library. The previous text revision and Markdown export are available inside the editor. Search by keyword, group by course, sort by recent reading or editing, or filter starred, incorrect and trashed items.

Each origin and account has its own local library. Sign in or restore the encrypted session to open it. The login screen offline entry shows only unassigned documents, including old notes. Use **查看旧版及未归属资料** to reach them while signed in. To copy them into an account, export the unassigned library, return to the intended account, then explicitly confirm import there. Matching IDs replace the current document with one retained revision. Before uninstalling, save drafts, restore wanted trash and export each library separately. JSON includes active question documents only. A document can include IDs, answers, images, selected sources and saved
discussion. Keep exports private. They exclude session credentials, previous
revisions, markers, deleted items, drafts and snapshots.

升级后，旧笔记从「查看旧版及未归属资料」打开。未归属资料与账号分开。需要转入账号时，导出旧库后返回目标账号确认导入，同编号文档会替换并保留前一版。卸载前先保存草稿、恢复要保留的回收站资料并分别备份各库。备份可能包含题图、答案、资料摘录及已保存的讨论，请妥善保管。缓存不代表实时完成状态，离线时请核对同步时间。详见[中文指南](https://github.com/styayur/LGXT-Assistant/blob/main/docs/user-guide.md)。

## Installation and first use

The Beta requires Android 7.0/API 24 or later and ARM64. x86_64 is included for emulator testing; this does not establish phone compatibility. Package: `io.github.styayur.lgxt_assistant_mobile`; versionName: `3.6.0`; versionCode: `11`. Local document schema, exported backups and the remembered statistics scope each remain version 1.

The Android interface stays light with either system appearance. On **学习待办**, the count, completion bar, totals and todo list all derive from one statistics scope, so a course that is not counted cannot silently distort them. A course whose 图书增值码 is not bound is a business state, not a load failure: it is excluded from home totals by default, shows no red error card and no retry button, and stays visible in the course list with a quiet **未激活** label. Genuine load failures are aggregated into one hint with a **查看未加载的课程** detail list, and only those courses offer **重试**. Use the bottom navigation for courses, offline notes and settings.

To change what the home screen counts, tap the filter icon at the top right of the todo card. **自动（推荐）** counts activated courses and excludes clearly unactivated ones. **手动选择要统计的课程** lets you include or exclude named courses, shows each course's access state, counts the current selection, and offers **恢复自动** and **保存**. The choice is stored on the device per account, so switching accounts does not change it; an intentionally empty manual selection stays empty. Unactivated courses may be selected deliberately, in which case they are reported as not countable rather than as finished.

1. Open the release tagged `v3.6.0-android`, verify it says **Pre-release / Beta**, and download only its Android APK, guide, notices and SHA256SUMS.
2. Compare the APK's SHA-256 with that release's checksum. For maintainers, run Android SDK `apksigner verify --print-certs` and compare the published durable certificate fingerprint.
3. Back up your notes first. Keep your official 3.3.2, 3.3.3, 3.4.0, 3.4.1 or 3.5.0 Beta installed. Install 3.6.0 over it to preserve notes, preferences and the remembered statistics scope. Historical 3.2.0/3.2.1 uses different certificates and requires the backup/reinstall procedure below. Allow installation from your chosen file manager only after protecting your data.
4. Launch the app. HTTP authentication stays blocked until you explicitly allow plaintext compatibility. The first login asks once; that choice can be remembered and revoked in settings. Compatibility mode transmits credentials and grades in plaintext and does not make HTTP safe. Since 3.5.0 the home screen no longer carries a permanent plaintext-HTTP banner: enabling compatibility shows one snack explanation, and settings state the real connection (`当前连接 HTTP 明文（未加密）`), repeat the risk, and note that confirming the risk does not make the connection encrypted. Re-enabling plaintext after a change prompts again. The **在此设备恢复会话** option is selected by default when available. Clear it on shared devices. It stores the platform address, username, token, cookies and timestamps in device-encrypted storage for up to seven days. It never saves your password. Startup shows labeled local data while validating the session before authenticated platform access. Expired sessions require login; a network failure can leave the previous snapshot available. Without a usable snapshot the login screen offers access to unassigned notes only. Logout removes the encrypted session. Session storage is excluded from note exports and Android automatic backup; use the explicit note backup.
5. Select a course, assignment and question. Inspect/zoom the original image, correct the LaTeX source, and save the question/solution to local materials. The save timestamp confirms a completed local write.
6. Question analysis and image recognition both send the course and assignment names, question ID, question text, edits and any saved discussion or selected excerpts to the configured service. Recognition sends the image too. For analysis, the image is optional. Confirm model vision support before image recognition. Keys stay in session memory. Review provider privacy/cost policies. Stopping local reception does not guarantee cancellation of billing.
7. Use **本地资料** for account notes or **离线打开本地资料** for unassigned notes. Use **导出备份** before uninstalling. **导入备份 / 恢复** validates a schema-1 JSON backup and asks before replacing matching documents. A previous revision is retained.

## If an installer reports a missing developer certificate

Keep the existing app installed and export your notes first. Download the APK directly from the release in a browser and open the **completed** file from Downloads. Check its size and compare its SHA-256 with the release checksum before trying again. If they differ, discard the incomplete download. If the warning persists, keep your data and device protections in place. Report the exact message, OS build, installed app version, file size and hash without account or device identifiers. The release page lists the authoritative byte size and SHA-256 for the attached APK.

3.6.0 uses the same signing key and package as 3.3.2 through 3.5.0. Its JAR certificate is at `META-INF/CERT.RSA`. The SDK checks v1 separately from v2 and v3. No certificate needs to be installed in Android's trust store. Physical vivo S30 and OriginOS behavior remain unverified.

## Login and compatibility

Use the login account accepted by the official portal; a student number is not necessarily the login account. If the platform rejects the credentials, check them on the portal before retrying. Do not include account/student identifiers, passwords, token values, private responses or personal-page screenshots in public issues.

Mobile displays editable LaTeX/Markdown source. The desktop rich editor, image cropper, Word/PDF export and native equation typesetting are unavailable on Android. Save edits before navigating away or terminating the process. The exact 3.3.1 public APK passed authorized real login, encrypted-session cold restoration and persistent logout on Android 15/x86_64. See the [dated verification](https://github.com/styayur/LGXT-Assistant/blob/main/docs/VERIFICATION.md). Real-account login, session restoration and logout in 3.6.0 remain NOT_VERIFIED. Physical phones/vendor keyboards, live grade operations, paid-provider compatibility and OCR accuracy are not thereby verified. Genuine partial course-load failures remain visible and are never presented as an empty or completed list; unactivated courses are reported as a business state instead.

Historical 3.2.0 APK certificate SHA-256: `5292c0f518b1509952455aae35a3c4fd4db8356cc1d7f920d5fae39a61bfee25`. Historical 3.2.1 APK certificate SHA-256: `26c318acad5518ef0344e68e54bfb976a9ea23ab1d26a324f1c88c024ee86f49`. Its original private key has not been located. The approved durable Beta certificate SHA-256 is `0ec0084b65aff166d379206ca244ea54904511e95573b15fd2159bd4bd604114`. These are different identities; Android will reject an in-place update from 3.2.0/3.2.1. VersionCode 11 does not bypass signature checking.

See [research and decisions](https://github.com/styayur/LGXT-Assistant/blob/main/docs/research/ANDROID_LIMITATIONS.md), [security policy](https://github.com/styayur/LGXT-Assistant/blob/main/SECURITY.md) and [executed verification](https://github.com/styayur/LGXT-Assistant/blob/main/docs/VERIFICATION.md). Application license: AGPL-3.0-only; preserve accompanying third-party notices.

## Back up, verify, reinstall and restore

1. In an installed build that supports question documents, use **本地资料 → 导出备份** before uninstalling. Open the exported JSON independently, confirm it has `schemaVersion: 1` and the expected `documents`, and inspect representative question/solution contents. An empty/malformed file is not a verified backup.
2. Keep that file outside app-private storage (for example, Downloads plus another protected copy). Question-document exports include supported question/solution/source/image fields; they do **not** include usernames, passwords, API keys, every preference or all application state.
3. Only after verifying the external backup, uninstall the old application. Uninstalling deletes its private notes/data/preferences; reinstalling cannot recover an absent backup.
4. Verify the checksum and signing identity of the `v3.6.0-android` APK before installing it. After installation, choose the destination library. Use **离线打开本地资料** for unassigned notes or sign in and open **本地资料** for an account. Select **导入备份 / 恢复** and confirm replacement.
5. Open restored documents and compare their text, formulas and any embedded images with your backup. Retain the external backup until restoration is confirmed.

The original 3.2.0/3.2.1 source predates question-document storage and the JSON backup feature; it does not contain an export button. Do not assume this guide adds one to an old installation. If a modified/intermediate build contains valuable notes but has no export facility, preserve them through that build's existing export/device backup facilities or manual copies before uninstalling. Do not uninstall while the data is unverified. Historical saved login preferences are not migrated or exported.

See [signing custody and release gates](https://github.com/styayur/LGXT-Assistant/blob/main/docs/android-signing.md) for the public identity and maintainer procedure.

## Dated input/privacy follow-up

The 20 November [strict synthetic diagnosis](https://github.com/styayur/LGXT-Assistant/blob/main/docs/input-fidelity.md) passed eight positive and three negative native cases and six browser 25 ms cases. It also confirmed and backported a separate SDK privacy-configuration forwarding defect while retaining autofill and password protection options. These tests do not attribute the original computer-input anomaly. The historical 3.3.1 real-account receipt remains scoped to its unchanged public APK. The 3.3.2 signed/native/publication gates passed with their own exact-byte evidence; these test-only APKs are not installers.
