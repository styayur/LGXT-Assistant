# Licensing notice

Current application license: **AGPL-3.0-only**, as recorded in LICENSE.
The text below preserves historical notices and upstream MIT attribution; older GPL statements describe previous versions and do not relicense this version.

Windows Desktop and Windows Web builds include the MIT editor and ProseMirror notices from docs/third-party-editor-notices.txt. See docs/editor-decision.md for the original selection. Android uses scripts/collect_android_notices.py to extract notices from the APK.

Android builds apply a one-field Flutter 3.47.9 AutofillScope privacy backport so
the requested no-personalized-learning setting reaches Android. Flutter's
BSD-3-Clause copyright and terms remain in its source/APK notices and
packaging/flutter/LICENSE.flutter. Exact baseline/output hashes and the related
open upstream issue/PR are recorded in packaging/flutter/autofill-backport.json.
Existing released APKs are not modified by this build-time patch.

---
LGXT Assistant（理工学堂助手）
============================

Copyright (c) 2026 Styayur
SPDX-License-Identifier: GPL-3.0-or-later

本工具衍生自 LGXT-Assistant 项目，仅限学习交流使用，请勿转卖或用于商业用途。

本版本（LGXT v3.0）由 Styayur 在保留原功能、业务逻辑与交互流程的前提下，
对代码进行精简重构并完成 UI/UX 视觉升级，以 GPL-3.0 协议分发。

LGXT-Assistant 原项目以 MIT License 发布。依据 MIT 许可要求，随本发行版
保留其版权与许可声明如下：

--------------------------------------------------------------------------
MIT License

Copyright (c) [2024] [LGXT-Assistant]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.


--------------------------------------------------------------------------

LGXT-Assistant v3.0 整体（含对原项目的修改与新增部分）按以下
GNU GENERAL PUBLIC LICENSE Version 3 授权：
# Android design and build security additions (2026-11-18)

Material Design 3 UI Skill: https://github.com/skydashnet/material-design-3-ui-skill,
commit 82783f76de4a5b08a60421cae935cf8de7ca1ee8. MIT, copyright 2026 Material
Design 3 UI Skill contributors; original license and reviewed guidance retained
under docs/design/material3-skill. Guidance only, no installer executed.

The picomatch 4.0.7 development-tool backport is adapted from styayur/gitpad-plus
under AGPL-3.0-only. Original picomatch MIT license is installed unchanged and
hash-verified; patch and executable provenance are in frontend/patches. It is not
an upstream fixed release and does not form part of the Android APK.

