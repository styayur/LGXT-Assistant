# Android Material 3 design and skill review

This review describes the [3.3.1 design](../releases/v3.3.1-android.md) on
18 November 2026. The local [guidance](material3-skill/SKILL.md) includes only
the [navigation](material3-skill/references/navigation.md),
[forms](material3-skill/references/forms-and-input.md) and
[accessibility](material3-skill/references/accessibility.md) references.
For other references named in the guidance, consult the
[pinned upstream tree](https://github.com/skydashnet/material-design-3-ui-skill/tree/82783f76de4a5b08a60421cae935cf8de7ca1ee8).
The [MIT license](material3-skill/LICENSE) credits the Material Design 3 UI Skill
contributors, 2026. The app uses no upstream installer or validator.

## Subsequent changes

- [3.4.0](../releases/v3.4.0-android.md) keeps the interface light regardless of system appearance.
- [3.5.0](../releases/v3.5.0-android.md) moved the persistent transport status to Settings. HTTP still requires consent.
- [3.6.0](../android-beta.md) can display a saved snapshot before server validation. Only a locally valid encrypted session can open that account’s snapshot. Refresh online before treating the statistics as current.

## Original design

Intent: students continuing unfinished assignments with one hand. Deadline-ordered
unfinished work is the focal content, then completion progress, then courses and
offline material. Do not treat missing grades, attempts or deadlines as known.

Hierarchy: a headline task count, readable assignment titles, course/deadline
metadata, and a direct open action. Partial network failures must remain visible.
Palette: semantic Material roles generated from the existing academic blue seed.
Surfaces: surface, surfaceContainerLow and secondaryContainer, using tonal
separation. No decorative shadows. Cards contain related editing/form content;
assignment lists use Material ListTile rows.
Typography: platform default, 28 headline, 20 section, 16 body, 14 metadata. No
fixed-height text blocks; long labels wrap. Four-level hierarchy uses weight and
semantic text colors. Spacing: 4-unit grid, 16 outer padding and 8/12/16 gaps.

Component map: bottom NavigationBar for four destinations; FilledButton for login
and saving; outlined/text buttons for secondary actions; TextField for notes;
ListTile for course/task selection; LinearProgressIndicator for measured completion;
AlertDialog for transport consent and destructive/transactional confirmation.
SafeArea and a scrolling body preserve system/IME insets. Buttons target 48dp or
larger; icon-only controls have tooltips. System light/dark mode uses semantic
roles. Formula preview remains safe editable LaTeX source; no untrusted web image
loading or unmeasured rendering engine is introduced.

Session storage: optional encrypted session via flet-secure-storage, including
the username, token and cookies. Passwords are excluded. The API origin is pinned within the stored envelope and a fresh
userInfo check validates restoration. Local note schema 1 and exported backup
format are unchanged. Secure storage failure falls back to manual login; no
plaintext session fallback. Logout invalidates in-flight work and deletes storage.
HTTP still requires an explicit remembered choice and persistent warning.

Verification must distinguish browser renders, synthetic native fixtures and real
platform login. Screenshot/large-text/native results are recorded in the release
evidence rather than assumed from design tokens.
