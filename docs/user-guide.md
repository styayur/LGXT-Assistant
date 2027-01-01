# Assignment workspace guide / 作业工作区使用说明

## Android 3.6.0 · Continuity

**请勿安装或继续使用 3.2.0、3.2.1 和 4.1.0-web 附带的 APK。** 卸载前请按[迁移指南](https://github.com/styayur/LGXT-Assistant/blob/main/docs/android-beta.md)核对备份。3.6.0 Beta 所含 Pillow 模块仍受[安全公告](https://github.com/styayur/LGXT-Assistant/blob/main/SECURITY.md)影响。

1. 登录页的「在此设备恢复会话」在设备支持时默认勾选。共用设备请取消勾选。此设置可加密保存登录账号、平台地址、令牌、Cookie 和时间信息，最长七天，不保存密码。允许明文 HTTP 后，传输内容仍可能被截获或篡改。成功同步后，重启可先看带时间的历史快照。超过 24 小时的完整同步标记为过期。手动刷新不会提交成绩。只有平台确认的完整结果可用于判断完成状态。
2. 主页漏斗选择课程。日历图标导出所选课程中已显示的待办，单行图标导出该项。缺少具体时刻或课程、作业编号的项目会跳过。时间按 UTC+8 分组，含偏移的时间会先换算。未来三个自然日为即将截止。
3. 题面和解答停止输入约 1.2 秒后自动保存。保存失败时留在原页，检查空间及权限后手动保存。重启后在本地资料打开标有草稿的条目，核对后保存。恢复前一版会改动当前题面和解答，仍按自动保存规则写入。Markdown 文件只含题面和解答等文本。
4. 在本地资料搜索关键词，按课程、最近学习或编辑排序，收藏或标记错题。误删可从回收站恢复。旧资料从「查看旧版及未归属资料」进入。登录页离线入口仅显示未归属资料。要把旧资料转入当前账号，先导出旧库，再返回账号资料确认导入。仅导入本人可信备份。
5. 卸载前分别导出各资料库的 JSON 并逐份核对。先保存草稿并恢复需要保留的回收站条目。备份仅含当前有效题目文档，包括其中的图片、答案、资料摘录和已保存的讨论，不含登录凭据、历史版本、草稿、收藏和错题标记或作业快照。每个库最多 32 MiB。
6. 识别题图和 AI 分析都会将课程名、作业名、题号、题面、解答及已有的讨论和资料摘录发送给配置的服务。识别时会发送题图，分析时可选择是否发送。请先检查资料和服务的计费规则。停止接收不保证停止计费。

See the [Android guide](https://github.com/styayur/LGXT-Assistant/blob/main/docs/android-beta.md) and [release history](https://github.com/styayur/LGXT-Assistant/blob/main/CHANGELOG.md) for offline use, export scope and limitations.

## Historical desktop workflow

These steps cover [Windows desktop 4.1.0 Beta](https://github.com/styayur/LGXT-Assistant/blob/main/docs/releases/v4.1.0.md) and
[Windows Web 4.2.0 Beta](https://github.com/styayur/LGXT-Assistant/blob/main/docs/releases/v4.2.0-web.md). The earlier desktop 4.0.1
does not include the assignment upgrade.
以下操作适用于 Windows 桌面 4.1.0 测试版和网页 4.2.0 测试版。桌面 4.0.1 不含作业工作区升级。

1. Open **我的课程**, log in and choose a course, assignment and question. The official endpoint is HTTP and HTTPS is unverified. Plaintext access is blocked unless you explicitly accept its risk for this login. Keep the persistent warning in mind; credentials are not saved in compatibility mode.
2. Both recognition and analysis send question context, including any existing solution, discussion and selected excerpts. Check those fields before continuing. The original image is the source. Click it to open at full size. **图片转 LaTeX** sends it to your configured vision service; crop controls specify left/top/width/height percentages of the original image. The full source stays intact.
3. In **检查识别结果**, correct text and LaTeX, inspect the rendered preview and select **应用校正结果**. Recognition is machine-generated and can be wrong. Editing is local until you initiate another AI operation.
4. Edit the question source and rich-text solution. Click a formula to change its LaTeX. Use **Markdown 源码 → 转换并应用** for explicit import; preserve the original if a dialect is unsupported. The local image picker supports PNG/JPEG/WebP up to 2 MB. Do not paste secrets into documents.
5. In the question's AI panel, select text sources from the existing workspace, decide whether to include the image, and click **使用 AI 分析此题**. This sends the displayed text context and the separately selected original/cropped question image to your configured service. Other images embedded in the solution stay in the local document and are represented by a placeholder in AI context. First verify vision capability in **设置 → AI 模型**; remove images for text-only models. Add a reviewed reply to the solution before asking for its revision. AI is fallible; source labels are context provenance, not fabricated citations.
6. Select **保存题目文档**. Unsaved changes are indicated; save before navigating. Previous versions remain in `.previous.json` next to hashed question files under `%APPDATA%\LGXT-Assistant\desktop`. Exports are written to the configured export directory under `question-documents`. Markdown keeps full source. Word/PDF preserve basic blocks and original image; formulas are LaTeX source. Validated embedded editor raster images are included. Remote images are not downloaded.
7. **一键满分** is available at course, assignment and all-course levels. Check scope, count, target 100, known attempts and incomplete retrieval. Confirm once to change server records. **停止后续请求** stops scheduling future writes; committed changes cannot be rolled back. `succeeded` means the platform acknowledged the request; `verification_required` means check the platform before attempting again. No reliable independent final-grade/attempt verification API is known.

### Android differences

Android has a separate Flet interface with original image zoom, Markdown/LaTeX correction, local saved question notes, recognition and contextual analysis. Enter an OpenAI-compatible HTTPS vision endpoint, model ID and key for this session. It does not provide the desktop rich editor, crop or Word/PDF export. Source controls are checked at 390×844 and reduced keyboard height; these are not signed APK or physical-device tests.

### Windows 操作提示

识别和分析都会发送题目上下文，请先检查题面、解答、已有讨论和所选资料。以原图为准，识别后先校正。切换页面前保存。Word 和 PDF 中的公式保留 LaTeX 源码。提交前请核对范围和数量，超时后先到平台核实。取消不能撤回已提交的更改。

Back up local data while the app is closed. Keep original images and Markdown sidecars with exported documents. The old 4.0.1 PDF guide remains historical and is not included as the new release guide.
