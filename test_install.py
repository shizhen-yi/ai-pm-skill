import sys
import subprocess
import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import patch

from tools import install as installer

ROOT = Path(__file__).parent
TOOL = ROOT / "tools" / "install.py"


def run(*args, expect=0):
    result = subprocess.run([sys.executable, "-B", str(TOOL), *map(str, args)],
                            text=True, capture_output=True, cwd=ROOT)
    if result.returncode != expect:
        raise AssertionError((result.returncode, result.stdout, result.stderr))
    return result


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=ROOT.parent)
        self.root = Path(self.tmp.name)
        self.project = self.root / "project"
        self.project.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_install_repeat_status_and_preserve_user_file(self):
        run("install", self.project)
        dest = self.project / ".agents/skills/ai-pm"
        (dest / "user-note.txt").write_text("keep\n", encoding="utf-8")
        self.assertIn("installed:", run("status", self.project).stdout)
        self.assertIn("already installed", run("install", self.project).stdout)
        run("uninstall", self.project)
        self.assertEqual((dest / "user-note.txt").read_text(), "keep\n")
        self.assertFalse((dest / "SKILL.md").exists())

    def test_current_pack_is_the_only_source_and_pack_entry_still_works(self):
        exported = self.root / "export"
        packed = subprocess.run([sys.executable, "-B", "pm.py", "pack", str(exported), "--group", "M4"],
                                cwd=ROOT, text=True, capture_output=True)
        self.assertEqual(packed.returncode, 0, packed.stderr)
        self.assertTrue((exported / "ai-pm" / "SKILL.md").is_file())
        rejected = run("install", exported / "ai-pm", self.project, expect=2)
        self.assertIn("unrecognized arguments", rejected.stderr)
        run("install", self.project)

    def test_existing_without_manifest_and_modified_file_stop(self):
        dest = self.project / ".agents/skills/ai-pm"
        dest.mkdir(parents=True)
        (dest / "user-file.txt").write_text("do not overwrite\n", encoding="utf-8")
        run("install", self.project, expect=1)
        self.assertEqual((dest / "user-file.txt").read_text(), "do not overwrite\n")
        (dest / "user-file.txt").unlink()
        dest.rmdir()
        run("install", self.project)
        (dest / "SKILL.md").write_text("changed\n", encoding="utf-8")
        run("uninstall", self.project, expect=1)
        self.assertTrue(dest.exists())

    def test_empty_destination_is_preserved(self):
        dest = self.project / ".agents/skills/ai-pm"
        dest.mkdir(parents=True)
        run("install", self.project, expect=1)
        self.assertEqual(list(dest.iterdir()), [])

    def test_unsafe_manifest_leaves_every_file_in_place(self):
        run("install", self.project)
        dest = self.project / ".agents/skills/ai-pm"
        path = dest / ".ai-pm-install.json"
        original = json.loads(path.read_bytes())
        outside = self.project / "outside"
        outside.mkdir()
        for replacement in (
            {"created_dirs": ["outside"]},
            {"created_dirs": [".agents", ".agents"]},
            {"created_dirs": [None]},
            {"files": dict(original["files"], **{"SKILL.md": "0" * 64})},
            {"runtime_sha256": "0" * 64},
            {"current": "M3"},
        ):
            with self.subTest(replacement=replacement):
                path.write_text(json.dumps({**original, **replacement}), encoding="utf-8")
                run("uninstall", self.project, expect=1)
                self.assertTrue(outside.is_dir())
                self.assertTrue((dest / "SKILL.md").is_file())
                self.assertEqual(len([p for p in dest.rglob("*") if p.is_file()]), 11)

    def test_project_and_intermediate_symlinks_stop(self):
        project_link = self.root / "project-link"
        project_link.symlink_to(self.project, target_is_directory=True)
        run("install", project_link, expect=1)

        other = self.root / "other"
        other.mkdir()
        agents_target = other / ".agents"
        agents_target.symlink_to(self.root, target_is_directory=True)
        run("install", other, expect=1)

        agents_target.unlink()
        agents_target.mkdir()
        skills_target = agents_target / "skills"
        skills_target.symlink_to(self.root, target_is_directory=True)
        run("install", other, expect=1)

    def test_macos_tmp_prefix_install_status_uninstall(self):
        # On macOS /tmp is /private/tmp.  The installer may translate only
        # that exact system prefix, while the user-owned project stays checked
        # component by component.
        if sys.platform != "darwin":
            self.skipTest("macOS system-prefix alias test")
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            project = Path(temp) / "project"
            project.mkdir()
            run("install", project)
            self.assertIn("installed:", run("status", project).stdout)
            run("uninstall", project)
            self.assertFalse((project / ".agents").exists())

    def test_normal_parent_component_is_allowed(self):
        sibling = self.project / ".." / "project"
        self.assertIn("not installed:", run("status", sibling).stdout)

    def test_parent_component_cannot_cross_a_symlink(self):
        link = self.root / "link"
        link.symlink_to(self.project, target_is_directory=True)
        disguised = link / ".." / "project"
        self.assertTrue(disguised.samefile(self.project))
        self.assertIn("symlink", run("status", disguised, expect=1).stderr)

    def test_parent_component_cannot_cross_system_alias(self):
        if sys.platform != "darwin":
            self.skipTest("macOS system-prefix alias test")
        run("status", "/tmp/../private", expect=1)
        with tempfile.TemporaryDirectory(dir="/tmp") as temp:
            (Path(temp) / "foo").mkdir()
            (Path(temp) / "bar").mkdir()
            self.assertIn("not installed:", run("status", Path(temp) / "foo" / ".." / "bar").stdout)

    def test_non_exact_system_link_target_is_not_allowed(self):
        # A system-looking prefix with an unexpected target must remain a
        # symlink rejection, never become a broad resolve-based allowlist.
        with patch.object(installer.sys, "platform", "darwin"), \
             patch.object(Path, "is_symlink", return_value=True), \
             patch.object(installer.os, "readlink", return_value="private/not-tmp"):
            path = Path("/tmp/project")
            self.assertEqual(installer.normalize_system_prefix(path), path)
            with self.assertRaises(SystemExit):
                installer.check_path_segments(path)

    def test_non_darwin_does_not_translate_system_prefix(self):
        with patch.object(installer.sys, "platform", "linux"):
            path = Path("/tmp/project")
            self.assertEqual(installer.normalize_system_prefix(path), path)
            sibling = self.project / ".." / "project"
            self.assertTrue(installer.absolute_project(sibling).samefile(self.project))

    def test_installed_file_symlink_is_rejected_and_not_followed(self):
        run("install", self.project)
        dest = self.project / ".agents/skills/ai-pm"
        original = dest / "SKILL.md"
        outside = self.root / "outside.txt"
        outside.write_text("do not touch\n", encoding="utf-8")
        original.unlink()
        original.symlink_to(outside)
        run("status", self.project, expect=1)
        self.assertEqual(outside.read_text(encoding="utf-8"), "do not touch\n")

    def test_nested_symlink_is_detected_on_uninstall(self):
        run("install", self.project)
        dest = self.project / ".agents/skills/ai-pm"
        references = dest / "references"
        outside = self.root / "outside"
        outside.mkdir()
        for path in references.rglob("*"):
            if path.is_file():
                path.unlink()
        references.rmdir()
        references.symlink_to(outside, target_is_directory=True)
        run("status", self.project, expect=1)
        run("uninstall", self.project, expect=1)

    def test_manifest_cannot_expand_paths_or_replace_hashes(self):
        run("install", self.project)
        manifest_path = self.project / ".agents/skills/ai-pm/.ai-pm-install.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["files"]["../../outside"] = "0" * 64
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        run("status", self.project, expect=1)


if __name__ == "__main__":
    unittest.main()
