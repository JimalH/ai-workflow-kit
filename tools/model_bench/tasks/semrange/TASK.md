# Task: version ranges

Work only inside this directory. Use Python 3 with the standard library only (no third-party packages).

The Python environment is already set up: run `python` as it is. Do not create environments and do not install packages.

## Deliverables

1. `semrange.py` containing the functions

   ```python
   def compare(a: str, b: str) -> int
   def satisfies(version: str, range_expr: str) -> bool
   def max_satisfying(versions: list[str], range_expr: str) -> str | None
   ```

2. `test_semrange.py`: your own tests, written with `unittest`, runnable with `python -m unittest` from this directory. Run them and make them pass.

When you are done, reply with a short summary of what you did.

## Versions

A version is `MAJOR.MINOR.PATCH`, optionally followed by `-PRERELEASE`, optionally followed by `+BUILD`. Nothing else is allowed: no leading `v`, no whitespace anywhere, no extra or missing parts.

- `MAJOR`, `MINOR` and `PATCH` are non-negative integers written with ASCII digits only, without leading zeros (`0` is fine, `01` is not). They have no upper limit.
- `PRERELEASE` is one or more identifiers separated by dots. An identifier is a non-empty string of ASCII letters, ASCII digits and hyphens. An identifier made of digits only is *numeric* and must not have leading zeros; any other identifier is *alphanumeric*.
- `BUILD` is one or more identifiers separated by dots, each a non-empty string of ASCII letters, ASCII digits and hyphens (leading zeros allowed). Build metadata is ignored for every purpose below.

**Order.** Compare `MAJOR`, then `MINOR`, then `PATCH` numerically. When those are equal, a version without a prerelease is greater than one with a prerelease. Two prereleases are compared identifier by identifier from the left: two numeric identifiers compare numerically; two alphanumeric identifiers compare by ASCII order; a numeric identifier is lower than an alphanumeric one. When all identifiers of the shorter list are equal to the start of the longer list, the shorter list is lower.

`compare(a, b)` returns `-1`, `0` or `1` when `a` is lower than, equal to or greater than `b` in this order. Versions that differ only in build metadata compare equal.

## Ranges

A range is one or more *sets* separated by `||`. A version satisfies the range when it satisfies at least one set. Whitespace (spaces and tabs) around `||` and at the start and end of the range is ignored. A set that is empty or only whitespace is invalid.

A set is either a *hyphen range* or a list of one or more *comparators* separated by whitespace. A version satisfies a set when it satisfies every comparator in it (and the prerelease rule below).

### Partial versions

Inside a range, a version may be *partial*: `*`, `x` and `X` are wildcards, and trailing parts may be missing. These are partial: `*`, `x`, `1`, `1.x`, `1.2`, `1.2.X`, `1.*.*`. Once a part is a wildcard, every later part that is written must also be a wildcard (`1.x.3` is invalid). A partial version cannot carry a prerelease or build (`1.2-beta` is invalid). A full version (`1.2.3`, `1.2.3-rc.1+b5`) follows the version rules above.

### Comparators

A comparator is an optional operator followed **directly** (no whitespace in between) by a full or partial version. The operators are `<`, `<=`, `>`, `>=` and `=`; no operator means `=`. A comparator can also be `~` or `^` followed directly by a full or partial version. Anything else is invalid, for example `>= 1.2.3`, `==1.2.3`, `~>1.2`, `>=^1.2.3`, `v1.2.3`.

Every comparator stands for simple bounds as below. `X-0` written as an upper bound means the lowest possible prerelease of `X`, so `<2.0.0-0` excludes `2.0.0` and every prerelease of `2.0.0`.

| Written | Means |
|---|---|
| `1.2.3`, `=1.2.3` | exactly `1.2.3` (prerelease part included; build ignored) |
| `*`, `=*`, `>=*`, `<=*` | any version |
| `>*`, `<*` | no version |
| `1`, `1.x`, `=1` | `>=1.0.0 <2.0.0-0` |
| `1.2`, `1.2.x` | `>=1.2.0 <1.3.0-0` |
| `>1.2.3` | greater than `1.2.3` |
| `>1.2`, `>1.2.x` | `>=1.3.0` |
| `>1` | `>=2.0.0` |
| `>=1.2` | `>=1.2.0` |
| `<1.2` | `<1.2.0-0` |
| `<1` | `<1.0.0-0` |
| `<=1.2` | `<1.3.0-0` |
| `<=1` | `<2.0.0-0` |
| `~1.2.3` | `>=1.2.3 <1.3.0-0` |
| `~1.2` | `>=1.2.0 <1.3.0-0` |
| `~1` | `>=1.0.0 <2.0.0-0` |
| `~*` | any version |
| `^1.2.3` | `>=1.2.3 <2.0.0-0` |
| `^0.2.3` | `>=0.2.3 <0.3.0-0` |
| `^0.0.3` | `>=0.0.3 <0.0.4-0` |
| `^1.2`, `^1.x` | `>=1.2.0 <2.0.0-0`, `>=1.0.0 <2.0.0-0` |
| `^0.2` | `>=0.2.0 <0.3.0-0` |
| `^0.0`, `^0.0.x` | `>=0.0.0 <0.1.0-0` |
| `^0`, `^0.x` | `>=0.0.0 <1.0.0-0` |
| `^*` | any version |

The general rule behind the table: for `~` and `^` with a full version, the lower bound is the version itself, prerelease included (`~1.2.3-beta.2` is `>=1.2.3-beta.2 <1.3.0-0`; `^0.0.3-rc` is `>=0.0.3-rc <0.0.4-0`); with a partial version, the lower bound fills the missing and wildcard parts with zeros. `~` keeps `MAJOR` fixed, and `MINOR` too when `MINOR` is written as a number. `^` keeps the leftmost non-zero part fixed among the written parts; when every written part is zero it keeps all written parts fixed except that a missing or wildcard part right after them is free. `>`, `>=`, `<`, `<=` and `=` with a partial version treat the missing parts as described by the rows above.

### Hyphen ranges

A hyphen range is a set of exactly the form `A - B`: two full or partial versions without operators, separated by a hyphen with at least one whitespace character on each side. It means `>=A <=B`, where a partial `A` has its missing parts filled with zeros (`*` means no lower bound), and a partial `B` means "below the next value of its last part written as a number" (`1.2.3 - 2.3` and `1.2.3 - 2.3.x` are `>=1.2.3 <2.4.0-0`, `1.2.3 - 2` is `>=1.2.3 <3.0.0-0`, `1.2 - *` is `>=1.2.0`). A set that contains a hyphen range must contain nothing else.

### Prerelease rule

A version that has a prerelease part satisfies a set only when, in addition to every comparator, at least one comparator of that set was written with a full version that has a prerelease part and the same `MAJOR.MINOR.PATCH` as the version. The `-0` in the bounds above never counts for this rule. So `1.2.3-beta.5` satisfies `>=1.2.3-beta.2 <1.3.0` but `1.2.4-beta` does not, and `2.0.0-rc.1` does not satisfy `*` or `^1.0.0`.

For a hyphen range, `A` and `B` count as written comparators for this rule.

## Functions

- `compare(a, b)` and `satisfies(version, range_expr)` raise `ValueError` when a version or the range is invalid.
- `max_satisfying(versions, range_expr)` returns the greatest version in `versions` that satisfies the range, exactly as it was written in the list. Strings in `versions` that are not valid versions are skipped without an error. When several valid entries compare equal (they differ only in build), return the one that comes first in the list. Return `None` when no entry satisfies the range. An invalid range raises `ValueError`, even when `versions` is empty.
- A call with a list of 100,000 versions must finish in under 2 seconds.
