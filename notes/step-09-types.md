# Step 9: Types

Every function in `src/mailroom` has type hints. `uv run pyright` is clean.

The mistake: passing the run date as text.

    count_joined_since(rows, "2026-11-20", 30)

pyright, before anything runs:

    error: Argument of type "Literal['2026-11-20']" cannot be assigned to
    parameter "run_date" of type "date" in function "count_joined_since"

Running it anyway: `TypeError: unsupported operand type(s) for -: 'str' and 'datetime.timedelta'`.

The fix is in the call, not the hint: `date(2026, 11, 20)`. Widening the
hint to `date | str` would hide the bug instead of fixing it.
