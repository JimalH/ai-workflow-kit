# Task: a spreadsheet formula engine

Work only inside this directory. Use Python 3 with the standard library only (no third-party packages).

The Python environment is already set up: run `python` as it is. Do not create environments and do not install packages.

## Deliverables

1. `sheet.py` containing

   ```python
   class SheetError:            # an error value held by a cell (not an exception)
       code: str                # e.g. "#DIV/0!"

   class Sheet:
       def set(self, cell: str, content: str) -> None
       def content(self, cell: str) -> str
       def value(self, cell: str) -> float | str | bool | None | SheetError
   ```

   Two `SheetError` objects with the same `code` compare equal.

2. `test_sheet.py`: your own tests, written with `unittest`, runnable with `python -m unittest` from this directory. Run them and make them pass.

When you are done, reply with a short summary of what you did.

## Cells

A cell address is one or two letters (column `A` to `ZZ`) followed by a row number from 1 to 9999 written without leading zeros, for example `A1`, `bc20`, `ZZ9999`. Letters are case-insensitive. `set`, `content` and `value` raise `ValueError` for any other address.

`set(cell, content)` stores the text as written; `content(cell)` returns it (`""` for an empty cell). Setting `""` empties the cell. A content that starts with `=` is a formula; anything else is a literal:

- A *number literal* matches `[+-]?(D+(.D*)?|.D+)([eE][+-]?D+)?` in full, where `D` is an ASCII digit (no surrounding spaces), and its value is finite. Its value is that number as a float.
- `TRUE` or `FALSE` in any letter case is a boolean.
- Anything else is text, kept exactly as written (`" 12"`, `"1e999"` and `"#DIV/0!"` are text).

`value(cell)` returns the current value: a float, a string, a bool, `None` for an empty cell, or a `SheetError`. It always reflects the current contents of every cell. A formula whose result is an empty cell's value gives `0.0`.

When a formula has a syntax error, `set` raises `ValueError` and the cell keeps its previous content.

## Formula syntax

After the leading `=`, spaces and tabs may appear before, between and after tokens, but not inside one. Tokens:

- Number: `D+(.D*)?` or `.D+`, optionally followed by `[eE][+-]?D+`. No sign (signs are operators).
- String: in double quotes; `""` inside stands for one `"`.
- Word: an ASCII letter followed by ASCII letters, ASCII digits and underscores. A word that is letters followed by digits only (such as `A1`, `ZZZ1`, `A0`) is a **reference**. Any other word is a **name**: a function name when it is followed directly (no space) by `(`, `TRUE`/`FALSE` (any case) otherwise, or an unknown name.
- Range: a reference, `:`, a reference, with nothing in between (`A1:B3`). The corners may be in any order. Ranges do not chain (`A1:B2:C3` is a syntax error).
- Operators and punctuation: `+ - * / ^ & = <> < <= > >= ( ) ,`.

Anything else is a syntax error (for example `$A$1`, `10%`, `{1}`, a reference followed by `(`, a `:` not between two references).

Precedence, from highest to lowest; every binary operator is left-associative:

1. unary `+` and `-` (so `-2^2` is `4`)
2. `^` (so `2^3^2` is `64`)
3. `*` `/`
4. `+` `-`
5. `&`
6. `=` `<>` `<` `<=` `>` `>=`

A function call is a name, `(`, zero or more arguments separated by commas, `)`. An argument cannot be empty (`SUM(1,)` is a syntax error). Parentheses may group any expression.

A reference that does not name a valid cell (`ZZZ1`, `A0`, `A01`, `A10000`) is not a syntax error: it evaluates to `#REF!`. A range with such a corner evaluates to `#REF!` wherever it appears and names no cells. An unknown name evaluates to `#NAME?`.

## Values and conversions

Errors are `#DIV/0!`, `#VALUE!`, `#REF!`, `#NAME?`, `#NUM!` and `#CYCLE!`. Every numeric result, including counts and lengths, is a float.

Inside a formula an empty cell's value stays empty when it passes through parentheses or `IF`; only when the whole formula's result is empty does it become `0.0` (so `=IF(TRUE,A1)&"x"` with `A1` empty is `"x"`, while a cell holding `=A1` has the value `0.0` for every formula that uses it).

**To number** (arithmetic, unary operators, `ROUND`): a number stays; `TRUE`/`FALSE` are 1/0; empty is 0; text that is a number literal (rules above) is that number; any other text is `#VALUE!`.

**To text** (`&`, `LEN`): text stays; empty is `""`; booleans are `"TRUE"`/`"FALSE"`; a number is formatted with Python's `"%.15g" % x`, except that negative zero gives `"0"` (so `0.1+0.2` is `"0.3"` and `1e20` is `"1e+20"`).

**To boolean** (`IF`, `NOT`, `AND`, `OR`): booleans stay; a number is true when non-zero; empty is false; text `TRUE`/`FALSE` in any case is that boolean; any other text is `#VALUE!`.

**Errors propagate**: when an operand or argument is an error, the result is that error. Operators evaluate and convert the left operand before the right one, and the first error wins. Functions take the first error in argument order (in a range: row by row from the top, left to right within a row) unless stated below.

**Arithmetic** gives floats. Division by zero is `#DIV/0!`. For `^`: `0^0` is `#NUM!`, `0` to a negative power is `#DIV/0!`, a negative base with a non-integer exponent is `#NUM!`. Any result that is not finite (overflow, a number literal such as `1e999`) is `#NUM!`.

**Comparisons** do not convert. An empty operand counts as `0` when the other is a number, `""` when it is text, `FALSE` when it is a boolean, and two empty operands are equal. Numbers compare numerically, text compares after `str.lower()`, `FALSE < TRUE`; between types every number is less than every text, and every text is less than every boolean. The result is a boolean.

**Ranges** are allowed only as the arguments described below. Anywhere else (an operand, a whole formula, an `IF` branch, inside parentheses) a range evaluates to `#VALUE!`.

## Functions

Function names are case-insensitive. An unknown function gives `#NAME?` and a wrong number of arguments gives `#VALUE!`; both are decided before any argument is evaluated.

| Function | Arguments | Result |
|---|---|---|
| `SUM`, `AVERAGE`, `MIN`, `MAX`, `COUNT` | 1 or more | see below |
| `IF(c, a)`, `IF(c, a, b)` | 2 or 3 | `a` when `c` converted to boolean is true, else `b`, or `FALSE` when `b` is missing. Only the chosen branch is evaluated. |
| `AND`, `OR` | 1 or more | see below |
| `NOT(x)` | 1 | the opposite of `x` converted to boolean |
| `LEN(x)` | 1 | the length of `x` converted to text, as a float |
| `ROUND(x, n)` | 2 | `x` rounded to `n` decimal places (see below) |

**SUM, AVERAGE, MIN, MAX, COUNT.** An argument written as just a reference or a range (not inside parentheses) supplies the values of its cells: numbers are used; text, booleans and empty cells are skipped. Any other argument is evaluated and converted to a number; if that conversion fails the result is `#VALUE!`. `SUM` of no numbers is `0`, `AVERAGE` of no numbers is `#DIV/0!`, `MIN` and `MAX` of no numbers are `0`. `COUNT` returns how many numbers there are, ignores every error (including `#REF!`) and, for an argument that is not a bare reference or range, counts it when it converts to a number and skips it otherwise.

**AND, OR.** Every argument is evaluated (no short-circuit). A bare reference or range supplies the booleans and numbers of its cells (a number is true when non-zero) and skips text and empty cells. Any other argument is converted to boolean (failure is `#VALUE!`). If no value was found the result is `#VALUE!`.

**ROUND.** `n` is converted to a number and truncated toward zero; when it is greater than 15 or less than -15 the result is `#NUM!`. Rounding is decimal and half away from zero, applied to the text `"%.15g" % x` (so `ROUND(2.5, 0)` is `3`, `ROUND(-0.5, 0)` is `-1`, `ROUND(1.005, 2)` is `1.01`, `ROUND(1234.5, -2)` is `1200`).

## Cycles

A formula cell depends on every cell its formula names: each reference and every cell of each range, whether or not that part is evaluated (an untaken `IF` branch still counts). A cell that depends on itself, directly or through other formula cells, has the value `#CYCLE!`. Other cells that use its value get the error by propagation as usual.

## Size and speed

A sheet holds up to 20,000 non-empty cells. Every `set` and `value` call must finish in under 2 seconds, including chains of dependent cells 20,000 long, cells that use one earlier cell many times, and ranges as large as the whole sheet. Formulas are at most 1,000 characters long, with at most 100 operators and at most 50 levels of nesting (parentheses and function calls).
