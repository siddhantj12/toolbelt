"""String helpers."""

from __future__ import annotations

import re
import textwrap
import unicodedata
from collections.abc import Iterable

_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_PARAGRAPH_BREAK = re.compile(r"\n\s*\n")


def common_prefix(strings: Iterable[str]) -> str:
    """Return the longest string that is a prefix of every string in ``strings``.

    Comparison is exact — case-sensitive, no Unicode normalisation. A single
    string is returned unchanged, and ``""`` is returned when there is no
    shared prefix or when any string in ``strings`` is empty. Raises
    ``ValueError`` on an empty sequence, since no prefix can be computed.

        >>> common_prefix(["flower", "flow", "flight"])
        'fl'
    """
    strings = list(strings)
    if not strings:
        raise ValueError("common_prefix() requires at least one string")

    first, *rest = strings
    if not rest:
        return first

    prefix_len = len(first)
    for other in rest:
        prefix_len = min(prefix_len, len(other))
        for i in range(prefix_len):
            if first[i] != other[i]:
                prefix_len = i
                break

    return first[:prefix_len]


_ANSI_ESCAPE = re.compile(
    r"\x1b(?:"
    r"\][^\x1b\x07]*(?:\x07|\x1b\\)"  # OSC: title/hyperlink, terminated by BEL or ST
    r"|\[[0-?]*[ -/]*[@-~]"  # CSI: colors, cursor movement, etc.
    r"|[@-Z\\-_]"  # other two-byte Fe sequences
    r")"
)

_ACRONYM_BOUNDARY = re.compile(r"([A-Z]+)([A-Z][a-z]{2,})")
_CASE_BOUNDARY = re.compile(r"([a-z0-9])([A-Z])")
_WORD_SEPARATORS = re.compile(r"[\s_-]+")


_SEPARATOR_PLACEHOLDER = "\0"


def slugify(value: str, *, separator: str = "-") -> str:
    """Return a lowercase, URL-safe slug built from ``value``.

    Accents are folded to their ASCII base characters, runs of non-alphanumeric
    characters collapse into a single ``separator``, and a separator that ends
    up at either end is stripped. Only a separator actually inserted this way
    is ever stripped — real leading or trailing content that merely happens to
    read the same as ``separator`` is left alone, even when ``value`` has no
    non-alphanumeric characters at all:

        >>> slugify("Crème Brûlée, please!")
        'creme-brulee-please'
        >>> slugify("banana!!!", separator="an")
        'banana'
        >>> slugify("japan", separator="an")
        'japan'

    ``separator`` is inserted literally, even when it contains a backslash —
    it is never interpreted as a regex backreference.

        >>> slugify("a b", separator="\\\\")
        'a\\\\b'
    """
    folded = unicodedata.normalize("NFKD", value)
    ascii_only = folded.encode("ascii", "ignore").decode("ascii")
    # Collapse onto a placeholder first, strip stray leading/trailing ones,
    # then substitute the real separator — so stripping only ever removes a
    # separator that was actually inserted, never genuine content that
    # happens to read the same as it.
    collapsed = _NON_ALNUM.sub(_SEPARATOR_PLACEHOLDER, ascii_only.lower())
    collapsed = collapsed.strip(_SEPARATOR_PLACEHOLDER)
    return collapsed.replace(_SEPARATOR_PLACEHOLDER, separator)


def truncate(value: str, limit: int, *, suffix: str = "…") -> str:
    """Shorten ``value`` to at most ``limit`` characters, including ``suffix``.

    Truncation happens at a word boundary when one is available, so the result
    does not end mid-word. Raises ``ValueError`` if ``limit`` is too small to
    fit ``suffix``.

        >>> truncate("hello brave world", 12)
        'hello brave…'

    A word boundary is only used when it leaves non-whitespace content
    behind — a string that starts with whitespace right before the cut
    (e.g. ``" hello"``) falls back to a plain character cut instead of
    discarding all visible content. This also covers a word boundary that
    backs up onto whitespace-only content, such as a run-together leading
    space before the cut word:

        >>> truncate(" hello", 3)
        ' h…'
        >>> truncate("  hello world", 5)
        '  he…'
    """
    if limit < len(suffix):
        raise ValueError(
            f"limit ({limit}) must be at least len(suffix) ({len(suffix)})"
        )
    if len(value) <= limit:
        return value

    cut = limit - len(suffix)
    head = value[:cut]
    if value[cut] != " " and " " in head:
        head_at_boundary = head.rsplit(" ", 1)[0]
        if head_at_boundary.strip():
            head = head_at_boundary
    return head.rstrip() + suffix


def word_wrap(text: str, width: int) -> str:
    """Wrap ``text`` to ``width`` columns, preserving paragraph breaks.

    A paragraph break is one or more blank lines; each paragraph is wrapped
    independently and paragraphs are rejoined with a single blank line
    between them. Within a paragraph, existing single line breaks and other
    runs of whitespace are collapsed before wrapping, so already-wrapped
    input is treated as one paragraph and re-flowed. A single word longer
    than ``width`` is kept whole on its own line rather than being broken —
    including a hyphenated word, which is not split at the hyphen either:

        >>> word_wrap("one two three four", 10)
        'one two\\nthree four'
        >>> word_wrap("first para\\n\\nsecond para", 20)
        'first para\\n\\nsecond para'
        >>> word_wrap("a well-known fact", 8)
        'a\\nwell-known\\nfact'

    Raises ``ValueError`` if ``width`` is less than 1. Empty or
    whitespace-only input returns ``""``.
    """
    if width < 1:
        raise ValueError(f"width must be at least 1, got {width}")

    paragraphs = _PARAGRAPH_BREAK.split(text.strip())
    wrapped = [
        textwrap.fill(
            " ".join(paragraph.split()),
            width=width,
            break_long_words=False,
            break_on_hyphens=False,
        )
        for paragraph in paragraphs
        if paragraph.strip()
    ]
    return "\n\n".join(wrapped)


def strip_ansi(text: str) -> str:
    """Return ``text`` with ANSI escape sequences removed.

    Strips SGR codes (colors, bold, etc.), cursor-movement sequences, and
    other CSI/Fe escape sequences that terminals interpret rather than
    display. Text with no escape sequences is returned unchanged.

        >>> strip_ansi("\\x1b[31mError:\\x1b[0m disk full")
        'Error: disk full'

    An OSC sequence (used for a terminal window title or a clickable
    hyperlink) is a variable-length run bracketed by ``ESC ]`` and a
    terminator, rather than a single character — its whole payload is
    removed too, not just the ``ESC ]`` that starts it:

        >>> strip_ansi("\\x1b]8;;https://example.com\\x1b\\\\link\\x1b]8;;\\x1b\\\\")
        'link'

    A truncated OSC sequence with no terminator leaves its payload text
    behind, since there is no way to tell where it was meant to end.

    Raises ``TypeError`` if ``text`` is not a ``str``.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, got {type(text).__name__}")
    return _ANSI_ESCAPE.sub("", text)


def snake_case(text: str) -> str:
    """Convert camelCase, PascalCase, kebab-case or spaced text to snake_case.

    A run of two or more uppercase letters is treated as an acronym and kept
    together as one word, splitting off only the capital that starts the next
    word — so ``"HTTPServer"`` becomes ``"http_server"``, not
    ``"h_t_t_p_server"``. Existing ``-``, ``_`` and whitespace are also
    treated as word boundaries, so kebab-case and already-separated input
    convert the same way.

        >>> snake_case("parseHTTPResponse")
        'parse_http_response'
        >>> snake_case("already-snake_case Words")
        'already_snake_case_words'

    A single trailing lowercase letter right after an acronym is kept as
    part of it rather than split off as its own word, since in practice that
    is almost always an ``-s`` plural rather than a genuine new word — so a
    pluralized acronym stays intact:

        >>> snake_case("exportPDFs")
        'export_pdfs'

    ``""`` returns ``""``. Raises ``TypeError`` if ``text`` is not a ``str``.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, got {type(text).__name__}")
    if not text:
        return ""

    marked = _ACRONYM_BOUNDARY.sub(r"\1_\2", text)
    marked = _CASE_BOUNDARY.sub(r"\1_\2", marked)
    words = _WORD_SEPARATORS.split(marked.strip())
    return "_".join(word for word in words if word).lower()


def ordinal(n: int) -> str:
    """Return the English ordinal string for an integer, e.g. ``"1st"``, ``"22nd"``.

    The suffix is chosen from the last two digits of ``abs(n)``: ``11``,
    ``12`` and ``13`` always take ``"th"`` (and so does any number ending in
    them, like ``113``), even though they end in ``1``, ``2`` or ``3``.
    Everything else follows the usual ``1`` → ``"st"``, ``2`` → ``"nd"``,
    ``3`` → ``"rd"``, otherwise ``"th"`` rule. Negative numbers keep their
    sign, with the suffix picked the same way.

        >>> ordinal(1)
        '1st'
        >>> ordinal(22)
        '22nd'
        >>> ordinal(113)
        '113th'
        >>> ordinal(-2)
        '-2nd'

    ``0`` returns ``"0th"``. Raises ``TypeError`` if ``n`` is not an ``int``
    (``bool`` included — ``True``/``False`` are not meaningful ordinals).
    """
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError(f"n must be an int, got {type(n).__name__}")

    last_two = abs(n) % 100
    if 11 <= last_two <= 13:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(last_two % 10, "th")
    return f"{n}{suffix}"


def camel_case(text: str) -> str:
    """Convert snake_case, kebab-case or spaced text to camelCase.

    Splits on ``-``, ``_`` and whitespace. The first word is always
    lowercased, matching camelCase convention. Each later word is
    capitalized — except one that is already all uppercase and more than one
    character long, which is treated as an acronym and kept exactly as
    written rather than reduced to a single capital. So a caller that wants
    ``"HTTP"`` rather than ``"Http"`` in the output spells it that way in the
    input, anywhere but the first word.

        >>> camel_case("convert_to_camel_case")
        'convertToCamelCase'
        >>> camel_case("parse_HTTP_response")
        'parseHTTPResponse'

    A later word that starts with a digit (or any other non-letter) is still
    capitalized — the first *letter* in the word is uppercased, not
    necessarily its first character, since there's no capital form of a
    digit to rely on instead:

        >>> camel_case("item_2fast")
        'item2Fast'

    A pluralized acronym — an acronym word with a trailing lowercase ``"s"``,
    such as ``"IDs"`` or ``"URLs"`` — is kept exactly as written too, ``s``
    included, rather than losing its acronym status to the ordinary
    capitalize-and-lowercase rule just because it isn't *entirely* uppercase:

        >>> camel_case("parse_IDs")
        'parseIDs'

    ``""`` returns ``""``. Raises ``TypeError`` if ``text`` is not a ``str``.
    """
    if not isinstance(text, str):
        raise TypeError(f"text must be a str, got {type(text).__name__}")

    words = [word for word in _WORD_SEPARATORS.split(text.strip()) if word]
    if not words:
        return ""

    def cased(word: str) -> str:
        if word.isupper() and len(word) > 1:
            return word
        if len(word) > 2 and word[-1] == "s" and word[:-1].isupper():
            return word
        for i, char in enumerate(word):
            if char.isalpha():
                return word[:i] + char.upper() + word[i + 1 :].lower()
        return word

    return words[0].lower() + "".join(cased(word) for word in words[1:])


_DECIMAL_UNITS = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")
_BINARY_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB", "ZiB", "YiB")


def human_bytes(n: float, *, binary: bool = True) -> str:
    """Format a byte count as a human-readable string, e.g. ``"1.5 MiB"``.

    ``binary`` (the default) scales by 1024 and uses ``KiB``/``MiB``/...;
    set it to ``False`` to scale by 1000 and use ``KB``/``MB``/... instead.
    The value is divided down until it fits under the base, then shown with
    one decimal place; values under the base are shown as a bare integer
    byte count with no decimal. Rounding to one decimal place never displays
    a value that has reached the base itself (e.g. ``"1024.0 KiB"``) — a
    value that rounds up that far is bumped to the next unit instead, so
    ``1048575`` (one byte short of a full mebibyte) reads as ``"1.0 MiB"``,
    not ``"1024.0 KiB"``.

        >>> human_bytes(1536)
        '1.5 KiB'
        >>> human_bytes(1_600_000, binary=False)
        '1.6 MB'
        >>> human_bytes(0)
        '0 B'
        >>> human_bytes(1024**2 - 1)
        '1.0 MiB'

    Raises ``TypeError`` if ``n`` is not an ``int`` or ``float``, and
    ``ValueError`` if it is negative.
    """
    if isinstance(n, bool) or not isinstance(n, (int, float)):
        raise TypeError(f"n must be an int or float, got {type(n).__name__}")
    if n < 0:
        raise ValueError(f"n must not be negative, got {n}")

    base = 1024 if binary else 1000
    units = _BINARY_UNITS if binary else _DECIMAL_UNITS

    value = float(n)
    unit_index = 0
    while value >= base and unit_index < len(units) - 1:
        value /= base
        unit_index += 1

    if unit_index == 0:
        return f"{int(value)} {units[0]}"

    if round(value, 1) >= base and unit_index < len(units) - 1:
        value /= base
        unit_index += 1

    return f"{value:.1f} {units[unit_index]}"


def mask(value: str, visible: int = 4, *, char: str = "*") -> str:
    """Hide all but the last ``visible`` characters of ``value``.

    Every hidden character is replaced one-for-one with ``char``, so the
    result is always the same length as ``value`` — handy for displaying a
    secret or card number without fully exposing it. When ``value`` has
    ``visible`` characters or fewer, there is nothing to hide and it is
    returned unchanged.

        >>> mask("1234567812345678")
        '************5678'
        >>> mask("hi", visible=4)
        'hi'
        >>> mask("secret", visible=0, char="#")
        '######'

    ``""`` returns ``""``. Raises ``ValueError`` if ``visible`` is negative,
    or if ``char`` is not exactly one character.
    """
    if visible < 0:
        raise ValueError(f"visible must be at least 0, got {visible}")
    if len(char) != 1:
        raise ValueError(f"char must be a single character, got {char!r}")
    if len(value) <= visible:
        return value

    hidden = len(value) - visible
    return char * hidden + value[hidden:]


def pluralize(count: int, singular: str, plural: str | None = None) -> str:
    """Return ``"<count> <word>"`` with the singular or plural form chosen for you.

    The singular form is used when ``abs(count) == 1``; every other count,
    including ``0`` and negative counts other than ``-1``, uses the plural
    form — matching ordinary English usage. ``plural`` defaults to
    ``singular + "s"``, which covers most words; pass it explicitly for an
    irregular plural.

        >>> pluralize(1, "file")
        '1 file'
        >>> pluralize(3, "file")
        '3 files'
        >>> pluralize(0, "file")
        '0 files'
        >>> pluralize(2, "child", "children")
        '2 children'

    Raises ``TypeError`` if ``count`` is not an ``int`` (``bool`` included —
    ``True``/``False`` are not meaningful counts).
    """
    if isinstance(count, bool) or not isinstance(count, int):
        raise TypeError(f"count must be an int, got {type(count).__name__}")

    if abs(count) == 1:
        word = singular
    else:
        word = plural if plural is not None else singular + "s"
    return f"{count} {word}"


def humanize_list(items: Iterable[str], conjunction: str = "and") -> str:
    """Join strings into a natural-language list with an Oxford comma, e.g. ``"a, b, and c"``.

    Zero items returns ``""``; one item is returned unchanged; two items are
    joined with ``conjunction`` and no comma (``"a and b"``); three or more
    get a comma between every item plus an Oxford comma before the final
    ``conjunction`` (``"a, b, and c"``) — the comma a reader expects, and one
    that avoids ambiguity when an item itself contains "and".

        >>> humanize_list(["a", "b", "c"])
        'a, b, and c'
        >>> humanize_list(["coffee", "tea"], conjunction="or")
        'coffee or tea'
        >>> humanize_list(["solo"])
        'solo'
        >>> humanize_list([])
        ''

    Raises ``TypeError`` if any item is not a ``str``.
    """
    items = list(items)
    for item in items:
        if not isinstance(item, str):
            raise TypeError(f"items must all be str, got {type(item).__name__}")

    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} {conjunction} {items[1]}"
    return ", ".join(items[:-1]) + f", {conjunction} {items[-1]}"
