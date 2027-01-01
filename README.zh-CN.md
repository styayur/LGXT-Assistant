# LGXT Assistant · 理工学堂助手

[English](README.md) · [发布](https://github.com/styayur/LGXT-Assistant/releases) · [使用说明](docs/user-guide.md) · [安全](SECURITY.md) · [验证记录](docs/VERIFICATION.md)

> **请勿安装或继续使用 3.2.0、3.2.1 和 4.1.0-web 附带的 APK。前两个版本的 APK 与校验清单不符，Web 清单未列出 APK。卸载前先[核实外部备份](docs/android-beta.md)。**

用理工学堂助手查看作业、保存笔记、把题图转成可编辑的 LaTeX。配置 AI 服务后，还可以针对当前题目提问。

**[下载 Android 3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android)** · Android 7.0+ · 升级前请备份笔记。Windows 保留历史版本。

[3.6.0 安装包](docs/releases/v3.6.0-android.md)仍包含[安全公告](SECURITY.md#dependency-advisory-exemption-25-december-2026)涉及的 Pillow 模块。已检查的应用代码没有调用它。后续构建的改动不影响此安装包。

## 初次使用 Android 版

1. 按发布页的 `SHA256SUMS.txt` 校验 APK。卸载旧版前请阅读[迁移指南](docs/android-beta.md)。
2. 登录并同步。加密会话未过期时，可离线查看上次快照。联网后请刷新，确认作业是否完成。点日历图标可将截止时刻明确的作业导出为 ICS 文件。
3. 编辑后请核对保存状态。卸载前先保存草稿，从回收站恢复要保留的笔记。各账号的资料库和未归属资料库都要分别导出并核对备份。各厂商手机上的表现尚未验证。

[![Verify](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml)
[![AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)

<img src="docs/screenshots/android-3.6.0-dashboard-fixture.png" width="360" alt="Android 3.6.0 Continuity 首页，合成作业数据">

Android 3.6.0 · Continuity 首页，由应用自身的 Flet 渲染引擎绘制，课程与作业均为合成数据。3.4.0 的模拟器登录截图与两张模拟数据预览：[登录页](docs/screenshots/android-3.4.0-native-login.png) · [题目与解答预览](docs/screenshots/android-3.4.0-question-fixture.png) · [本地资料预览](docs/screenshots/android-3.4.0-library-fixture.png)

## 从当前作业开始

首页显示未完成作业、截止日期、剩余次数与进度。点待办卡片上的筛选图标选择参与统计的课程。自动模式排除标为「未激活」的课程，即尚未绑定图书增值码的课程。若加载失败，点「查看未加载的课程」，仅重试受影响的课程。

- 原图缩放、可编辑 LaTeX/题面与解答笔记、围绕当前题目的显式 AI/识别操作。
- 本地资料离线阅读，原生文件选择器导出/导入备份，保留前一版；不包含桌面富文本、裁剪或 Word/PDF 导出。
- 3.6 系列始终使用浅色界面，留出手机安全区域，编辑笔记时保存按钮常驻底部。可选设备加密会话恢复，不保存密码。

Windows 历史版功能见[使用说明](docs/user-guide.md)。

## 平台连接限制

**2026 年 10 月 24 日，无凭据检查确认官方 HTTP 有响应，但无法验证 HTTPS。** 只有明确允许明文传输后，应用才会发送 HTTP 请求。传输内容可能被截获或篡改。应用不会自动切换协议或关闭证书校验。部署时如有经验证的 HTTPS 接口，可通过 `LGXT_API_BASE` 配置。

Android 会记住是否允许明文传输。设置页显示当前连接状态，变更后需要重新登录。设备支持安全存储时，「在此设备恢复会话」默认勾选。共用设备请取消勾选。加密会话最长保留七天，包含登录账号、平台地址、令牌及 Cookie。Android 不保存密码。Windows 客户端使用明文传输时会持续显示警告。详见[连接与存储说明](SECURITY.md)。

题图仅允许配置的平台主机、公共网络地址及受支持的位图格式；拒绝外部主机、重定向、私有 IP、无效图片、超限响应和不安全数据 URL。因此部分合法外部图床也可能无法加载，须单独审核后再支持。

AI 仅在用户发起时发送，内容会离开本机。请在 AI 设置核实当前服务/模型支持图片后勾选视觉能力；不根据自定义模型名猜测支持情况，服务仍可能拒绝。软件不附带模型密钥或真实平台账号。

## 按渠道下载

请按发布页的 `SHA256SUMS.txt` 核对下载文件，详见[渠道规则](docs/release-channels.md)。

| 渠道 | 升级版本 / 状态 | 安装方式 |
| --- | --- | --- |
| Windows 桌面 | [v4.1.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.1.0) | Windows 10/11 x64，需 WebView2；运行 EXE，或完整解压便携 ZIP，保留 `_internal` |
| Windows 网页 | [v4.2.0-web Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.2.0-web) | Windows 10/11 x64；启动 Web EXE，保留控制台，用 Edge/Chrome 打开私有本机链接；无需 WebView2 |
| Android | [v3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android) | Android 7.0/API 24+、ARM64，另含模拟器用 x86_64。持久证书不变，已在模拟器验证从官方 3.3.2 和 3.5.0 覆盖升级。3.2.0/3.2.1 须先核实备份再重装。见[迁移指南](docs/android-beta.md) |

这两个 Windows 测试版不提供 MSI。校验文件摘要无法单独确认签名者身份。页首对旧版网页渠道的警告针对其中的 Android 附件。

## 本地资料与开发

Windows 文档、会话与设置位于 `%APPDATA%\LGXT-Assistant\desktop`。退出后备份 `%APPDATA%\LGXT-Assistant`，导出文件另行备份。AI 密钥存入系统凭据库。通过 HTTPS 登录时，Windows 客户端也可按用户选择记住平台密码。Android 笔记存本地应用存储，密钥仅存内存，并清理历史明文密码。退出登录清除当前平台令牌。

推荐 Python 3.13、Node.js 22 或 Vite 支持的更新版本：

```powershell
py -3.13 -m pip install -r requirements.txt -r requirements-dev.txt
npm ci --prefix frontend
npm run build --prefix frontend
py -3.13 default.pyw        # WebView2 桌面
py -3.13 web_app.py         # 本机浏览器渠道
py -3.13 default.pyw --legacy
```

[架构](docs/architecture.md) · [编辑器选择与许可](docs/editor-decision.md) · [验证命令](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

应用源代码采用 [AGPL-3.0-only](LICENSE)，作者 StyAyur。[历史署名与第三方声明](NOTICE.md) 保留。漏洞请通过 [GitHub 私密安全报告](https://github.com/styayur/LGXT-Assistant/security/advisories/new) 提交；普通问题可使用 [Issues](https://github.com/styayur/LGXT-Assistant/issues)。

3.3.0 在 Android 15 模拟器中的原生截图：[登录](docs/screenshots/android-native-login.png) · [模拟数据下的软键盘](docs/screenshots/android-native-keyboard-fixture.png) · [模拟数据下的笔记保存](docs/screenshots/android-native-saved-fixture.png)。这些结果不代表真实 ARM64 设备兼容性。

Android 参考资料：[指南与备份](docs/android-beta.md) · [证据与限制](docs/research/ANDROID_LIMITATIONS.md)。测试签名包、调试签名包和模拟数据包均不用于发行。
