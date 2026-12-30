---
name: game-studio-init
description: "Install the Game Studios project template (hooks, rules, docs) into a game repo on request, never overwriting. TR: oyun stüdyosu kur, oyun reposuna şablon, game studio başlat."
metadata:
  source: "z2o-vault:gamedev"
  runtime: "antigravity"
---

# Game Studio init

Copy the Claude Code Game Studios project template into one game repository, only when the user asks for it, without overwriting anything, and start it at rigor `minimal`.

## When to use

- The user starts or continues game development work in a repository and wants the studio workflow (`/game-start`, `/brainstorm`, `/dev-story`, the 49 agents) to work there.
- A studio skill reported `project.yaml absent` or `run /z2o-game-3d:game-studio-init first`.

## When not to use

- Non-game repositories, or the zero-to-one-os repository itself (refused, also when the plugin runs from the install cache).
- The user only wants one game-design answer: use the skill or agent directly, no template needed.
- Upgrading an existing studio install: the tool never overwrites; read upstream `UPGRADING.md` and merge by hand.

## What gets installed

All from `${CLAUDE_PLUGIN_ROOT}/project-template/`, into the target repository root:

| Path | What |
|---|---|
| `.claude/settings.json` | Upstream project settings: 12 hook entries (SessionStart, PreToolUse on Bash, PostToolUse on Write and Edit, Notification, PreCompact, PostCompact, Stop, SubagentStart, SubagentStop), deny rules (`rm -rf`, force push, `git reset --hard`, `.env` reads), status line |
| `.claude/hooks/` | 14 bash scripts, including `yaml-helper.sh` |
| `.claude/rules/`, `.claude/docs/` (with `templates/`), `.claude/scripts/`, `.claude/statusline.sh` | Path-scoped coding rules, reference docs, 39 document templates, helper scripts |
| `CLAUDE.md`, `project.yaml`, `docs/`, `design/`, `production/`, `src/` | Project instructions, config, engine reference, registries, empty work folders |
| `.gitignore`, `.gitattributes` | Upstream ignore and line-ending rules, only if the repo has none |
| `.claude/z2o-game-3d-template.json` | Marker: source sha, rigor, list of files created (used for rollback) |
| `.claude/settings.local.json` | Only with `--router-off`: `{"env": {"MASTER_ROUTER_OFF": "1"}}` |

The hooks are project hooks. They run only in that repository and only after Claude Code is restarted at its root. Nothing is installed globally.

## Steps

1. **Confirm the target.** Resolve the repository root with `git rev-parse --show-toplevel` from the current directory. If the result is not clearly the game repo, ask the user for the path. If the script answers `refused`, stop and report the reason. Isolated directories (listed in `~/.claude/master-local/isolated-dirs.txt` or `AM_ISOLATED_DIRS`) mean no data leaves them for a third-party service; the tool only copies local files, so it installs there and prints a `warning:` line on stderr. Pass that line on; for a parent folder that contains an isolated directory, say that the studio CLAUDE.md and settings also load in sessions there and confirm the target with the user.
2. **Check the plugin is on.** If this skill was reached by reading the file while `z2o-game-3d` is disabled, tell the user to run `/z2o-commands:toggle on z2o-game-3d` and then `/reload-plugins` (or restart), and stop here.
3. **Dry run.** Run:
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/studio_init.py" --target "<repo-root>"
   ```
   It prints `new`, `identical` and `existing and different` counts and the file list. Nothing is written.
4. **Approval package.** Show the user, in one message: the target path; the counts; every `conflict` path (these are skipped); the list of hook scripts that will start running in that repo after restart; the router choice below; the rollback command (step 8). Write one line `UYARI (geri dönüşsüz): <repo> içine N dosya ve proje hook'ları yazılacak` only as information; the files are recoverable with the rollback. Wait for an explicit yes.
5. **Router choice.** The z2o-os prompt router (`UserPromptSubmit` hook of `plugins/core/scripts/router.py`) exits immediately when `MASTER_ROUTER_OFF=1`. Ask whether to silence it in this repo so its suggestions do not compete with the studio skills. If yes, add `--router-off`: it creates `.claude/settings.local.json` (personal; gitignored when the template `.gitignore` was installed, otherwise add that line to the repo's `.gitignore`) with that `env` entry, only if the file does not exist; otherwise it prints the snippet to merge by hand. Both take effect after a session restart.
6. **Apply.**
   ```bash
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/studio_init.py" --target "<repo-root>" --apply --rigor minimal [--router-off]
   ```
   A new `project.yaml` gets `modes: rigor: minimal` appended. An existing one is left alone; then suggest `/game-settings modes.rigor=minimal`.
   Exit 1 means a write error part way through: the files written so far are already in the marker, so report the error and give the rollback command (step 8).
7. **Conflicts.** For each skipped file, show a short diff summary and leave the merge to the user. Common cases:
   - `CLAUDE.md` exists: suggest keeping theirs and adding a line `@CLAUDE.studio.md`, with the template content (from `${CLAUDE_PLUGIN_ROOT}/project-template/CLAUDE.md.tmpl`) saved as `CLAUDE.studio.md`, only after the user agrees.
   - `.claude/settings.json` exists: list the template's `hooks` and `permissions.deny` blocks for a manual merge. Do not merge them yourself: that file controls hooks and permissions.
   - `.gitignore` exists: list the template lines missing from it.
8. **Rollback command.** `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/studio_init.py" --target "<repo-root>" --rollback-cmd` prints a `trash ...` command covering only the files this tool created that are still unchanged. Give it to the user; do not run it unless asked.
9. **Next step.** Tell the user to restart Claude Code at the repository root (project hooks, deny rules and `CLAUDE.md` load at start), then run `/game-start`.

## Conflict notes

Names renamed in this plugin so they do not collide with installed ones:

| Upstream | Here | Collides with |
|---|---|---|
| `/start` | `/game-start` | the hq `/start` day-start ritual |
| `/help` | `/game-help` | built-in `/help` |
| `/code-review` | `/game-code-review` | bundled `/code-review` |
| `/onboard` | `/game-onboard` | the `onboard` skill (codebase onboarding) |
| `/design-system` | `/game-design-system` | the `design-system` skill (UI tokens) |
| `/settings` | `/game-settings` | built-in settings command |
| agent `release-manager` | `game-release-manager` | the `release-manager` skill |

Other interactions in a repo with the template installed:

- Upstream text still calls agents by bare name (`creative-director`). Plugin agents are registered as `z2o-game-3d:<name>`; use the scoped name in Agent calls.
- `validate-commit.sh` and `validate-push.sh` run next to the z2o-os risky-action gate and any enabled z2o-guards plugins. The two gamedev hooks only warn; the z2o-os gate and enabled z2o-guards plugins can block. Read both messages.
- The template's `statusLine` replaces the user status line inside that repo only.
- The template deny list (`rm -rf`, force push, `git reset --hard`) matches the user's own rules (`trash` for deletion).
- Directors (`creative-director`, `producer`, `technical-director`) run on `opus`; `modes.review_mode` `full` spawns them often. `minimal` rigor keeps review `solo`.
- `notify.sh` calls `powershell.exe` (Windows toast) and fails silently on macOS.

## Verification

- Rerun the dry run: every template file reports `identical` except `project.yaml` (rigor appended) and the marker.
- `bash .claude/hooks/yaml-helper.sh resolve_config --keys rigor` in the repo prints `rigor: minimal (project.yaml)`.
- After restart, the session-start banner of the studio hooks appears and `/game-help` lists the next step.

## Pitfalls

- Running the apply before the user saw the conflict list. Always dry-run first.
- Treating `existing and different` as an error: it is the no-overwrite rule working. A path marked `(symlink; not followed)` or `(not a directory; not followed)` is skipped the same way, so nothing is written outside the repository.
- Starting Claude Code in a subfolder such as `src/`: project hooks and deny rules then do not load.
- Expecting `--router-off` to act in the running session: settings `env` loads at session start.
