"""Candidate archive integrity regressions using tiny generated archives."""
import base64
import csv
import hashlib
import io
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
import warnings
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_distribution import REQUIRED_SOURCE, REQUIRED_WHEEL, METADATA, validate

STEM = "iot_fixturekit-0.1.0a6"
DIST = STEM + ".dist-info/"


def archives(directory, *, changed=False, record_bad=False, duplicate=False, extra=None):
    source = {name: b"synthetic" for name in REQUIRED_SOURCE}
    source.update({"src/" + name: b"module" for name in REQUIRED_WHEEL})
    wheel = {name: b"module" for name in REQUIRED_WHEEL}
    if changed:
        wheel["iot_fixturekit/core.py"] = b"other"
    wheel.update({DIST + name: b"synthetic" for name in METADATA if name != "RECORD"})
    record = io.StringIO(newline="")
    writer = csv.writer(record)
    for name, data in sorted(wheel.items()):
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        writer.writerow((name, "sha256=" + digest, len(data)))
    writer.writerow((DIST + "RECORD", "", ""))
    wheel[DIST + "RECORD"] = record.getvalue().encode()
    if record_bad:
        wheel["iot_fixturekit/core.py"] += b"changed after RECORD"
    with zipfile.ZipFile(directory / (STEM + "-py3-none-any.whl"), "w") as z:
        for name, data in wheel.items():
            z.writestr(name, data)
        if duplicate:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                z.writestr("iot_fixturekit/core.py", b"duplicate")
    with tarfile.open(directory / (STEM + ".tar.gz"), "w:gz") as t:
        folders = {STEM}
        for name in source:
            parts = (STEM + "/" + name).split("/")
            folders.update("/".join(parts[:i]) for i in range(1, len(parts)))
        for name in sorted(folders):
            item = tarfile.TarInfo(name)
            item.type = tarfile.DIRTYPE
            t.addfile(item)
        for name, data in sorted(source.items()):
            item = tarfile.TarInfo(STEM + "/" + name)
            item.size = len(data)
            t.addfile(item, io.BytesIO(data))
        if extra is not None:
            t.addfile(extra)


class DistributionTests(unittest.TestCase):
    def run_case(self, **options):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            archives(directory, **options)
            return validate(directory)

    def test_consistent_pair(self):
        self.assertEqual(self.run_case(), (len(REQUIRED_WHEEL), len(REQUIRED_SOURCE)))

    def test_record_integrity(self):
        with self.assertRaisesRegex(ValueError, "RECORD mismatch"):
            self.run_case(record_bad=True)

    def test_record_valid_but_source_mismatch(self):
        with self.assertRaisesRegex(ValueError, "contents disagree"):
            self.run_case(changed=True)

    def test_duplicate_wheel_member(self):
        with self.assertRaises(ValueError):
            self.run_case(duplicate=True)

    def test_invalid_source_members(self):
        for name in (STEM + "/README.md", STEM + "/../outside", "other/root", STEM + "/raw", STEM + "/private.private.json"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.run_case(extra=tarfile.TarInfo(name))

    def test_source_symlink(self):
        member = tarfile.TarInfo(STEM + "/link")
        member.type = tarfile.SYMTYPE
        member.linkname = "README.md"
        with self.assertRaises(ValueError):
            self.run_case(extra=member)
