"""Synthetic build archive timestamp normalization contracts."""
import gzip
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from normalize_sdist import normalize


def archive(path, mtime, *, extra=None, uid=12, gid=34, owner=""):
    with gzip.GzipFile(filename=str(path), mode="wb", mtime=int(mtime)) as raw:
        with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as out:
            root = tarfile.TarInfo("demo")
            root.type = tarfile.DIRTYPE
            root.mtime = mtime
            root.mode = 0o755
            out.addfile(root)
            file = tarfile.TarInfo("demo/README.md")
            file.mtime = mtime
            file.mode = 0o644
            file.uid = uid
            file.gid = gid
            file.uname = file.gname = owner
            file.size = 4
            out.addfile(file, io.BytesIO(b"demo"))
            if extra is not None:
                out.addfile(extra)


class NormalizationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_identical_bytes_and_content_preserved(self):
        a, b, x, y = [self.root / name for name in ("a.gz", "b.gz", "x.gz", "y.gz")]
        archive(a, 123.5)
        archive(b, 456.25)
        normalize(a, x, 1000)
        normalize(b, y, 1000)
        self.assertEqual(x.read_bytes(), y.read_bytes())
        with tarfile.open(x) as t:
            file = t.getmember("demo/README.md")
            self.assertEqual((file.mtime, file.mode, file.uid, file.gid), (1000, 0o644, 12, 34))
            self.assertEqual(t.extractfile(file).read(), b"demo")
        self.assertTrue(a.exists() and b.exists())
        z = self.root / "z.gz"
        normalize(x, z, 1000)
        self.assertEqual(x.read_bytes(), z.read_bytes())

    def test_optional_canonical_ownership(self):
        a, b, x, y, z = [self.root / name for name in
                         ("a.gz", "b.gz", "x.gz", "y.gz", "z.gz")]
        archive(a, 100, uid=501, gid=20, owner="build-a")
        archive(b, 200, uid=1001, gid=1001, owner="build-b")
        normalize(a, x, 1000, canonical_owner=True)
        normalize(b, y, 1000, canonical_owner=True)
        self.assertEqual(x.read_bytes(), y.read_bytes())
        with tarfile.open(x) as t:
            for member in t:
                self.assertEqual((member.uid, member.gid, member.uname,
                                  member.gname), (0, 0, "", ""))
            file = t.getmember("demo/README.md")
            self.assertEqual(file.mode, 0o644)
            self.assertEqual(t.extractfile(file).read(), b"demo")
        normalize(x, z, 1000, canonical_owner=True)
        self.assertEqual(x.read_bytes(), z.read_bytes())

    def test_existing_destination_not_overwritten(self):
        a, b = self.root / "a.gz", self.root / "b.gz"
        archive(a, 100)
        b.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            normalize(a, b, 1000)
        self.assertEqual(b.read_bytes(), b"keep")

    def test_unsupported_members_rejected_before_output(self):
        for name, kind in (("demo/../outside", tarfile.REGTYPE),
                           ("demo/README.md", tarfile.REGTYPE),
                           ("demo/link", tarfile.SYMTYPE),
                           ("other/file", tarfile.REGTYPE)):
            with self.subTest(name=name, kind=kind):
                a, b = self.root / "a.gz", self.root / "b.gz"
                member = tarfile.TarInfo(name)
                member.type = kind
                archive(a, 100, extra=member)
                with self.assertRaises(ValueError):
                    normalize(a, b, 1000)
                self.assertFalse(b.exists())

    def test_invalid_epoch_rejected(self):
        for epoch in (-1, True, 2**32):
            with self.assertRaises(ValueError):
                normalize(self.root / "missing", self.root / "out", epoch)
