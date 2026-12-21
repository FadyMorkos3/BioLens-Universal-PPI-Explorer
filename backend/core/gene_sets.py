from __future__ import annotations

from collections.abc import Iterable
from typing import Any


def _ordered_unique(values: Iterable[str]) -> tuple[list[str], int]:
    cleaned: list[str] = []
    seen: set[str] = set()
    duplicates = 0
    for raw in values:
        value = str(raw).strip()
        if not value:
            continue
        key = value.casefold()
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)
        cleaned.append(value)
    return cleaned, duplicates


def compare_gene_sets(left: Iterable[str], right: Iterable[str]) -> dict[str, Any]:
    """Compare two identifier sets case-insensitively while retaining input spelling/order."""
    left_values, left_duplicates = _ordered_unique(left)
    right_values, right_duplicates = _ordered_unique(right)
    left_keys = {value.casefold() for value in left_values}
    right_keys = {value.casefold() for value in right_values}
    shared_keys = left_keys & right_keys
    union_keys = left_keys | right_keys
    shared = [value for value in left_values if value.casefold() in shared_keys]
    left_only = [value for value in left_values if value.casefold() not in right_keys]
    right_only = [value for value in right_values if value.casefold() not in left_keys]
    return {
        "left": left_values,
        "right": right_values,
        "intersection": shared,
        "left_only": left_only,
        "right_only": right_only,
        "union_count": len(union_keys),
        "left_count": len(left_values),
        "right_count": len(right_values),
        "intersection_count": len(shared_keys),
        "jaccard_similarity": len(shared_keys) / len(union_keys) if union_keys else 0.0,
        "left_overlap_percent": len(shared_keys) / len(left_keys) * 100 if left_keys else 0.0,
        "right_overlap_percent": len(shared_keys) / len(right_keys) * 100 if right_keys else 0.0,
        "duplicates": {"left": left_duplicates, "right": right_duplicates},
    }
