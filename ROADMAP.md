# Roadmap

A queue of small, self-contained utilities worth adding. Each entry is roughly
one day's work: implementation, tests, and a docstring with a worked example.

Take the topmost unchecked item unless a better idea presents itself. Tick the
box in the same pull request that lands the work.

## Planned

### Next batch (added 2026-09-24)

`toolbelt.iterables`
- [ ] `split_at(iterable, predicate)` — split into lists at items matching `predicate`, dropping them.

### `toolbelt.timing` (new module)
- [ ] `Timer` context manager — wall-clock elapsed time with a readable `repr`.
- [ ] `retry(attempts, backoff)` — decorator with exponential backoff.

### Next batch (added 2026-12-16)

`toolbelt.text`
- [ ] `kebab_case(text)` — convert camelCase, snake_case or spaced text to kebab-case, mirroring `snake_case`/`camel_case`.

## Infrastructure
- [ ] Add mypy to CI once the public surface stabilises.
- [ ] Property-based tests for `slugify` idempotence via Hypothesis.

## Done
- [x] `read_lines` (`toolbelt.files`)
- [x] `atomic_write` (`toolbelt.files`)
- [x] `compose` (`toolbelt.functional`)
- [x] `once` (`toolbelt.functional`)
- [x] `parse_duration` (`toolbelt.timing`)
- [x] `human_duration` (`toolbelt.timing`)
- [x] `slugify`, `truncate`, `word_wrap`, `common_prefix`, `strip_ansi`, `snake_case`, `camel_case`, `ordinal`, `pluralize`, `human_bytes`, `mask`, `humanize_list` (`toolbelt.text`)
- [x] `batched`, `dedupe`, `chunk_by`, `windowed`, `partition`, `first`, `flatten`, `group_by`, `count_by`, `interleave`, `unique_justseen`, `nth`, `peekable` (`toolbelt.iterables`)
- [x] `deep_merge`, `get_path`, `invert`, `pick`, `omit`, `set_path`, `flatten_dict`, `unflatten_dict` (`toolbelt.mapping`)
- [x] Add `py.typed` marker so type checkers see the inline annotations.
- [x] Add `__all__` to `toolbelt.text` so it matches every other submodule and
      `from toolbelt.text import *` doesn't leak `re`/`textwrap`/`unicodedata`.
