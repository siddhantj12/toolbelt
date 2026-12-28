"""Mapping helpers."""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping
from typing import Any, TypeVar

K = TypeVar("K")

V = TypeVar("V", bound=Hashable)

__all__ = [
    "deep_merge",
    "flatten_dict",
    "get_path",
    "invert",
    "omit",
    "pick",
    "set_path",
    "unflatten_dict",
]


def _copy_nested_dicts(value: Any) -> Any:
    """Copy ``value``, recursing into nested dicts; anything else is kept as-is."""
    if isinstance(value, dict):
        return {key: _copy_nested_dicts(v) for key, v in value.items()}
    return value


def deep_merge(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge two dicts into a new one, ``b`` winning conflicts.

    A key present in only one of the dicts is kept as-is. When both dicts
    have a nested dict at the same key, those nested dicts are merged
    recursively; for any other kind of conflict — including a dict on one
    side and a non-dict on the other — the value from ``b`` replaces the
    value from ``a`` outright, it is not merged into it. Neither input is
    mutated, and no dict in the result is shared with either input — every
    nested dict is a fresh copy, including one carried over untouched from a
    key that only ``a`` or only ``b`` had — so mutating a nested dict found
    in the result afterward never mutates ``a`` or ``b``:

        >>> a = {"a": 1, "opts": {"x": 1, "y": 2}}
        >>> merged = deep_merge(a, {"opts": {"y": 3, "z": 4}})
        >>> merged
        {'a': 1, 'opts': {'x': 1, 'y': 3, 'z': 4}}
        >>> merged["opts"]["x"] = 99
        >>> a["opts"]["x"]
        1

    Raises ``TypeError`` if either argument is not a ``dict``.
    """
    if not isinstance(a, dict) or not isinstance(b, dict):
        raise TypeError("deep_merge() requires two dicts")

    merged = {key: _copy_nested_dicts(value) for key, value in a.items()}
    for key, b_value in b.items():
        a_value = merged.get(key)
        if isinstance(a_value, dict) and isinstance(b_value, dict):
            merged[key] = deep_merge(a_value, b_value)
        else:
            merged[key] = _copy_nested_dicts(b_value)
    return merged


def get_path(mapping: Mapping[str, Any], path: str, default: Any = None) -> Any:
    """Look up a ``"."``-separated path of keys through nested mappings.

    Walks ``path`` one segment at a time, descending into nested ``Mapping``
    values. If a segment is missing, or a value along the way is not itself a
    ``Mapping``, ``default`` is returned instead of raising.

        >>> get_path({"a": {"b": {"c": 1}}}, "a.b.c")
        1
        >>> get_path({"a": {}}, "a.b.c", default="missing")
        'missing'

    Raises ``TypeError`` if ``mapping`` itself is not a ``Mapping``.
    """
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a Mapping, got {type(mapping).__name__}")

    current: Any = mapping
    for key in path.split("."):
        if not isinstance(current, Mapping) or key not in current:
            return default
        current = current[key]
    return current


def pick(mapping: Mapping[K, Any], keys: Iterable[K]) -> dict[K, Any]:
    """Return a new dict with only the entries of ``mapping`` whose key is in ``keys``.

    A key in ``keys`` that isn't present in ``mapping`` is silently ignored, so
    ``pick`` never raises for an unknown key. Entries keep ``mapping``'s
    iteration order, not ``keys``'s. ``mapping`` itself is not modified.

        >>> pick({"a": 1, "b": 2, "c": 3}, ["a", "c"])
        {'a': 1, 'c': 3}
        >>> pick({"a": 1, "b": 2}, [])
        {}

    Raises ``TypeError`` if ``mapping`` is not a ``Mapping``.
    """
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a Mapping, got {type(mapping).__name__}")

    wanted = set(keys)
    return {key: value for key, value in mapping.items() if key in wanted}


def omit(mapping: Mapping[K, Any], keys: Iterable[K]) -> dict[K, Any]:
    """Return a new dict with ``mapping``'s entries excluding ``keys``.

    A key in ``keys`` that isn't present in ``mapping`` is silently ignored, so
    ``omit`` never raises for an unknown key. Remaining entries keep
    ``mapping``'s iteration order. ``mapping`` itself is not modified.

        >>> omit({"a": 1, "b": 2, "c": 3}, ["b"])
        {'a': 1, 'c': 3}
        >>> omit({"a": 1, "b": 2}, [])
        {'a': 1, 'b': 2}

    Raises ``TypeError`` if ``mapping`` is not a ``Mapping``.
    """
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a Mapping, got {type(mapping).__name__}")

    excluded = set(keys)
    return {key: value for key, value in mapping.items() if key not in excluded}


def _copy_nested(value: Any) -> Any:
    """Copy ``value``, converting nested mappings to plain dicts recursively.

    A plain ``list`` or ``tuple`` is copied too, recursively, so a dict
    reachable only through one of those (e.g. a dict inside a list inside
    the mapping) is never left aliased to the input either. A ``tuple``
    subclass with its own fixed-arity constructor — a ``namedtuple``, most
    commonly — is returned as-is instead of being rebuilt: calling such a
    constructor with a single generator argument raises ``TypeError``,
    since it expects one positional argument per field, not one iterable.
    """
    if isinstance(value, Mapping):
        return {key: _copy_nested(v) for key, v in value.items()}
    if type(value) in (list, tuple):
        return type(value)(_copy_nested(item) for item in value)
    return value


def set_path(mapping: Mapping[str, Any], path: str, value: Any) -> dict[str, Any]:
    """Return a new dict with a value set along a ``"."``-separated path of keys.

    Each segment of ``path`` becomes a nested dict; missing intermediates are
    created automatically. If a segment along the way already holds a
    non-dict value, it is replaced with a new nested dict rather than
    raising — the same "last write wins" rule ``deep_merge`` applies.
    ``mapping`` itself is not modified, and no dict in the result is shared
    with it — every nested dict is a fresh copy, including one that ``path``
    never touches and including one found only inside an untouched ``list``
    or ``tuple`` — so mutating a nested dict found in the result afterward
    never mutates ``mapping``:

        >>> set_path({"a": {"b": 1}}, "a.c.d", 2)
        {'a': {'b': 1, 'c': {'d': 2}}}
        >>> set_path({}, "a.b", 1)
        {'a': {'b': 1}}
        >>> original = {"a": {"untouched": {"z": 1}}}
        >>> result = set_path(original, "a.b", 2)
        >>> result["a"]["untouched"]["z"] = 999
        >>> original
        {'a': {'untouched': {'z': 1}}}
        >>> original = {"a": [{"z": 1}]}
        >>> result = set_path(original, "b", 2)
        >>> result["a"][0]["z"] = 999
        >>> original
        {'a': [{'z': 1}]}

    A ``namedtuple`` (or other ``tuple`` subclass with its own fixed-arity
    constructor) found anywhere in ``mapping`` is carried over unchanged
    rather than copied, since rebuilding one the way a plain ``list`` or
    ``tuple`` is rebuilt would raise ``TypeError``. This is the one case
    where the result can still share state with ``mapping``.

    Raises ``TypeError`` if ``mapping`` is not a ``Mapping``, and
    ``ValueError`` if ``path`` is empty.
    """
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a Mapping, got {type(mapping).__name__}")
    if not path:
        raise ValueError("path must not be empty")

    *parents, last = path.split(".")
    result = {key: _copy_nested(v) for key, v in mapping.items()}
    current = result
    for key in parents:
        existing = current.get(key)
        next_level = existing if isinstance(existing, dict) else {}
        current[key] = next_level
        current = next_level
    current[last] = value
    return result


def flatten_dict(mapping: Mapping[str, Any], sep: str = ".") -> dict[str, Any]:
    """Flatten a nested mapping into a single level, joining keys with ``sep``.

    Descends into nested ``Mapping`` values, building each leaf's key by
    joining the path to it with ``sep``. A key whose value is itself a
    mapping never appears in the result — only leaves do — so a key holding
    an *empty* nested mapping contributes no key at all, and that emptiness
    is not recoverable from the result.

        >>> flatten_dict({"a": 1, "b": {"c": 2, "d": {"e": 3}}})
        {'a': 1, 'b.c': 2, 'b.d.e': 3}
        >>> flatten_dict({"a": {"b": 1}}, sep="/")
        {'a/b': 1}
        >>> flatten_dict({"a": {}})
        {}

    If two different paths flatten to the same key (for example
    ``{"a.b": 1, "a": {"b": 2}}``), the one encountered later in iteration
    order wins, same as a ``dict`` literal with a repeated key.

    Raises ``TypeError`` if ``mapping`` is not a ``Mapping``.
    """
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a Mapping, got {type(mapping).__name__}")

    result: dict[str, Any] = {}

    def _walk(current: Mapping[str, Any], prefix: str) -> None:
        for key, value in current.items():
            full_key = f"{prefix}{sep}{key}" if prefix else str(key)
            if isinstance(value, Mapping):
                _walk(value, full_key)
            else:
                result[full_key] = value

    _walk(mapping, "")
    return result


def unflatten_dict(mapping: Mapping[str, Any], sep: str = ".") -> dict[str, Any]:
    """Expand a flat mapping of ``sep``-joined keys into a nested dict.

    The inverse of ``flatten_dict``: each key is split on ``sep``, and each
    segment but the last becomes a nested dict level, with the final segment
    holding the original value.

        >>> unflatten_dict({"a": 1, "b.c": 2, "b.d.e": 3})
        {'a': 1, 'b': {'c': 2, 'd': {'e': 3}}}
        >>> unflatten_dict({"a/b": 1}, sep="/")
        {'a': {'b': 1}}
        >>> unflatten_dict({})
        {}

    Unlike ``set_path``, a collision is never resolved by last-write-wins:
    it raises ``ValueError`` instead. This covers two different keys
    expanding to the same path (``{"a.b": 1, "a.b": 2}`` can't happen in a
    single ``dict``, but ``{"a.b": 1}`` merged with another mapping could
    produce it) and one key's path running through a segment that another
    key already claimed as a leaf (``{"a": 1, "a.b": 2}``).

    Raises ``TypeError`` if ``mapping`` is not a ``Mapping``.
    """
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a Mapping, got {type(mapping).__name__}")

    result: dict[str, Any] = {}
    for key, value in mapping.items():
        *parents, last = str(key).split(sep)
        current = result
        for depth, segment in enumerate(parents):
            existing = current.get(segment, {})
            is_leaf = segment in current and not isinstance(existing, dict)
            if is_leaf:
                path = sep.join(parents[: depth + 1])
                raise ValueError(f"key collision at {path!r}")
            current = current.setdefault(segment, existing)
        if last in current:
            raise ValueError(f"key collision at {key!r}")
        current[last] = value
    return result


def invert(mapping: Mapping[K, V]) -> dict[V, K]:
    """Return a new dict with ``mapping``'s keys and values swapped.

    Values become keys, so they must be hashable. When two or more keys
    share the same value, the key that appears last in ``mapping``'s
    iteration order wins — the same rule a
    ``{v: k for k, v in mapping.items()}`` comprehension would apply.
    ``mapping`` itself is not modified.

        >>> invert({"a": 1, "b": 2})
        {1: 'a', 2: 'b'}
        >>> invert({"a": 1, "b": 1})
        {1: 'b'}

    Raises ``TypeError`` if ``mapping`` is not a ``Mapping``, or if one of
    its values is not hashable.
    """
    if not isinstance(mapping, Mapping):
        raise TypeError(f"mapping must be a Mapping, got {type(mapping).__name__}")

    return {value: key for key, value in mapping.items()}
