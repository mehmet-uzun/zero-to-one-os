#!/usr/bin/env python3
"""Tests for release_tool.py against throwaway git repositories (standard library + git).

Run: python3 -m unittest discover -s <skill-dir>/scripts -p 'test_*.py' -v
"""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).with_name("release_tool.py")
SPEC = importlib.util.spec_from_file_location("release_tool", MODULE_PATH)
rt = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(rt)

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Dev One",
    "GIT_AUTHOR_EMAIL": "dev.one@example.com",
    "GIT_COMMITTER_NAME": "Dev One",
    "GIT_COMMITTER_EMAIL": "dev.one@example.com",
}


def run_tool(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = rt.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class GitRepoCase(unittest.TestCase):
    def setUp(self):
        self._old_env = {k: os.environ.get(k) for k in GIT_ENV}
        os.environ.update(GIT_ENV)
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name)
        self._old_cwd = os.getcwd()
        os.chdir(self.repo)
        self.git("init", "-q")
        self.git("checkout", "-q", "-b", "main")
        self.git("config", "commit.gpgsign", "false")
        self.git("config", "tag.gpgsign", "false")
        self.git("remote", "add", "origin", "https://user:secret@github.com/acme/app.git")
        self.counter = 0

    def tearDown(self):
        os.chdir(self._old_cwd)
        self._tmp.cleanup()
        for key, value in self._old_env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def git(self, *args, env=None):
        full_env = dict(os.environ)
        full_env.update(env or {})
        return subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True, text=True, env=full_env).stdout

    def commit(self, message, path=None, content=None, author_email=None):
        self.counter += 1
        target = self.repo / (path or f"file{self.counter}.txt")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content if content is not None else f"change {self.counter}\n")
        self.git("add", str(target.relative_to(self.repo)))
        env = {"GIT_AUTHOR_EMAIL": author_email, "GIT_AUTHOR_NAME": "Dev Two"} if author_email else None
        self.git("commit", "-q", "-m", message, env=env)
        return self.git("rev-parse", "HEAD").strip()


class RangeAndNextTest(GitRepoCase):
    def test_first_release_then_tagged_range(self):
        self.commit("feat: initial api")
        info = rt.resolve_range()
        self.assertTrue(info["from_is_root"])
        self.assertEqual(info["commit_count"], 1)
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0")
        self.commit("fix(api): handle empty body")
        info = rt.resolve_range()
        self.assertEqual(info["from"], "v1.0.0")
        self.assertEqual(info["commit_count"], 1)
        # Regenerating notes for an existing tag looks behind it.
        self.git("tag", "-a", "v1.0.1", "-m", "v1.0.1")
        self.assertEqual(rt.resolve_range(to_ref="v1.0.1")["from"], "v1.0.0")

        code, out, _ = run_tool("next")
        self.assertEqual(code, 0)
        self.assertFalse(json.loads(out)["release_needed"])  # HEAD is already tagged

    def test_bump_levels(self):
        self.commit("chore: init")
        self.git("tag", "-a", "v1.2.3", "-m", "v1.2.3")
        self.commit("docs: readme")
        self.assertEqual(json.loads(run_tool("next")[1])["bump"], "none")
        self.commit("fix: crash on start")
        self.assertEqual(json.loads(run_tool("next")[1])["next"], "1.2.4")
        self.commit("feat(ui): dark mode")
        self.assertEqual(json.loads(run_tool("next")[1])["next"], "1.3.0")
        self.commit("refactor(api): rename field\n\nBREAKING CHANGE: `id` is now `userId`.")
        result = json.loads(run_tool("next")[1])
        self.assertEqual((result["bump"], result["next"], result["tag"]), ("major", "2.0.0", "v2.0.0"))
        self.assertEqual(json.loads(run_tool("next", "--prerelease", "rc")[1])["next"], "2.0.0-rc.1")


    def test_explicit_from_tag_sets_current_version(self):
        self.commit("chore: init")
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0")
        self.commit("feat: search")
        self.git("tag", "-a", "v1.1.0", "-m", "v1.1.0")
        self.commit("fix: crash")
        info = rt.resolve_range(from_ref="v1.0.0")
        self.assertEqual((info["from"], info["last_tag"], info["commit_count"]), ("v1.0.0", "v1.0.0", 2))
        result = json.loads(run_tool("next", "--from", "v1.0.0")[1])
        self.assertEqual((result["current"], result["next"]), ("1.0.0", "1.1.0"))

    def test_stable_range_can_skip_prerelease_tags(self):
        self.commit("chore: init")
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0")
        self.commit("feat: export")
        self.git("tag", "-a", "v1.1.0-rc.1", "-m", "v1.1.0-rc.1")
        self.commit("fix: export encoding")
        default = json.loads(run_tool("next")[1])
        self.assertEqual((default["range"], default["next"]), ("v1.1.0-rc.1..HEAD", "1.1.0"))
        stable = json.loads(run_tool("next", "--tag-exclude", "*-*")[1])
        self.assertEqual((stable["range"], stable["current"], stable["next"]), ("v1.0.0..HEAD", "1.0.0", "1.1.0"))
        out = run_tool("notes", "--version", "1.1.0", "--tag-exclude", "*-*")[1]
        self.assertIn("- export", out)
        self.assertIn("- export encoding", out)
        # Promoting the tested pre-release: notes end at its source commit.
        promoted = run_tool("notes", "--to", "v1.1.0-rc.1", "--tag-exclude", "*-*", "--version", "1.1.0")[1]
        self.assertIn("- export (", promoted)
        self.assertNotIn("export encoding", promoted)


class VersionArithmeticTest(unittest.TestCase):
    def test_prerelease_and_zero_major(self):
        v = rt.Version.parse
        self.assertEqual(str(rt.next_version(v("0.4.1"), "major", major_version_zero=True)), "0.5.0")
        self.assertEqual(str(rt.next_version(v("0.4.1"), "major")), "1.0.0")
        self.assertEqual(str(rt.next_version(v("2.0.0-rc.1"), "patch", "rc")), "2.0.0-rc.2")
        self.assertEqual(str(rt.next_version(v("2.0.0-beta.3"), "patch", "rc")), "2.0.0-rc.1")
        self.assertEqual(str(rt.next_version(v("2.0.0-rc.2"), "minor")), "2.0.0")
        with self.assertRaises(rt.CLIError):
            rt.next_version(v("2.0.0-rc.1"), "patch", "alpha")
        with self.assertRaises(rt.CLIError):
            v("1.2")

    def test_repo_url_normalization_drops_credentials(self):
        self.assertEqual(rt.normalize_repo_url("git@github.com:acme/app.git"), "https://github.com/acme/app")
        self.assertEqual(rt.normalize_repo_url("https://user:secret@github.com/acme/app.git"), "https://github.com/acme/app")
        self.assertEqual(rt.normalize_repo_url("ssh://git@gitlab.example.com:2222/grp/app.git"), "https://gitlab.example.com/grp/app")
        self.assertEqual(
            rt.compare_link("https://gitlab.example.com/grp/app", "v1.0.0", "v1.1.0"),
            "https://gitlab.example.com/grp/app/-/compare/v1.0.0...v1.1.0",
        )


class NotesTest(GitRepoCase):
    def build_history(self):
        self.commit("chore: init")
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0")
        self.commit("feat(auth): add OAuth login (#12)")
        self.commit("fix(auth): token refresh race (#12)")
        self.commit("fix(auth): another fix in same PR (#12)")
        self.commit("feat: experimental export")
        self.commit('Revert "feat: experimental export"')
        self.commit("perf(db): batch inserts")
        self.commit("security: bump parser to patched release")
        self.commit("feat(api)!: drop v1 endpoints\n\nBREAKING CHANGE: call /v2/users instead of /v1/users.")
        self.commit("ci: cache dependencies")
        self.commit("tidy things up")
        # A merged PR from a fork author with a noreply address.
        self.git("checkout", "-q", "-b", "dev-two/search")
        self.commit("feat(search): fuzzy matching", author_email="1234+dev-two@users.noreply.github.com")
        self.git("checkout", "-q", "main")
        self.git("merge", "-q", "--no-ff", "dev-two/search", "-m", "Merge pull request #20 from dev-two/search")

    def test_markdown_sections_and_grouping(self):
        self.build_history()
        code, out, err = run_tool("notes", "--version", "1.1.0", "--date", "2026-10-01", "--repo-url", "auto", "--contributors")
        self.assertEqual(code, 0, err)
        self.assertTrue(out.startswith("## [1.1.0] - 2026-10-01"))
        # Breaking first, with the migration note from the footer.
        self.assertLess(out.index("### Breaking changes"), out.index("### Security"))
        self.assertIn("call /v2/users instead of /v1/users", out)
        # Revert pair cancelled, internal and unconventional commits hidden.
        self.assertNotIn("experimental export", out)
        self.assertNotIn("cache dependencies", out)
        self.assertNotIn("tidy things up", out)
        self.assertIn("non-conventional", err)
        # Two fixes from PR #12 collapse into one bullet; merge-commit PR mapping works.
        self.assertEqual(out.count("(#12)"), 2)  # one Added + one Fixed bullet
        self.assertIn("**search**: fuzzy matching (#20)", out)
        # Contributors: usernames or names, never e-mail addresses.
        self.assertIn("@dev-two", out)
        self.assertIn("Dev One", out)
        self.assertNotIn("@example.com", out)
        self.assertNotIn("noreply", out)
        # Compare link without credentials.
        self.assertIn("[1.1.0]: https://github.com/acme/app/compare/v1.0.0...v1.1.0", out)
        self.assertNotIn("secret", out)

    def test_revert_of_revert_keeps_original(self):
        self.commit("chore: init")
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0")
        self.commit("feat: shiny thing")
        self.commit('Revert "feat: shiny thing"')
        self.commit('Revert "Revert "feat: shiny thing""')
        out = run_tool("notes", "--version", "1.1.0")[1]
        self.assertIn("- shiny thing", out)
        self.assertNotIn("Revert", out)

    def test_write_is_idempotent_and_keeps_unreleased(self):
        self.build_history()
        changelog = self.repo / "CHANGELOG.md"
        changelog.write_text(
            "# Changelog\n\n## [Unreleased]\n\n- hand-written note\n\n## [1.0.0] - 2026-01-01\n\n### Added\n- first\n\n"
            "[1.0.0]: https://github.com/acme/app/releases/tag/v1.0.0\n"
        )
        code, _, err = run_tool("notes", "--version", "1.1.0", "--date", "2026-10-01", "--repo-url", "auto", "--write", "CHANGELOG.md")
        self.assertEqual(code, 0, err)
        text = changelog.read_text()
        self.assertLess(text.index("## [Unreleased]"), text.index("- hand-written note"))
        self.assertLess(text.index("- hand-written note"), text.index("## [1.1.0]"))
        self.assertLess(text.index("## [1.1.0]"), text.index("## [1.0.0]"))
        self.assertLess(text.index("[1.1.0]: "), text.index("[1.0.0]: "))
        before = text
        code, _, err = run_tool("notes", "--version", "1.1.0", "--write", "CHANGELOG.md")
        self.assertEqual(code, 3)
        self.assertIn("already has a section", err)
        self.assertEqual(changelog.read_text(), before)
        code, _, _ = run_tool("notes", "--version", "1.1.0", "--date", "2026-10-02", "--write", "CHANGELOG.md", "--replace")
        self.assertEqual(code, 0)
        text = changelog.read_text()
        self.assertEqual(text.count("## [1.1.0]"), 1)
        self.assertIn("## [1.1.0] - 2026-10-02", text)
        self.assertIn("## [1.0.0] - 2026-01-01", text)

    def test_new_changelog_and_empty_range(self):
        self.commit("chore: init")
        self.git("tag", "-a", "v1.0.0", "-m", "v1.0.0")
        code, _, err = run_tool("notes", "--version", "1.0.1")
        self.assertEqual(code, 2)
        self.assertIn("no conventional commits", err)
        self.commit("fix: typo in output")
        code, _, _ = run_tool("notes", "--version", "1.0.1", "--date", "2026-10-01", "--write", "docs/CHANGELOG.md")
        self.assertEqual(code, 0)
        text = (self.repo / "docs" / "CHANGELOG.md").read_text()
        self.assertTrue(text.startswith("# Changelog"))
        self.assertIn("### Fixed\n- typo in output", text)

    def test_json_output(self):
        self.build_history()
        data = json.loads(run_tool("notes", "--version", "1.1.0", "--format", "json", "--include-internal")[1])
        self.assertEqual(data["bump"], "major")
        self.assertIn("Internal", data["sections"])
        self.assertEqual(data["unparsed"], ["tidy things up"])


class LintAndRefsTest(GitRepoCase):
    def test_lint_strict(self):
        self.commit("feat: good one")
        self.commit("bad message")
        self.commit('Revert "feat: good one"')
        code, out, _ = run_tool("lint", "--strict")
        self.assertEqual(code, 1)
        self.assertIn("invalid: bad message", out)
        self.assertNotIn('invalid: Revert', out)
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
            handle.write("abc1234 fix: ok\nfixup! fix: ok\n")
        try:
            report = json.loads(run_tool("lint", "--input", handle.name, "--format", "json")[1])
        finally:
            os.unlink(handle.name)
        self.assertEqual(report["invalid"], 1)

    def test_refs_verify(self):
        self.commit("chore: init", "package.json", '{"name": "app", "version": "1.2.3"}\n')
        self.commit("chore: plugin", "plugin/plugin.json", '{"version": "1.2.3", "dep": "11.2.3", "pre": "1.2.3-rc.1"}\n')
        self.commit("docs: changelog", "CHANGELOG.md", "## [1.2.3]\n")
        hits = json.loads(run_tool("refs", "--version", "1.2.3")[1])["hits"]
        self.assertEqual(sorted({h["file"] for h in hits}), ["CHANGELOG.md", "package.json", "plugin/plugin.json"])
        self.assertTrue(all("11.2.3" not in h["text"] or "1.2.3\"" in h["text"] for h in hits))
        (self.repo / "package.json").write_text('{"name": "app", "version": "1.3.0"}\n')
        code, out, _ = run_tool("refs", "--version", "1.3.0", "--old", "1.2.3", "--verify")
        self.assertEqual(code, 1)
        self.assertEqual([h["file"] for h in json.loads(out)["old_remaining"]], ["plugin/plugin.json"])
        (self.repo / "plugin" / "plugin.json").write_text('{"version": "1.3.0", "dep": "11.2.3", "pre": "1.2.3-rc.1"}\n')
        code, out, _ = run_tool("refs", "--version", "1.3.0", "--old", "1.2.3", "--verify")
        self.assertEqual(code, 0, out)
        self.assertEqual(json.loads(out)["new_in_manifests"], ["package.json", "plugin/plugin.json"])


if __name__ == "__main__":
    unittest.main()
