# Verification record

**Do not install or use APKs from 3.2.0, 3.2.1 or 4.1.0-web.** Older upgrade tests below describe past emulator runs. Current [native checks](../scripts/check_android_device.py) reject installation of the [quarantined files](../packaging/android/quarantine.json). See the [migration guide](android-beta.md) before uninstalling.

## Android 3.6.0 Beta · Continuity

[Release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android) · [中文构建与发行报告](releases/v3.6.0-android-report.zh-CN.md) · [G01–G23](evidence/android-3.6.0/gates.json) · [SDK identity](evidence/android-3.6.0/sdk.json) · [Anonymous downloads](evidence/android-3.6.0/anonymous.json) · [Public install](evidence/android-3.6.0/smoke.json)

The [first signed build](https://github.com/styayur/LGXT-Assistant/actions/runs/51939270069) failed to read randomized installation paths. The corrected driver pulls the installed APK and checks its digest. Two earlier browser timeouts remain in [Verify](https://github.com/styayur/LGXT-Assistant/actions/runs/51939223373). After isolating preview processes, the [release source](https://github.com/styayur/LGXT-Assistant/actions/runs/51941356684) passed on its first attempt. The precise cause of the intermittent timeout remains uncertain.

The 3.6.0 runtime tests used disposable x86_64 Android emulators. API 35 covered the previous public 3.5.0 APK, the historical 3.2.1 signature mismatch and the synthetic session fixture. API 36 covered 3.3.2. The SDK verifies package metadata and signing, and the verifier checks every packaged ELF machine type. A separate post-publication job anonymously downloads all assets and tests the public APK. Physical ARM64 execution, vendor firmware and vendor IMEs are optional follow-up checks, recorded as NOT_VERIFIED. They do not block this Beta. No manual installation confirmation is required.

Reproduce the storage benchmark with `python scripts/benchmark_continuity.py PATH_TO_APK --root PATH_TO_CHECKOUT`. Measurements use five-sample medians and synthetic text. The emulated launch and navigation figures include UIAutomator polling latency. See [release notes](releases/v3.6.0-android.md).

## Android 3.5.0 Beta · Focus — 26 December 2026 UTC

[Public release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.5.0-android) · [Installation and backups](android-beta.md) · [Release notes](releases/v3.5.0-android.md)

[PR #93](https://github.com/styayur/LGXT-Assistant/pull/93) merged normally as `d9edec1a96aa39dbbf65d2a3489020ede89d084c`. The tag resolves to that commit and its tree is identical to the tested head `0411c53b4ef67c8fa9404a919b04053ec8bf092f`. [Verify](https://github.com/styayur/LGXT-Assistant/actions/runs/51893326827), [Security](https://github.com/styayur/LGXT-Assistant/actions/runs/51893326855), the [Android dependency gate](https://github.com/styayur/LGXT-Assistant/actions/runs/51893326837) and [CodeQL](https://github.com/styayur/LGXT-Assistant/actions/runs/51893323628) all passed at that head. The post-merge [main run](https://github.com/styayur/LGXT-Assistant/actions/runs/51893971883) failed its first Flet-renderer attempt on the pre-existing `null function` console flake inside `scripts/check_mobile_browser.py`; only that job was retried and attempt 2 passed with every assertion unchanged, so the flake is disclosed here rather than deleted.

### Focus behaviour

`python -m pytest -q` collected 346 and passed 346, including 87 Focus regression cases: 32 course-access-state, 29 statistics-scope and persistence, 16 rendered-interface cases (8 of them asserting statistics wording) and 10 dedicated statistics cases. [Synthetic browser acceptance](evidence/android-3.5.0/focus-acceptance.json) drives the app's own Flet renderer through the stages home, scope, courses, complete, partial, failure and settings against synthetic data — 7 courses, 5 activated, 2 without a bound 图书增值码, 29 assignments — and asserts `全部课程 · 其中 5 门已统计 · 作业 27/29 已完成`, the quiet `未激活` label with no retry affordance, the aggregated `1 门所选课程暂未加载，统计不完整，不能视为全部完成。` hint with its detail list, the qualified wording that follows a manual exclusion, and the settings line `当前连接 HTTP 明文（未加密）` with no resident home banner. Nine screenshots are hash-bound in that record; the loop was repeated at `9091169841ba949d43d70d33fec4bbee531070dd` with 7 of 7 stages passing again and one committed capture that had actually shown the login screen was replaced by the matching render. The same stage loop runs in CI through `.github/workflows/tests.yml`, restarting the preview server per stage because a reused Flet session can leave the canvas busy. No real account, credential or platform write is involved, and every capture asserts the synthetic password is absent from the rendered text.

### Exempted dependency advisory

`GHSA-rr9w-vmjp-9cg9` / `CVE-2026-137940` covers a Pillow 13.0.0 `PIL.ImageMath` divide-by-`-1` availability bug with no released fix at the time. The 3.5.0 review found no route to the affected code in the app. No application module imports or calls `ImageMath`, decoded images stay limited to PNG, JPEG and WebP after the MIME check, and the source-built Android wheels omit libtiff. The [audit record](evidence/android-3.5.0/dependency-advisory.json) binds the pre-exemption finding ([run 51812328031](https://github.com/styayur/LGXT-Assistant/actions/runs/51812328031), `pillow 13.0.0 CVE-2026-137940`) to the clean post-exemption audit ([run 51870815584](https://github.com/styayur/LGXT-Assistant/actions/runs/51870815584)). Exactly that one advisory ID is ignored in the four dependency audits; every other advisory, all Bandit rules, npm audit, CodeQL and the signature gates remained enforced, and the one Bandit `B110` finding was removed by deleting dead code instead of by suppression. [SECURITY.md](../SECURITY.md) and the release notes state the analysis and the conditions for dropping the exemption. The release gates themselves ran with the exemption in place ([Security 51893326855](https://github.com/styayur/LGXT-Assistant/actions/runs/51893326855) and [Android dependency gate 51893326837](https://github.com/styayur/LGXT-Assistant/actions/runs/51893326837)). At the time, Dependabot still listed two alerts for the same advisory (`#4` on `mobile/pyproject.toml` and `#5` on `mobile/requirements.txt`). The audit exception does not dismiss them. See [the current build policy](../SECURITY.md#dependency-advisory-exemption-25-december-2026) for later changes.

### Signed artifact and install paths

The [signed build](https://github.com/styayur/LGXT-Assistant/actions/runs/51894015803) ran validate-request, build-apk, sign-apk, upgrade-3-3-2 and emulator at `d9edec1`; the [independent acceptance run](https://github.com/styayur/LGXT-Assistant/actions/runs/51896393152) and the [publisher](https://github.com/styayur/LGXT-Assistant/actions/runs/51897574993) bind the same bytes. [Independent SDK verification](evidence/android-3.5.0/sdk-identity.json) and the [seven published hashes](evidence/android-3.5.0/publication.json) identify APK SHA-256 `88fa6dac5028ee1391a5a2154d6042f453f208afe769b874496eee72b2d6ff3c` at 117,469,506 bytes: versionName `3.5.0`, versionCode 10, arm64-v8a and x86_64, minSdk 24 / targetSdk 36, `debugTestOnly` false, v1+v2+v3 signature schemes, `META-INF/CERT.RSA`, and the unchanged certificate `0ec0084b65aff166d379206ca244ea54904511e95573b15fd2159bd4bd604114`.

| Public starting APK | x86_64 emulator | Result |
| --- | --- | --- |
| [3.3.2](evidence/android-3.5.0/upgrade-from-3.3.2.json) | Android 16 | Direct update retained a synthetic schema-1 note; offline library, native-picker backup and restore, same-certificate reinstall and force-stop restart passed. |
| [3.4.1](evidence/android-3.5.0/upgrade-from-3.4.1.json) | Android 15 | Direct update retained a synthetic note, and the release APK kept the password-field privacy bits (`inputType` 524417, `imeOptions` 50331654) before any protected field was filled. |

The [fixture APK run](evidence/android-3.5.0/native-fixture.json), SHA-256 `3bc8d834fb585d673fa2b3865eff6141af6513106396880201c1f671992466ea` and bound to the signed build in [native-acceptance-binding.json](evidence/android-3.5.0/native-acceptance-binding.json), covered course navigation, simulated submission cancel and confirm, note editing, encrypted synthetic-session restoration across process termination and logout, all without a server login. Its credential-free probe recorded the platform returning `code 500` on `login` and `code -1` on `userInfo` over HTTP with no credentials sent; that is a reachability observation, not a verified HTTPS option. Every asset was downloaded again without GitHub credentials and matched both `SHA256SUMS.txt` and GitHub's stored digest.

Real-account login, session restoration and logout in 3.5.0, live submissions and grades, physical ARM64 devices and vendor keyboards including vivo S30 / OriginOS, paid-provider behaviour and live OCR accuracy remain NOT_VERIFIED. Historical 3.2.0/3.2.1 keeps its different certificate, so an in-place update to versionCode 10 is still rejected and an external backup must be verified before reinstalling. As with every earlier Android Beta, the publication stays a GitHub pre-release created with `--latest=false`, so the `Latest` badge continues to point at `v4.1.0-web`.

## Android 3.4.1 Beta · 20 December 2026 UTC

[Public release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.4.1-android) · [Installation and backups](android-beta.md) · [Release notes](releases/v3.4.1-android.md)

[PR #91](https://github.com/styayur/LGXT-Assistant/pull/91) merged at `83f2c29e8e1249d85bd56ee79e054136b76e9e80`. The [signed build](https://github.com/styayur/LGXT-Assistant/actions/runs/50643862209) and [publisher](https://github.com/styayur/LGXT-Assistant/actions/runs/50646666771) verified version code 9, the unchanged certificate and the new `META-INF/CERT.RSA` entry. [Independent SDK verification](evidence/android-3.4.1/sdk-identity.json) and the [seven published hashes](evidence/android-3.4.1/publication.json) identify APK SHA-256 `fb8e9c1e4115773bf4e49a5c8fc78fecf55bc53fbf5c5c6bf5583b8af9bd9049`.

| Public starting APK | x86_64 emulator | Result |
| --- | --- | --- |
| [3.3.2](evidence/android-3.4.1/upgrade-from-3.3.2.json) | Android 16 | Direct update retained a synthetic note and passed native backup and restore. |
| [3.4.0](evidence/android-3.4.1/upgrade-from-3.4.0.json) | Android 15 | Direct update retained a synthetic note. Backup, restore, password privacy and the historical 3.2.1 rejection passed. |

All seven files downloaded again without GitHub credentials matched the signed build byte for byte. The public APK was 117,702,978 bytes and passed the v1, v2 and v3 signature checks and 16 KB alignment check. The public 3.3.2 and 3.4.0 packages already had valid signatures. The cause of a missing-certificate warning on vivo S30 and the outcome on that device remain unverified. No real accounts, live submissions, paid models or OCR accuracy were tested.

## Android 3.4.0 Beta · 20 December 2026

[Public release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.4.0-android) · [Installation and backups](android-beta.md) · [Release notes](releases/v3.4.0-android.md)

[PR #89](https://github.com/styayur/LGXT-Assistant/pull/89) merged at `1e2fffc34801c850a6e0d1753b43b253f4034e91`. The tag resolves to that commit. [Main checks](https://github.com/styayur/LGXT-Assistant/actions/runs/50628781283) passed, including Flet navigation, the light appearance under both system themes and editing at reduced height and in landscape. The [isolated native input run](https://github.com/styayur/LGXT-Assistant/actions/runs/50628861784) passed all 11 synthetic cases.

The [signed build and native run](https://github.com/styayur/LGXT-Assistant/actions/runs/50628857799) used Android 15 x86_64 emulation. The [release APK](evidence/android-3.4.0/native-ordinary.json) retained a schema-1 note when installed over public 3.3.3. It rejected the incompatible historical 3.2.1 signature, blocked unapproved HTTP, passed the password privacy readback, and restored the exported note after editing and restarting. A [separate synthetic fixture](evidence/android-3.4.0/native-fixture.json) exercised course navigation, simulated submission, editing, encrypted session restoration and logout.

The [publisher](https://github.com/styayur/LGXT-Assistant/actions/runs/50631321568) verified the draft and public downloads. All seven files were downloaded again without GitHub credentials and matched the [published digests](evidence/android-3.4.0/publication.json). An [independent SDK check](evidence/android-3.4.0/sdk-identity.json) confirmed version code 8, the existing certificate and both ARM64 and x86_64 for APK SHA-256 `f0dc7e8d8cd09f240705147c491f106f58b6c99f13a65fb7af1d0345219237a2`.

Real-account behavior, live submissions, physical phones, vendor keyboards, paid providers and live OCR remain unverified for these bytes.

## Android 3.3.3 Beta · 2 December 2026

The [release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.3-android)
records version code 7 from `71e3602adb066461ca15c4e77335452718924deb`.
The published APK has SHA-256 `ee236b865046e5932e3d5af553a8016f4031323b4383aff135c2f3942b269161`.
The reported Android 15 emulator checks covered an upgrade from 3.3.2,
retention of a note, backup and restore, cold restart and input handling.
Partial course failures used synthetic data. The original account issue
was not retested. The [3.4.0 upgrade receipt](evidence/android-3.4.0/native-ordinary.json)
records the next upgrade from this Beta.

<a id="android332-privacy-beta-20-november2026"></a>

## Android 3.3.2 privacy Beta · 20 November 2026

[Public prerelease](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.2-android), release 452382967, exactly seven assets. Source/tag `850dab5e96f8914da513a0084863c90a35e6e2dd` was normally merged by [PR #71](https://github.com/styayur/LGXT-Assistant/pull/71), following [PR #69](https://github.com/styayur/LGXT-Assistant/pull/69). [Publication and all seven hashes](evidence/android-3.3.2/publication.json). APK SHA-256: `15767eaaabe03c7efb4f9340b52fad2414ef9a72a2227ddbffd8d5a2a60bed6f`; version 3.3.2, code 6, minimum SDK 24, target SDK 36, ARM64 and x86_64, existing certificate `0ec0084b65aff166d379206ca244ea54904511e95573b15fd2159bd4bd604114`. No key regenerated or existing tag/asset overwritten. Exact-ref ruleset 27708545 prohibits update/deletion with no bypass actors.

[Build/sign/full native 44688476350](https://github.com/styayur/LGXT-Assistant/actions/runs/44688476350) **SUCCESS**. [Independent SDK identity](evidence/android-3.3.2/APK-IDENTITY.json) matches the ordinary signed bytes. The [ordinary native report](evidence/android-3.3.2/native-ordinary.json) reads the empty password field's current production-package EditorInfo before any synthetic account/password injection: inputType 524417, imeOptions 50331654 (`0x03000006`), masking, view readiness and empty-field markers true, bound to that exact signed APK hash. This is actual signed-app native privacy evidence, not an inference from Python appPayloadSha or test-only measurements.

The actual previous package was public 3.3.1, SHA-256 `8b1da350c1cd9d089c52f8fbb65dbf289443c0a8f4f7dc462cda4fe4b201a4d1`; in-place upgrade preserved its synthetic schema 1 note. Historical 3.2.1 incompatible signing was rejected; same-cert reinstall, force-stop recovery and native-picker export/edit/import passed. The raw report contains an obsolete human-readable 3.3.0 marker; [executed-command/hash binding](evidence/android-3.3.2/migration-binding.json) identifies the actual 3.3.1 input. The raw receipt is retained unchanged; future reporter labels now identify the supplied prior APK rather than hardcoding a version.

The [separate fixture](evidence/android-3.3.2/native-fixture.json) passed actual Android Keystore-backed **synthetic** token restoration, fresh fake-user validation, logout across termination, notes/backup, consent and request boundaries; [18 native decoder/storage checks](evidence/android-3.3.2/native-runtime.json) passed with Pillow 13.0.0. [Ordinary](evidence/android-3.3.2/ordinary-sdk-build.json) and [fixture](evidence/android-3.3.2/fixture-sdk-build.json) SDK/lock/source/APK bindings were read back and hash-verified.

[Fresh 3.3.2 strict matrix 44687919079](https://github.com/styayur/LGXT-Assistant/actions/runs/44687919079) **8 positive and 3 negative cases passed**, [raw report](evidence/android-3.3.2/input-fidelity-native.json), [exact identity](evidence/android-3.3.2/input-fidelity-identity.json). Whole artifact SHA-256 `d332be6c02a37a43f353383efb200a4ae42fad014bbb52b5db0b207d2da44a6e`; all 9 password IME probes retain the privacy bit. Six SDK tests and the browser 25 ms regression also passed. Native normal artifact SHA-256 `524323a349e5f6789ca5dc8b3e7db8df8855d3cec0ecc7844799d5ef98bfb530`.

[Publisher 44694444666](https://github.com/styayur/LGXT-Assistant/actions/runs/44694444666) **SUCCESS**: protected source/sign/native gates, exact seven-file/checksum set, draft-download and public-download SDK verification passed; artifact/draft/public SDK identities matched. These publisher downloads use GitHub authorization. The separate [anonymous public download](evidence/android-3.3.2/anonymous-public-download.json) actually passed for all seven complete assets at 08:01:36 UTC with no authorization/cookies/netrc; all hashes match the qualified publication. The [independent local official-SDK check](evidence/android-3.3.2/public-sdk-independent.json) passed at 08:02:11 UTC: exact full APK hash, signature/certificate, package/versionCode 6, ABIs, SDK bounds and Python payload match. This binds the anonymously obtained bytes to the immutable qualified source/tag; it is not an independently reproduced Flutter AOT build or new real-account acceptance.

**NOT VERIFIED for this new APK:** real-account login/restoration/logout, physical ARM64/vendor keyboards, all-course platform availability, paid providers and live OCR. The 3.3.1 authorized actual-account receipt remains only old-byte evidence. The original computer bulk-input/historical 3.3.0 incident cause is still unattributed. No real credentials or personal data entered remote CI. [Installation/migration guide](android-beta.md), [diagnostic scope and preserved failures](input-fidelity.md).

## Strict synthetic input and independent SDK privacy repair · 20 November 2026

[Diagnostic record and preserved failures](input-fidelity.md): all 8 native positive routes and 3 password negatives passed on a separately named test-only API 35/x86_64 APK in [44680061737](https://github.com/styayur/LGXT-Assistant/actions/runs/44680061737). Each boundary requires string types, exact username and exact expected password comparison; negatives additionally require the actual rejection UI. All six browser cases passed at 25 ms, including explicit synthetic prefill append/replacement. These are synthetic input tests, not account tests.

Exact-source/native before-after confirms a separate Flutter 3.47.9 AutofillScope privacy configuration omission: password imeOptions changes from 0x02000006 to 0x03000006 with the one-field compatibility backport. AutofillGroup, masking/reveal and no-suggestion flags remain. The original computer-input anomaly is still unattributed. Existing public 3.3.1 APK/assets/account receipt are unchanged; this diagnostic does not qualify a new signed release or transfer 3.3.1 account proof to another APK.

## Real-account APK follow-through — 20 November 2026

The exact public Android 3.3.0 and 3.3.1 APK hashes were independently checked on an isolated Android 15/x86_64 emulator. Both entered their real authenticated dashboards using an authorized account. The 3.3.1 APK was installed in place over 3.3.0 without changing the package or signing identity. After the entire emulator process exited, an explicit no-snapshot-load cold boot and manual app launch restored the real encrypted session without password entry. The published startup path requires a fresh platform userInfo check before entering the dashboard. Settings logout returned to an empty-password login page; another full cold boot and manual app launch stayed on that page. [Sanitized local native receipt](evidence/android-3.3.1/real-account-native.json). This is local actual-APK evidence, not a GitHub Actions account test or a physical-phone test.

Some course-assignment requests returned platform business errors. The 3.3.1 task home visibly reported incomplete course statistics; full-course availability is not claimed. No answers, grades, profile changes or provider requests were submitted. No account/student identifiers, passwords, token values, private response bodies or personal screenshots are included in this repository or the receipt.

An initial bulk computer-input path produced an abnormal masked password length and was cleared **before submission**; individual native key entry authenticated successfully. The [strict synthetic follow-up](input-fidelity.md) is complete; this observation still has no attribution to the product, physical-phone IME or computer-input transport. No password protection option, response validator or published asset was changed on that observation. The historical 3.3.0 login incident was not reproduced with the valid account in this environment; its original cause remains unverified. Physical ARM64/vendor keyboards and layouts, paid-provider behavior and live OCR accuracy remain unverified.

## Android 3.3.1 Beta — 19 November 2026

[Published prerelease](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.1-android), seven assets. Signed source `9401d9d992807c6e8c808f99deb73acadf015c1f`; validation/driver head `0cfb4e920b678e8662107704166f3a8313dee160`. The latter changes only the native test driver. [Publication receipt and all asset hashes](evidence/android-3.3.1/publication.json).

APK SHA-256: `8b1da350c1cd9d089c52f8fbb65dbf289443c0a8f4f7dc462cda4fe4b201a4d1`. Existing certificate unchanged: `0ec0084b65aff166d379206ca244ea54904511e95573b15fd2159bd4bd604114`. Version 3.3.1, code 5, minimum SDK 24, target SDK 36, ARM64 and x86_64. No signing key regenerated. [Independent local SDK and embedded-source comparison](evidence/android-3.3.1/independent-sdk-source.json) matched four packaged Python modules to the merged source; the publisher independently verified SDK identity and downloaded bytes before and after publication.

[Build/sign 44518874998](https://github.com/styayur/LGXT-Assistant/actions/runs/44518874998) passed build/sign; its original native job failed on a driver marker that also matched the background checkbox after the app dialog had closed. That failure remains recorded. [Companion 44522507458](https://github.com/styayur/LGXT-Assistant/actions/runs/44522507458) **passed complete native acceptance in 9 min 46 s against those exact signed bytes**; no app/build/signing input changed. [Attestation](evidence/android-3.3.1/native-attestation.json), [ordinary report](evidence/android-3.3.1/native-ordinary.json), [fixture report](evidence/android-3.3.1/native-fixture.json).

On actual Android 15/x86_64: signed 3.3.0 upgraded in place with its synthetic schema 1 note preserved; same-cert reinstall, force-stop note survival and native-picker export/change/import exact restoration passed. Historical 3.2.1 incompatible signing was rejected. The isolated fixture passed explicit dummy HTTP approval, mocked course/assignment/question and submission boundaries, actual Keystore-backed synthetic token restoration, logout across process termination and offline recovery. Both negative and positive consent flows ran. [18 native decoder/storage/boundary checks](evidence/android-3.3.1/native-runtime.json) passed. The fixture's business data is synthetic; a separate empty-form probe reached the real HTTP endpoint without credentials, observing HTTP 200 with codes 500 and -1. This is not authenticated APK login.

[Exact validation-head Verify 44522513924 attempt 2](https://github.com/styayur/LGXT-Assistant/actions/runs/44522513924/attempts/2) passed Python/frontend/actual Flet browser/Word-PDF roundtrip. An earlier 20-minute package download timeout was retried unchanged; no sample/assertion/audit threshold was removed. [Security 44522530691](https://github.com/styayur/LGXT-Assistant/actions/runs/44522530691), [Android dependency 44522537482](https://github.com/styayur/LGXT-Assistant/actions/runs/44522537482), normal required CodeForge/Python/frontend checks and [guarded publisher 44526002349](https://github.com/styayur/LGXT-Assistant/actions/runs/44526002349) passed. The publisher downloaded/SDK-verified draft assets, published the prerelease, then re-downloaded and verified public assets. The source tag is protected against update/deletion.

The historical 3.3 temporary-client/header-copy defect is fixed, but a cookie-required fixture is not proof of the reported platform incident cause. Authorized read-only portal course/assignment requests succeeded with Authorization present and no cookies; successful current reads use numeric zero. Public login JS uses the same form endpoint/keys and untransformed password as both historical Python versions. Accepting only integer `0` or string `"0"` rejects booleans/floats/malformed token shapes. [Privacy-bounded public-source comparison](evidence/android-3.3.1/public-login-contract.json). No identifiers, credentials, sessions, account bodies or private screenshots are included.

At the original release checkpoint, real-account APK login/restoration was unverified; the 20 November follow-up above now supplies that separate actual-APK evidence. **STILL NOT VERIFIED:** original historical incident cause, physical ARM64/vendor layouts, paid providers and live OCR accuracy. Browser authentication evidence is separate from Android app evidence. The screenshot below is an actual native synthetic fixture, not real courses. [Migration/backup guide](android-beta.md).

<img src="screenshots/android-3.3.1-native-dashboard-fixture.png" width="360" alt="Native Android synthetic session restored to the task home">

## Historical records retained below

The dated records below describe their original state, including obsolete signing/session limitations. The subsequent records above document signing approval, the session changes and later tests. Results apply only to the builds identified in each record.


## Published Android Beta — 25 October 2026

[Release](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.0-android) is public, **Pre-release**, with exactly seven assets and no fixture/debug APK. Immutable annotated tag `v3.3.0-android` peels to `e402b78e558cc763b0e1fad87991674bb8bc831f`. Exact-ref ruleset [25790565](https://github.com/styayur/LGXT-Assistant/rules/25790565) prohibits update/deletion with no bypass actors. Existing releases/tags/assets were not replaced.

[Full final workflow](https://github.com/styayur/LGXT-Assistant/actions/runs/40167960538) passed build, durable signing and both native flows. Required PR #29 CI, CodeForge, dependency audits and CodeQL passed; Python regression count **129**. Candidate `c91ea69` and its failed native attempts were withheld. The restore-success notice behind an open confirmation revealed a real route-close/view-replacement race; PR #29 closes the specific dialog, waits for dismissal, and consumes the choice once. Earlier attribution to input timing alone was incomplete. Failure records remain available and were not counted as passes.

APK SHA-256: `c0e2d4bfc307893baba457d8f1bf0e77ffc3884d87b88c750af4b9252b7811ad`. Durable certificate SHA-256: `0ec0084b65aff166d379206ca244ea54904511e95573b15fd2159bd4bd604114`. Package `io.github.styayur.lgxt_assistant_mobile`, version `3.3.0`, versionCode `4`, minimum SDK 24, target SDK 36, ARM64 and x86_64. Independent local SDK verification matched the CI identity. All six manifest checksums passed; the checksum file itself and every asset matched GitHub digest/size metadata. Assets were downloaded afresh from the draft, verified, published, then downloaded and verified again; the actual public release page was reopened.

The **exact ordinary release-signed APK** passed install/launch, default HTTP rejection, synthetic-document import via the Android picker, same-certificate reinstall with notes retained, process termination/restart, system Back, background resume and export/edit/import exact-content recovery. Historical 3.2.1 installation followed by update correctly returned signature incompatibility. The separate fixture passed course/question navigation, mock grade confirm/cancel, vision denial before requests, notes and backup, plus 18 native decoder/storage/security checks. No real grade or paid provider request was sent.

Compact evidence: [SDK identity](evidence/android-3.3-release/APK-IDENTITY.json), [ordinary APK](evidence/android-3.3-release/device-acceptance.json), [separate fixture](evidence/android-3.3-release/device-fixture-acceptance.json). Screenshots: [actual release HTTP rejection](screenshots/android-release-http-blocked.png), [actual release with restored synthetic note](screenshots/android-release-restored-synthetic.png). The latter contains synthetic offline data, not a real course.

Signing backup recovery passed from disk, including restored-key challenge and SDK APK signing; two main-only Environment Secrets persist the identity. The backup and recovery information were kept separately on local storage. Offline or offsite custody was not established. See [signing maintenance](android-signing.md). Users must verify external question backups before uninstalling, then import and compare; exports exclude credentials and all-state migration is not claimed. Original 3.2.1 has no question-document export feature.

Physical ARM64/vendor coverage, real LGXT behavior, official HTTPS, paid providers and OCR accuracy remain unverified. Word/PDF math remains LaTeX source. [Research](research/ANDROID_LIMITATIONS.md) records evidence, scope and issues #25/#26. Historical preparation records follow.


The following preparation entries are historical records; the published outcome above is authoritative. Historical Windows/assignment evidence is retained afterward.

## Durable signing preparation — 25 October 2026

The maintainer explicitly approved the new identity and reinstall requirement. Baseline `8e3b9d6f960f55e779561a9d20301bc2615e85b7` and all its main/PR checks passed; the application/dependency source still equals the accepted candidate. Public durable certificate: `0ec0084b65aff166d379206ca244ea54904511e95573b15fd2159bd4bd604114`. Independent encrypted-backup recovery and restored-key SDK signing passed; the recovery procedure is in [android-signing.md](android-signing.md), without secret values. Local updated Python suite: **126 passed**, including missing/mismatched credentials, non-main signing, synthetic APK, SDK/debuggable manifest, ABI and release metadata rejection. The local signing smoke result is not a release build. Build and signing jobs in run 40116616146 passed at `c91ea694423bfc2b90c59c731ad19f7d0f134057`; its two native attempts stopped at an unactivated import confirmation (dialog still open, no application traceback). These attempts are failures, not backup acceptance. A third native run (40118945412) exposed a stronger diagnostic: the restore-success Snackbar appeared behind the still-open confirmation. Thus the callback executed; earlier attribution solely to missed input was incomplete. The app now closes the specific dialog, waits for its dismissal before restoring/replacing the view and opening a Snackbar, and consumes the choice exactly once. Regression tests cover cancellation, delayed dismissal and duplicate events retaining the previous revision. A fresh signed build and native acceptance are required; the c91ea69 APK is withheld. A read-only companion workflow rechecks the immutable signed artifact, successful build/sign provenance, source equality and SDK identity before repeating native acceptance. Final native/publication outcomes will be recorded separately after execution. The older Android section below describes the pre-authorization state.

## Android 3.3 Beta preparation — 24 October 2026

**On 24 October**, PR [#24](https://github.com/styayur/LGXT-Assistant/pull/24) prepared the Android Beta. No `v3.3.0-android` tag or GitHub Release existed yet. Development started from clean `main` at `b4c02a7ec2a4d158bf8980a1e116929b819be1e6`, on a separate Android branch. No unrelated PR or historical release was changed.

### Build, artifact and security evidence

- [Candidate run 40093464655](https://github.com/styayur/LGXT-Assistant/actions/runs/40093464655): the **build-apk job passed**, producing ordinary and separately marked synthetic fixture APKs. The overall run failed on the earlier native UI driver; it is not recorded as an overall pass. The final app source is `f44d146dca14aa9183322bf5650660edfabcd1e0`. Later acceptance runs require a zero diff across app, dependency, native recipe and fixture-entry source before reusing its exact bytes.
- Ordinary APK SHA-256: `54dd2ebad9a1f77aecbd46b852bf8157e1a33b710fd0c4f83193e3d119465b07`. Local Android SDK signature verification and all six manifest checksums passed on the downloaded artifact. Package `io.github.styayur.lgxt_assistant_mobile`, versionName `3.3.0`, versionCode `4`, min SDK 24, target SDK 36, ABIs `arm64-v8a` and `x86_64`.
- Temporary **test-only** certificate SHA-256: `89b63bb74ad0f9462e63488bef860e67325c0ae88af4b76f10e1bbcf3dcbb1b8`. A valid cryptographic signature does not make this a permitted publication identity. Fixture APKs and temporary-key APKs must never be release assets.
- Pillow 13.0.0 built from hash-verified upstream source with pinned Forge/Crossenv/CPython/NDK inputs. Actual wheel ELF headers, platform tags, metadata and required decoder modules verified locally for ARM64 (machine 183) and x86_64 (machine 62). Wheel SHA-256: ARM64 `5405f51bd900ddf4bf3baaadd1dda03e2d9170df299db01776ef0cb9a61c82e3`; x86_64 `aaea5d4e9e32741cba7d6ef1b90b86a9f3fe616c71955b5dd110a2ebe96b3b55`. Build logs, constraints, recipe/diff, input/output hashes and environment freeze are retained in the Actions wheel-evidence artifact. This is a repeatable recipe, not a bit-for-bit reproducibility claim.
- Local Python 3.13: **121 passed**. Tests cover full decode/MIME/resource limits, storage atomicity/corruption/import, provider serialization/cancel/redirect/stream bounds, stale auth and submission callbacks, lifecycle enums, and release-identity rejection. Targeted Bandit: zero findings, with no suppressions. Root/mobile pip-audit, npm audit, CodeQL and CodeForge 0.2.1 passed on the acceptance-driver commit ([checks](https://github.com/styayur/LGXT-Assistant/pull/24/checks)); final documentation commits must also satisfy the required checks; CodeForge baseline is unchanged. A local root pip-audit query timed out contacting PyPI; successful CI audits provide the dependency result. Native-library CVE coverage remains separate; the build audit explicitly reports source-only Mobile Forge as unindexed.
- Real Flet browser-renderer fixture regression passed after the final app changes. Control tests cover 390×844, 360×740 and 390×480; browser screenshots clearly display the fixture banner. Browser checks do not establish native Android acceptance.
- OCR corpus: 12 self-authored rendered samples, mock responses only; 11/12 schema parse, 8/12 normalized exact match, 10/12 render, 4/12 require correction. **Zero live OCR calls; no measured model accuracy.**

### Native Android acceptance

Ordinary candidate installed and launched in Android 15/API 35 x86_64 emulation, with default HTTP rejection using dummy inputs, offline library, background resume and force-stop restart. Historical 3.2.1 installed in the disposable emulator; attempting the new candidate correctly returned `INSTALL_FAILED_UPDATE_INCOMPATIBLE`. Native fixture decoder self-checks passed all 18 cases (PNG/JPEG/WebP, malformed/truncated/corrupt/oversize/bomb/multiframe rejection, repeated decode, HTTP tripwire, notes restart, password persistence refusal and corrupt-store fail closed).

[Native acceptance run 40095767034](https://github.com/styayur/LGXT-Assistant/actions/runs/40095767034) **passed** after its source-equality gate. Both ordinary and isolated fixture APKs installed and launched. Fixture paths passed course/assignment/question navigation, submission cancellation/confirmation without a server, note editing/saving, unconfirmed vision rejection before a provider request, note restoration after process termination, system Back, background resume and native file-picker export/import. The backup test exports a note, modifies and saves it, then imports and verifies the original exact value. It does not rely on a transient success notification. No native/Python crash was present in the acceptance logs.

The earlier import-driver failure was corrected by waiting for settled Flutter dialog bounds after returning from the Android picker; no app validation/confirmation gate was removed. Earlier native runs also exposed a real Flet lifecycle enum mismatch, now fixed and covered against every runtime enum member. Historical failed runs remain visible.

Compact reports: [ordinary APK](evidence/android-3.3/device-acceptance.json), [synthetic fixture APK](evidence/android-3.3/device-fixture-acceptance.json). Native screenshots: [login](screenshots/android-native-login.png), [HTTP rejected](screenshots/android-native-http-blocked.png), [fixture with actual Android keyboard](screenshots/android-native-keyboard-fixture.png), [fixture saved status](screenshots/android-native-saved-fixture.png). Fixture screenshots display a synthetic-data banner; they are not real courses. Full logs/XML/actions/screenshots are in the native acceptance artifact. Native image decoding is covered by the 18 self-checks; image zoom gestures, live image networking and vendor-specific layout are not established by this small flow.

### Signing and remaining limits

Historical 3.2.1 APK SHA-256 `6a9ec5a4113a1a24a4bfad29068158544aa526f892ffa972b590d53a7e29487d`; verified certificate SHA-256 `26c318acad5518ef0344e68e54bfb976a9ea23ab1d26a324f1c88c024ee86f49` (Android Debug DN). Historical workflow supplied no persistent key. The repository Secrets list was empty during the 24 October inspection. No key was tracked. The standard local debug certificate differed. No private key values were read into reports and no broad disk search was performed. The original signing key was missing. A new identity would require backing up data and reinstalling. The maintainer approved the change the next day.

No physical ARM64 device, real LGXT login/grade write, live paid provider, OCR accuracy, provider billing cancellation, vendor-specific keyboard or all-Android-version coverage is claimed. Native offline recovery is not a cloud-sync or encryption claim. Slow-network/429/5xx/timeout/cancel boundaries use synthetic transport/control tests rather than a live platform. HTTPS remains unverified after credential-free HTTP HEAD and failed TLS negotiation. Word/PDF equations remain LaTeX source. Detailed sources, dates, decisions and follow-ups: [Android limitations](research/ANDROID_LIMITATIONS.md), [OCR #25](https://github.com/styayur/LGXT-Assistant/issues/25), [equation export #26](https://github.com/styayur/LGXT-Assistant/issues/26).

## Historical assignment upgrade verification

Date: 24 October 2026 (Asia/Singapore). This record separates executed checks from release gates still in progress. Earlier historical evidence follows below.

## Audit baseline

- Clean original checkout on `codeforge/regression-ci-v0.2.1`; fetched current `origin/main` at `8d7be85` before creating `feat/assignment-workspace-security`. No pre-existing tracked changes were discarded.
- Published releases: desktop v4.0.1, Windows web v4.1.0-web, Android historical v3.2.1. Open PR #20 is an unrelated dependency update and was not modified.
- Baseline Python 3.13 suite: 51 passed. Baseline npm build passed; npm audit found four transitive KaTeX findings. Default shell Python 3.14 lacked pytest, so actual checks used installed Python 3.13.
- Recent main workflows passed. Historical failures included a loopback test timeout on a dependency branch and CodeForge regression findings; they were inspected and are not attributed to this change. Main rules require PR+squash, CodeForge regression, python and frontend checks; zero approving reviews are required.
- No credentials were sent to LGXT. HTTP HEAD responded, HTTPS handshake failed. This is an environment observation; secure API availability remains unverified.

## Executed during implementation

| Check | Evidence / limits |
| --- | --- |
| Python | 103 passed after shared transport/document, export, batch and Flet tests; later changes require rerun before release |
| React production build | Passed with npm lockfile; assignment/editor chunk is lazy-loaded |
| Existing browser checks | Passed themes, recovery, command palette, streaming/stop/regeneration, course pagination, confirmation and five viewport sizes |
| Assignment browser checks | Passed all three batch scopes, no writes before confirmation, cancellation, original image, recognition correction, rich math/table/source round trips, safe HTML, saved document and question AI context; 390×844 and 390×480 layouts |
| Flet controls | Synthetic login/course/assignment/document/save and confirmed single submission at 390×844, 360×740 and 390×480; no actual platform writes |
| Dependencies | npm audit zero findings after KaTeX deduplication. pip-audit zero findings for updated desktop requirements. Mobile audit is separately recorded by CI |
| Static security | Targeted Bandit on changed network/provider/document/bridge/storage/export/batch/local-server boundaries: zero findings after repairs; does not certify every historical line |
| Export | Word reopened with two embedded images and a table, LaTeX source retained. PDF rendered with Poppler for visual review; native mathematical typesetting is not claimed |

`docs/screenshots/assignment-*-fixture.png` are captures of the actual built React UI with synthetic course/model responses. Existing `modern-*.png` are browser UI captures, not native Android images. Software-keyboard behavior is approximated by reduced height; it is not a real Android IME test.

## Packaging and external gates

Windows local builds and exact-tag GitHub build/startup workflows are being verified. A build command alone is not acceptance; both actual desktop EXEs and the Web EXE must pass their smoke checks. No merge/tag/release is claimed by this interim record.

Android signing secrets are absent (`gh secret list` returned no secrets). No new signed APK, physical-device check or production Android release is claimed. Flet browser preview required compatible flet-web/FastAPI versions and stalled at its loading screen in this environment. `flet-runtime-loading-390.png` records only that loading state, not the updated Android interface. No Android visual acceptance is claimed.

No real platform login, grade submission, paid model generation, live OCR accuracy benchmark, handwriting/diagram study, LAN deployment or independent final-grade verification was executed. Fixture tests do not establish real-provider compatibility or platform permission.

## Commands used during the October upgrade

For current prerequisites and checks see [Contributing](../CONTRIBUTING.md) and [Security](../SECURITY.md). The October dependency audit predates the Pillow exception.

```powershell
py -3.13 -m pytest -q
py -3.13 -m compileall -q api.py tasks.py question_documents.py exporter.py desktop ui mobile/src web_app.py
npm ci --prefix frontend
npm run build --prefix frontend
py -3.13 scripts/check_frontend.py
py -3.13 scripts/check_assignment.py
py -3.13 scripts/check_web.py
py -3.13 -m pip_audit -r requirements.txt
py -3.13 -m pip_audit -r mobile/requirements.txt
py -3.13 -m bandit -r desktop/bridge.py desktop/storage.py mobile/src tasks.py exporter.py web_app.py
# After builds finish, without concurrent frontend rebuilds:
py -3.13 scripts/check_package.py
py -3.13 scripts/check_web.py --exe dist/LGXT-Assistant-Web.exe
```

See the GitHub PR and workflow links in the final delivery record for post-commit results. Published assets, if any, are independently checked by `scripts/verify_release.py` against SHA256SUMS and GitHub asset digests. Historical releases are unchanged.

The Android OAuthlib audit blocker was resolved by migrating to Flet 1.0.5 and requiring OAuthlib >=4,<5. The mobile control flows and atomic local notes store are regression-tested; the October tests used no advisory exception. Signing and device acceptance were still pending at this checkpoint.

Flet migration verification: 1.0.5 (Apache-2.0), OAuthlib 4.0.0; mobile audit and control tests pass. Durable mobile notes use FLET_APP_STORAGE_DATA with atomic schema-1 writes, unsupported-version backups and no password persistence. Legacy username migration and password removal use the asynchronous SharedPreferences service. Flet 1.0.5 selects Flutter 3.44.8 for candidate builds. No signed APK/device result is implied.

Local interim desktop packaging was rejected: a frontend rebuild occurred during artifact collection, and the portable smoke check failed. Those interim files were not published. Exact-tag release jobs build without concurrent edits and must pass fresh ZIP extraction plus both EXE startup checks. The separate local Web EXE passed real Chromium launch, RPC/session, persistence, export and layout checks.

Actual Flet 1.0 browser-renderer fixture flow passed: keyboard login, dashboard, course, assignment and question document at 390×844; reduced-height capture at 390×480. `android-flet-*-fixture.png` contain synthetic data from the isolated FixtureClient. These are genuine Flet browser renders, not native Android APK screenshots. The earlier loading-only capture documents the superseded 0.25 runtime failure.

The historical Windows loopback test timeout was reproduced with Tk Variable destruction on a server worker. The legacy startup test now destroys and collects its Tk callback cycles on the owning thread and asserts the app is released, without increasing HTTP timeouts or removing origin checks. A candidate Android build was also attempted; the first attempt exposed an interactive Flutter installation prompt. The workflow now pins the Flet-matched Flutter 3.44.8 and uses its supported --yes option. Signing/device acceptance still gate publication.


## Exact-tag Windows publication

PR #22 was squash-merged at `15b849cbf024e36d16e6b49abe46967435fbab13`. The immutable desktop `v4.1.0` and web `v4.2.0-web` tags resolve to that same verified application tree. [Required PR verification](https://github.com/styayur/LGXT-Assistant/actions/runs/40000574032), [CodeForge](https://github.com/styayur/LGXT-Assistant/actions/runs/40000574033), [CodeQL](https://github.com/styayur/LGXT-Assistant/actions/runs/40000566025), [security](https://github.com/styayur/LGXT-Assistant/actions/runs/40000574072) and [mobile dependency audit](https://github.com/styayur/LGXT-Assistant/actions/runs/40000574126) passed. Application regression count: 103; the later draft-verification tooling adds five tests (108 total).

The [desktop tagged build](https://github.com/styayur/LGXT-Assistant/actions/runs/40001560971) passed source, UI and both EXE startup checks, including a fresh portable extraction. The [web tagged build](https://github.com/styayur/LGXT-Assistant/actions/runs/40001566407) passed the actual uploaded EXE's browser checks. Both stopped safely at draft metadata verification: REST `releases/tags` returns 404 for drafts. The original files stayed in their drafts until the finalizer could check them.

The corrected verifier uses `gh release view`, compares local SHA256SUMS, actual downloaded bytes, GitHub digests, exact asset set, channel, beta status and source commit. `finalize-release.yml` downloads those existing exact-tag artifacts, launches them again, and publishes only after all gates pass, then rechecks the published record. Publication status and finalizer evidence are authoritative on the [desktop release](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.1.0) and [web release](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.2.0-web). No tag or historical asset is rewritten.

Android candidate [build 40000566710](https://github.com/styayur/LGXT-Assistant/actions/runs/40000566710) failed to resolve `Pillow>=13` for Android ARM64. Only 12.2/12.3 wheels were available at the time. The team kept the security requirement, built its own wheels and [published the signed Android Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.3.0-android) on 25 October after native acceptance.
