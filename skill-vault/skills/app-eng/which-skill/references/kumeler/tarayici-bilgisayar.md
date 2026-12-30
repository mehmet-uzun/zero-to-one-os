# tarayici-bilgisayar

Tarayıcı ve bilgisayar kullanımı otomasyonu

| Method | Kind | Use when | How to open |
|---|---|---|---|
| `browser-operator` | skill | Drive a live web browser step by step: navigate, click, fill forms, read page content, act on a logged-in site, manage tabs, snapshot-ref loop. Not test suites, bulk scraping or desktop apps… | read and follow `library/tarayici-bilgisayar/browser-operator/SKILL.md` |
| `desktop-operator` | skill | Operate native desktop apps or a phone, emulator or simulator through the screen: accessibility tree, element refs, click, type, menus, windows, verify via snapshot diff. Not web pages or apps with… | read and follow `library/tarayici-bilgisayar/desktop-operator/SKILL.md` |
| `native-app-cli` | skill | Manage local reminders, notes and calendar apps via their own CLI or scripting interface instead of GUI clicks; verify via JSON output; clarify device reminder vs agent scheduler, due vs alarm… | read and follow `library/tarayici-bilgisayar/native-app-cli/SKILL.md` |
| `screen-capture` | skill | Produce screenshot image files: full-page capture of long or lazy-loaded web pages, element, window, region, whole desktop, multi-monitor, responsive width sets, render local HTML to image. Not… | read and follow `library/tarayici-bilgisayar/screen-capture/SKILL.md` |
| `screen-image-analysis` | skill | Inspect and measure an existing screenshot or image: crop and zoom, element position, diff between two images, exact pixel color and geometry, OCR of long screenshots or chat history. Not image… | read and follow `library/tarayici-bilgisayar/screen-image-analysis/SKILL.md` |
| `terminal-session-control` | skill | Drive interactive CLIs, REPLs and agent sessions in terminal multiplexer panes: list sessions and panes, capture output, send literal text and keys, watch confirmation prompts, label panes by role… | read and follow `library/tarayici-bilgisayar/terminal-session-control/SKILL.md` |
| `ui-demo-recording` | skill | Record a UI flow as an evidence-grade GIF or video demo from one clean run: trim, speed up, final hold, fit size and color limits, optionally attach to PR description. Not single screenshots. Arayüz… | read and follow `library/tarayici-bilgisayar/ui-demo-recording/SKILL.md` |
| `web-task-runner` | agent | Delegate a multi-step web task to a separate-context agent that returns only schema-shaped JSON, evidence paths and approval or takeover requests; use when page output would bloat context. Web… | read and follow `library/tarayici-bilgisayar/web-task-runner/SKILL.md` |
