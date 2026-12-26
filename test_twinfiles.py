import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from twinfiles import HEAD, find_duplicates, human, main


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "sub").mkdir()

    def write(self, name, data):
        (self.root / name).write_bytes(data)

    def names(self, **kw):
        return [(s, sorted(p.name for p in g)) for s, g in find_duplicates([self.root], **kw)]

    def test_groups(self):
        self.write("a", b"same")
        self.write("sub/b", b"same")
        self.write("c", b"diff")
        self.write("empty1", b"")
        self.write("empty2", b"")
        self.assertEqual(self.names(), [(4, ["a", "b"])])
        self.assertEqual(self.names(min_size=5), [])

    def test_same_beginning_different_end(self):
        self.write("a", b"x" * HEAD + b"1")
        self.write("b", b"x" * HEAD + b"2")
        self.write("c", b"x" * HEAD + b"1")
        self.assertEqual(self.names(), [(HEAD + 1, ["a", "c"])])

    @unittest.skipIf(os.name == "nt", "links need privileges on Windows")
    def test_links_are_not_duplicates(self):
        self.write("a", b"data")
        os.link(self.root / "a", self.root / "hard")
        os.symlink(self.root / "a", self.root / "soft")
        self.assertEqual(self.names(), [])

    def test_overlapping_folders(self):
        self.write("sub/a", b"data")
        self.assertEqual(find_duplicates([self.root, self.root / "sub"]), [])

    def test_json_and_sizes(self):
        self.write("a", b"same")
        self.write("b", b"same")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main([str(self.root), "--json"])
        self.assertEqual(json.loads(out.getvalue())[0]["size"], 4)
        self.assertEqual([human(5), human(1536)], ["5 B", "1.5 KB"])


if __name__ == "__main__":
    unittest.main()
