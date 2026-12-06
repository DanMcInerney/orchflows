"""Copilot live-reference stub behavior, using disposable homes and skills roots only."""

import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import copilot_integration as copilot
import host_integration as hosts


def write_skill(root: Path, name: str, description: str, *, invocation: str | None = None) -> None:
    lines = ["---", f"name: {name}", f"description: {description}"]
    if invocation is not None:
        lines.append(f"disable-model-invocation: {invocation}")
    lines += ["---", "", "Real instructions with a [relative link](../../guidance/code.md).", ""]
    path = root / "skills" / name / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def snapshot(root: Path) -> dict[str, tuple[bytes, int]]:
    return {str(path.relative_to(root)): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in root.rglob("*") if path.is_file()}


class CopilotIntegrationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="orchflows-copilot-tests-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        environment = patch.dict(os.environ, {
            "HOME": str(self.root), "USERPROFILE": str(self.root), "COPILOT_HOME": "",
            "APPDATA": str(self.root / "AppData/Roaming"), "LOCALAPPDATA": str(self.root / "AppData/Local"),
            "ProgramFiles": str(self.root / "Program Files")})
        environment.start()
        self.addCleanup(environment.stop)
        self.home = self.root / "orchflows home"
        self.source = self.home / ".local/packages/orchflows"
        self.skills = self.root / ".copilot/skills"
        write_skill(self.source, "orch-work", "Delegate a result.", invocation="false")
        write_skill(self.source, "orch-review", "Review a result.")
        self.package = {"name": "orchflows", "package_root": str(self.source)}
        self.detected = {"copilot": {"status": "available", "version": None, "executable": "copilot"}}

    def integrate(self, packages=None, *, install=True, requested=("orchflows",)):
        return hosts.integrate(self.home, packages or [self.package], self.detected,
                               install=install, requested=requested)["copilot"]

    def install(self):
        result = self.integrate()
        self.assertEqual(result["status"], "ready", result)
        return result

    def library(self, name: str, skill: str):
        root = self.home / "libraries" / name
        write_skill(root, skill, f"Library skill {skill}.")
        return {"name": name, "package_root": str(root)}

    def test_discovery_finds_vscode_shim_without_launching(self):
        self.assertIn("copilot", hosts.select_hosts(None))
        shim = self.root / "AppData/Local/Programs/Microsoft VS Code/bin/copilot-shim/copilot.exe"
        shim.parent.mkdir(parents=True)
        shim.write_bytes(b"exits 127 without the standalone CLI")
        with patch.object(hosts.shutil, "which", return_value=None), patch.object(hosts, "_run") as run:
            result = hosts.detect(["copilot"])
        run.assert_not_called()
        if os.name != "nt":
            self.assertEqual(result["copilot"]["status"], "not_detected")
            return
        self.assertEqual(result["copilot"]["status"], "available")
        self.assertIsNone(result["copilot"]["version"])
        self.assertEqual(result["copilot"]["executable"], str(shim))

    def test_install_writes_live_reference_stubs_with_copied_frontmatter(self):
        result = self.install()
        self.assertIn("manual-only", result["warnings"][0])
        self.assertIn("start a new session", result["packages"]["orchflows"]["message"])
        source = (self.source / "skills/orch-work/SKILL.md").resolve()
        stub = (self.skills / "orch-work/SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(stub.startswith(
            "---\nname: orch-work\ndescription: Delegate a result.\ndisable-model-invocation: false\n---\n"), stub)
        self.assertIn(f"<!-- orchflows stub; home: {self.home.resolve()}; source: {source} -->", stub)
        self.assertIn(f"Read {source} and follow it", stub)
        self.assertIn("do not edit", stub)
        review = (self.skills / "orch-review/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("disable-model-invocation", review)

    def test_documented_copilot_home_override_relocates_the_skills_root(self):
        configured = self.root / "relocated copilot"
        with patch.dict(os.environ, {"COPILOT_HOME": str(configured)}):
            self.install()
        self.assertTrue((configured / "skills/orch-work/SKILL.md").is_file())
        self.assertFalse(self.skills.exists())

    def test_repeat_and_doctor_are_read_only_when_current(self):
        self.install()
        before = snapshot(self.skills)
        for install in (True, False):
            result = self.integrate(install=install)
            self.assertEqual(result["status"], "ready", result)
            self.assertEqual(result["packages"]["orchflows"]["message"], "Already installed")
        self.assertEqual(before, snapshot(self.skills))

    def test_refresh_updates_stale_stubs_and_removes_stubs_for_removed_skills(self):
        self.install()
        write_skill(self.source, "orch-work", "Updated description.", invocation="true")
        shutil.rmtree(self.source / "skills/orch-review")
        result = self.integrate()
        self.assertEqual(result["status"], "updated", result)
        stub = (self.skills / "orch-work/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("description: Updated description.", stub)
        self.assertIn("disable-model-invocation: true", stub)
        self.assertFalse((self.skills / "orch-review").exists())

    def test_doctor_reports_absent_and_stale_without_writing(self):
        result = self.integrate(install=False)
        self.assertEqual(result["status"], "needs_action")
        self.assertIn("rerun setup", result["packages"]["orchflows"]["message"])
        self.assertFalse(self.skills.exists())
        self.install()
        write_skill(self.source, "orch-work", "Updated description.")
        before = snapshot(self.skills)
        self.assertEqual(self.integrate(install=False)["status"], "needs_action")
        self.assertEqual(before, snapshot(self.skills))

    def test_foreign_and_other_home_skill_directories_are_preserved(self):
        foreign = self.skills / "orch-work/SKILL.md"
        foreign.parent.mkdir(parents=True)
        foreign.write_text("---\nname: orch-work\ndescription: Mine.\n---\nPersonal skill.\n", encoding="utf-8")
        for text in (foreign.read_text(encoding="utf-8"),
                     f"---\nname: orch-work\ndescription: Mine.\n---\n"
                     f"<!-- orchflows stub; home: {self.root / 'another home'}; source: {self.source} -->\n"):
            foreign.write_text(text, encoding="utf-8", newline="\n")
            result = self.integrate()
            self.assertEqual(result["status"], "needs_action", result)
            self.assertIn("not managed by this home", result["packages"]["orchflows"]["message"])
            self.assertEqual(foreign.read_text(encoding="utf-8"), text)

    def test_collision_between_selected_packages_installs_nothing(self):
        library = self.library("demo", "orch-work")
        result = self.integrate([self.package, library], requested=("orchflows", "demo"))
        self.assertEqual(result["status"], "needs_action")
        for name in ("orchflows", "demo"):
            self.assertIn("orch-work", result["packages"][name]["message"])
        self.assertEqual([path for path in self.skills.iterdir()] if self.skills.exists() else [], [])

    def test_installed_library_stubs_refresh_without_installing_unrequested_ones(self):
        library = self.library("demo", "demo-skill")
        absent = self.library("optional", "optional-skill")
        result = self.integrate([self.package, library, absent], requested=("orchflows", "demo"))
        self.assertEqual(result["status"], "ready", result)
        self.assertEqual(set(result["packages"]), {"orchflows", "demo"})
        write_skill(self.home / "libraries/demo", "demo-skill", "Edited library skill.")
        result = self.integrate([self.package, library, absent])
        self.assertEqual(set(result["packages"]), {"orchflows", "demo"})
        self.assertEqual(result["packages"]["demo"]["status"], "updated")
        self.assertIn("Edited library skill.", (self.skills / "demo-skill/SKILL.md").read_text(encoding="utf-8"))
        self.assertFalse((self.skills / "optional-skill").exists())

    def test_stub_directory_with_files_added_outside_setup_is_preserved(self):
        self.install()
        extra = self.skills / "orch-work/notes.md"
        extra.write_text("Personal notes.\n", encoding="utf-8")
        write_skill(self.source, "orch-work", "Updated description.")
        before = snapshot(self.skills)
        result = self.integrate()
        self.assertEqual(result["status"], "needs_action")
        self.assertIn("outside setup", result["packages"]["orchflows"]["message"])
        self.assertEqual(before, snapshot(self.skills))

    def test_multiline_frontmatter_is_rejected_instead_of_copied_corrupted(self):
        (self.source / "skills/orch-work/SKILL.md").write_text(
            "---\nname: orch-work\ndescription: >\n  Folded description.\n---\nBody.\n", encoding="utf-8")
        result = self.integrate()
        self.assertEqual(result["packages"]["orchflows"]["status"], "failed")
        self.assertIn("single-line", result["packages"]["orchflows"]["message"])
        self.assertFalse(self.skills.exists())


if __name__ == "__main__":
    unittest.main()
