"""Normalize timestamps and optionally ownership in trusted FixtureKit build output.

Not a general archive sanitizer or a tool for untrusted downloads.
Never extracts files or overwrites input/output.
"""
import argparse
import copy
import gzip
from pathlib import Path
import sys
import tarfile

MAX_BYTES = 16 * 1024 * 1024
MAX_MEMBERS = 2048


def normalize(source, destination, epoch, *, canonical_owner=False):
    source, destination = Path(source), Path(destination)
    if type(epoch) is not int or not 0 <= epoch <= 0xFFFFFFFF:
        raise ValueError("invalid epoch")
    if source.stat().st_size > MAX_BYTES:
        raise ValueError("archive size limit")
    # Only trusted build output: tarfile itself is not a resource sandbox.
    with tarfile.open(source, "r:gz") as archive:
        if archive.pax_headers:
            raise ValueError("unsupported global archive metadata")
        members = []
        seen = set()
        total = 0
        root = None
        for member in archive:
            parts = member.name.split("/")
            if (len(members) >= MAX_MEMBERS or member.name in seen
                    or any(part in ("", ".", "..") for part in parts)
                    or "\\" in member.name or ":" in member.name
                    or member.type not in (tarfile.REGTYPE, tarfile.DIRTYPE)
                    or set(member.pax_headers) - {"mtime"}
                    or member.size < 0 or (member.isdir() and member.size != 0)):
                raise ValueError("unsupported archive member")
            if root is None:
                root = parts[0]
                if len(parts) != 1 or not member.isdir():
                    raise ValueError("missing archive root")
            if parts[0] != root:
                raise ValueError("multiple archive roots")
            total += member.size
            if total > MAX_BYTES:
                raise ValueError("archive payload limit")
            seen.add(member.name)
            members.append(member)
        if not members:
            raise ValueError("empty archive")
        # Preserve names, content, order and modes. Ownership is optional.
        # Exclusive output creation; no filesystem extraction.
        created = False
        try:
            with destination.open("xb") as raw:
                created = True
                with gzip.GzipFile(filename="", mode="wb", fileobj=raw,
                                   compresslevel=9, mtime=epoch) as compressed:
                    with tarfile.open(fileobj=compressed, mode="w",
                                      format=tarfile.PAX_FORMAT) as output:
                        for member in members:
                            normalized = copy.copy(member)
                            normalized.mtime = epoch
                            normalized.pax_headers = {}
                            if canonical_owner:
                                normalized.uid = normalized.gid = 0
                                normalized.uname = normalized.gname = ""
                            if member.isfile():
                                with archive.extractfile(member) as content:
                                    output.addfile(normalized, content)
                            else:
                                output.addfile(normalized)
        except BaseException:
            if created:
                destination.unlink(missing_ok=True)
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--epoch", type=int, required=True)
    parser.add_argument("--canonical-owner", action="store_true",
                        help="Normalize archive ownership to numeric zero and empty names.")
    args = parser.parse_args(argv)
    try:
        normalize(args.source, args.destination, args.epoch,
                  canonical_owner=args.canonical_owner)
    except (OSError, ValueError, tarfile.TarError, EOFError):
        print("Source archive normalization failed.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
