"""Bounded, counts-only comparison for reviewed synthetic JSON snapshots."""
import math

from deepdiff import DeepDiff

MAX_DEPTH = 32
MAX_NODES = 10000
MAX_STRING = 16384
MAX_TEXT_BYTES = 262144
MAX_INT_BITS = 64
MAX_DIFFS = 10000
CATEGORIES = frozenset({
    "type_changes", "values_changed", "dictionary_item_added",
    "dictionary_item_removed", "iterable_item_added", "iterable_item_removed",
})


def validate_snapshot(value):
    """Reject non-JSON types, cycles/over-depth, and oversized inputs."""
    nodes = 0
    text_bytes = 0
    # Iterator stack avoids copying an entire oversized container.
    stack = [(iter((value,)), 0)]
    while stack:
        children, depth = stack[-1]
        try:
            item = next(children)
        except StopIteration:
            stack.pop()
            continue
        nodes += 1
        if nodes > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError("snapshot complexity limit exceeded")
        kind = type(item)
        if kind is dict:
            if len(item) > MAX_NODES - nodes:
                raise ValueError("snapshot complexity limit exceeded")
            stack.append((dict_children(item), depth + 1))
        elif kind is list:
            if len(item) > MAX_NODES - nodes:
                raise ValueError("snapshot complexity limit exceeded")
            stack.append((iter(item), depth + 1))
        elif kind is str:
            if len(item) > MAX_STRING:
                raise ValueError("snapshot string limit exceeded")
            try:
                text_bytes += len(item.encode("utf-8"))
            except UnicodeEncodeError:
                raise ValueError("invalid snapshot text") from None
            if text_bytes > MAX_TEXT_BYTES:
                raise ValueError("snapshot text budget exceeded")
        elif kind is int:
            if item.bit_length() > MAX_INT_BITS:
                raise ValueError("snapshot integer limit exceeded")
        elif kind is float:
            if not math.isfinite(item):
                raise ValueError("non-finite snapshot number")
        elif item is not None and kind is not bool:
            raise ValueError("unsupported snapshot type")


def dict_children(mapping):
    for key, value in mapping.items():
        if type(key) is not str:
            raise ValueError("invalid snapshot key type")
        yield key
        yield value


def compare_synthetic(before, after, max_diffs=MAX_DIFFS):
    """Compare two bounded snapshots; return only known category counts."""
    if type(max_diffs) is not int or not 1 <= max_diffs <= MAX_DIFFS:
        raise ValueError("invalid comparison budget")
    validate_snapshot(before)
    validate_snapshot(after)
    result = DeepDiff(
        before, after, verbose_level=1, zip_ordered_iterables=True,
        threshold_to_diff_deeper=0, max_diffs=max_diffs,
        max_passes=1000, multiprocessing=False,
    )
    stats = result.get_stats()
    if stats["MAX DIFF LIMIT REACHED"] or stats["MAX PASS LIMIT REACHED"]:
        raise ValueError("comparison incomplete")
    if not set(result).issubset(CATEGORIES):
        raise ValueError("unsupported comparison category")
    return {key: len(items) for key, items in sorted(result.items())}
