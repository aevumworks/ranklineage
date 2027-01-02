# Exact odd-root inequalities need an explicit branch

[SymPy #32241](https://github.com/sympy/sympy/issues/32241)
reports that solving `x**(1/3) + 1 > 0` on the real line can return
EmptySet, despite directly positive values at e.g. x=8. The complex
principal power and real cube root are different operations on
negative real inputs. The intended domain must not be guessed.

For the restricted family `root_n(x) + c op 0`, n an odd integer
3–31, c a bounded rational string, op one of >, >=, <, <=:
the real-root branch is monotone over all reals, so the exact boundary
is (-c)^n. For principal x^(1/n) restricted to real-valued expression
points, intersect that interval with [0,+infinity). Finite endpoints
are retained as exact rational strings. Empty and singleton intervals
and strict/non-strict boundaries are kept distinct. This is an exact
special-family solver, not a symbolic general-purpose solver.

```json
{"degree":3,"offset":"1","op":">","branch":"principal-real-domain"}
```

```sh
python -S -B odd_root_interval.py approved.json --plan-sha256 APPROVED_DIGEST
```

Result: [0,+infinity). Setting branch to `real` gives (-1,+infinity).
Exit 0 means this supported interval was computed (possibly empty);
2 means unsupported or stale input. No expression evaluation or file
writes, no arbitrary user code, and no assumption that a symbolic
solver's printed set is correct.

## Actual SymPy witnesses

SymPy 1.14.0 and 1.15.0rc3 each ran 36 actual solveset calls for
principal power with > and >=, three odd degrees and six rational
offsets. For each solve, nine exact witness points had rational roots.
Each runtime had 18 sets with at least one wrong membership,
99 wrong witness results in total, no undecidable membership.
Nonnegative real power evaluations and actual real_root values on
both positive and negative rational perfect powers independently
matched the explicit branch oracle. This is a counterexample study,
not proof for every other SymPy expression. The pre-release 1.15.0rc3
is identified separately from the stable release.

[1.14.0 actual](odd-root-114-observed.json) ·
[1.15.0rc3 actual](odd-root-115rc3-observed.json).

```sh
python -S -B -m unittest test_odd_root_interval
python -B odd_root_native.py
```
