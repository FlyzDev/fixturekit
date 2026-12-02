"""Build a deterministic source-only scenario preview ZIP, never overwrite output."""
import argparse
import hashlib
from pathlib import Path
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = 'examples/scenario/'
SOURCES = {'README.md': SCENARIO + 'PORTABLE.md', 'LICENSE': 'LICENSE'}
SOURCES.update({name: name for name in (
    'examples/diff/compare.py', 'examples/replay/replay_contract.py',
    *(SCENARIO + name for name in (
        'offline_regression.py', 'scenario_contract.py', 'editor.py',
        'requirements-offline.txt', 'climate-recovery.json', 'climate-frozen.json',
        'climate-custom.json', 'climate-timed.json', 'switch-custom.json',
        'test_offline_regression.py', 'test_editor.py', 'test_editor_gui.py',
    )),
)})


def export(path):
    members = {}
    for name, relative in SOURCES.items():
        source = ROOT / relative
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 256 * 1024:
            raise ValueError('invalid preview source')
        data = source.read_bytes()
        if len(data) > 256 * 1024:
            raise ValueError('preview member exceeds limit')
        # All allowlisted members are UTF-8 text; canonicalize checkout line endings.
        data.decode("utf-8", errors="strict")
        members[name] = data.replace(b"\r\n", b"\n")
    with Path(path).open('xb') as handle, zipfile.ZipFile(handle, 'w') as archive:
        for name, data in sorted(members.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_STORED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    export(args.output)
    print(hashlib.sha256(args.output.read_bytes()).hexdigest() + '  ' + args.output.name)


if __name__ == '__main__':
    main()
