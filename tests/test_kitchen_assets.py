import json
from pathlib import Path
import stat
import tempfile
import unittest
import zipfile

from wmd.core import digest
from wmd.kitchen_assets import extract_archive, tree_index, verify_prepared


class KitchenAssets(unittest.TestCase):
    def test_traversal_symlinks_and_wrong_roots_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            for i, name in enumerate(["../escape", "/absolute", "other/file", "textures/../../escape", "textures/link"]):
                archive = root / f"bad{i}.zip"
                with zipfile.ZipFile(archive, "w") as z:
                    info = zipfile.ZipInfo(name)
                    if name.endswith("link"):
                        info.external_attr = (stat.S_IFLNK | 0o777) << 16
                    z.writestr(info, b"target")
                with self.assertRaises(ValueError):
                    extract_archive(archive, root / "out", "textures")
            self.assertFalse((root / "escape").exists())

    def test_metadata_skipped_and_source_overlays_recorded(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); out = root / "out"
            (out / "textures").mkdir(parents=True)
            (out / "textures/x").write_text("old")
            archive = root / "valid.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("textures/x", "new")
                z.writestr("__MACOSX/._x", "metadata")
            result = extract_archive(archive, out, "textures")
            self.assertEqual((out / "textures/x").read_text(), "new")
            self.assertEqual(result["overwritten_source_paths"], ["textures/x"])
            self.assertEqual(result["metadata_members_skipped"], 1)

    def test_prepared_tree_detects_mutation_and_extra_files(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d); assets = root / "assets"; assets.mkdir()
            (assets / "x").write_text("original")
            lock = {"schema": "fixture"}; index = tree_index(assets)
            (root / "index.json").write_text(json.dumps(index))
            (root / "manifest.json").write_text(json.dumps({"lock_digest": digest(lock), "tree_digest": digest(index)}))
            verify_prepared(root, lock)
            (assets / "x").write_text("corrupt")
            with self.assertRaises(ValueError): verify_prepared(root, lock)
            (assets / "x").write_text("original"); (assets / "extra").write_text("extra")
            with self.assertRaises(ValueError): verify_prepared(root, lock)
