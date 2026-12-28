# LGXT Assistant · 理工学堂助手

> **请勿安装或继续使用 3.2.0、3.2.1 和 4.1.0-web 附带的 APK。前两件与校验清单冲突，Web 清单未列出 APK。 卸载前先[核实外部备份](docs/android-beta.md)。**

以作业为中心的理工学堂助手：从提交管理、图片转 LaTeX，到 AI 辅助解题与学习资料导出。

**[下载 Android 3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android)** · Android 7.0+ · 升级前请备份笔记。Windows 保留历史版本。

**Android 3.6.0 Beta · [Continuity](docs/releases/v3.6.0-android.md)**。加密会话未过期时可离线查看上次快照，联网后刷新。缓存不能确认全部完成。点日历图标将时间明确的截止项导出为 ICS。笔记自动保存在本机，卸载前需分别备份每个账号和未归属资料。厂商特有行为尚未验证。

[English](README.md) · [发布](https://github.com/styayur/LGXT-Assistant/releases) · [使用说明](docs/user-guide.md) · [安全](SECURITY.md) · [验证记录](docs/VERIFICATION.md)

[![Verify](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/styayur/LGXT-Assistant/actions/workflows/tests.yml)
[![AGPL-3.0-only](https://img.shields.io/badge/license-AGPL--3.0--only-blue)](LICENSE)

<img src="docs/screenshots/android-3.6.0-dashboard-fixture.png" width="360" alt="Android 3.6.0 Continuity 首页，合成作业数据">

Android 3.6.0 · Continuity 首页，由应用自身的 Flet 渲染引擎绘制，课程与作业均为合成数据。历史签名版模拟器截图：[登录页](docs/screenshots/android-3.4.0-native-login.png) · [题目与解答预览](docs/screenshots/android-3.4.0-question-fixture.png) · [本地资料预览](docs/screenshots/android-3.4.0-library-fixture.png)

## 从当前作业开始

Android 首页优先显示未完成作业、平台截止日期、剩余次数与已加载进度，统计范围由你选择计入的课程决定；未绑定图书增值码的课程按「未激活」呈现，不生成错误卡片与无效重试按钮，也不计入统计，真正的加载失败会集中提示并展开明细。进入作业即可查看题目，不需要操作桌面工作区。

- 原图缩放、可编辑 LaTeX/题面与解答笔记、围绕当前题目的显式 AI/识别操作。
- 本地资料离线阅读，原生文件选择器导出/导入备份，保留前一版；不包含桌面富文本、裁剪或 Word/PDF 导出。
- 3.6 系列始终使用浅色界面，留出手机安全区域，编辑笔记时保存按钮常驻底部。可选设备加密会话恢复，不保存密码。

Windows 历史版功能见[使用说明](docs/user-guide.md)。

## 平台连接限制

**2026 年 10 月 24 日，无凭据检查确认官方 HTTP 有响应，但无法验证 HTTPS。** 明文登录及认证请求在明确选择兼容模式前保持阻止。该选择可以记住，密码永不保存。Android 可选使用设备加密存储保留同源令牌与 Cookie，并在启动时向平台验证。应用不会把 HTTP 平台地址改成 HTTPS，也不关闭证书验证。明文传输可能被窃取或篡改：桌面 React 与旧 Tk 界面持续显示警告；Android 自 3.5.0 起首次开启兼容模式时说明一次风险，设置页始终显示真实连接状态，确认风险绝不等同已加密连接。有经过验证的 HTTPS API 时，可通过 LGXT_API_BASE 配置。证据与规则见 [安全说明](SECURITY.md)。

题图仅允许配置的平台主机、公共网络地址及受支持的位图格式；拒绝外部主机、重定向、私有 IP、无效图片、超限响应和不安全数据 URL。因此部分合法外部图床也可能无法加载，须单独审核后再支持。

AI 仅在用户发起时发送，内容会离开本机。请在 AI 设置核实当前服务/模型支持图片后勾选视觉能力；不根据自定义模型名猜测支持情况，服务仍可能拒绝。软件不附带模型密钥或真实平台账号。

## 按渠道下载

请按发布页的 `SHA256SUMS.txt` 核对下载文件，详见[渠道规则](docs/release-channels.md)。

| 渠道 | 升级版本 / 状态 | 安装方式 |
| --- | --- | --- |
| Windows 桌面 | [v4.1.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.1.0) | Windows 10/11 x64，需 WebView2；运行 EXE，或完整解压便携 ZIP，保留 `_internal` |
| Windows 网页 | [v4.2.0-web Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v4.2.0-web) | Windows 10/11 x64；启动 Web EXE，保留控制台，用 Edge/Chrome 打开私有本机链接；无需 WebView2 |
| Android | [v3.6.0 Beta](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.6.0-android) | Android 7.0/API 24+、ARM64，另含模拟器用 x86_64。持久证书不变，已在模拟器验证从官方 3.3.2 和 3.5.0 覆盖升级。3.2.0/3.2.1 须先核实备份再重装。见[迁移指南](docs/android-beta.md) |

新 Windows 附件名包含平台、渠道与版本；请对照该发布的 `SHA256SUMS.txt` 校验。未声明提供 MSI 或可信签名。历史 tag 与附件保持原样；曾有 Android 附件附在网页发布中，历史 Android 请参阅 [v3.2.1](https://github.com/styayur/LGXT-Assistant/releases/tag/v3.2.1)。

## 本地资料与开发

Windows 文档、会话与设置位于 `%APPDATA%\LGXT-Assistant\desktop`。退出后备份 `%APPDATA%\LGXT-Assistant`，导出文件另行备份。AI 密钥存系统凭据库。Android 笔记存本地应用存储，密钥仅存内存，并清理历史明文密码。退出登录清除当前平台令牌。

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

原生 Android 15 模拟器截图：[登录](docs/screenshots/android-native-login.png) · [fixture 软键盘](docs/screenshots/android-native-keyboard-fixture.png) · [fixture 笔记保存](docs/screenshots/android-native-saved-fixture.png)。这些结果不代表真实 ARM64 设备兼容性。

Android 准备状态：[指南与备份](docs/android-beta.md) · [证据与限制](docs/research/ANDROID_LIMITATIONS.md)。测试/调试签名及 fixture APK 不作为发行版分发。
