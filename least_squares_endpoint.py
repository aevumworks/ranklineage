"""Exact rational stationarity receipt for bounded integer regression inputs."""
import re
from fractions import Fraction

_DECIMAL = re.compile(r"-?[0-9]{1,16}(?:\.[0-9]{1,30})?(?:[eE][+-]?[0-9]{1,2})?\Z")


def decimal(value):
    if type(value) is not str or not _DECIMAL.fullmatch(value):
        raise ValueError("bounded decimal string required")
    return Fraction(value)


def stationarity(rows, targets, coefficients, *, intercept=None, tolerance="1e-8"):
    """Check normalized normal-equation residuals, not general model quality.

    X and y are explicit bounded integer vectors, coefficients are decimal
    strings, and intercept=None means the through-origin objective. A passing
    approximate condition does not prove unique coefficients or good conditioning.
    """
    if type(rows) is not list or not 1 <= len(rows) <= 512:
        raise ValueError("1..512 integer rows required")
    if type(coefficients) is not list or not 1 <= len(coefficients) <= 32:
        raise ValueError("1..32 coefficients required")
    p = len(coefficients)
    if type(targets) is not list or len(targets) != len(rows):
        raise ValueError("one target per row required")
    def integer(v):
        return type(v) is int and abs(v) <= 10**9
    if any(type(r) is not list or len(r) != p or not all(integer(v) for v in r) for r in rows) or not all(integer(v) for v in targets):
        raise ValueError("bounded integer matrix and target required")
    beta = [decimal(v) for v in coefficients]
    b = Fraction(0) if intercept is None else decimal(intercept)
    tol = decimal(tolerance)
    if not 0 <= tol <= 1:
        raise ValueError("tolerance must be between zero and one")
    predictions = [b + sum(x * w for x, w in zip(row, beta)) for row in rows]
    residuals = [q - y for q, y in zip(predictions, targets)]
    columns = list(zip(*rows))
    if intercept is not None:
        columns.append((1,) * len(rows))
    failed = []
    for j, col in enumerate(columns):
        gradient = sum(x * d for x, d in zip(col, residuals))
        scale = max(Fraction(1), sum(abs(x) * max(abs(q), abs(y)) for x, q, y in zip(col, predictions, targets)))
        if abs(gradient) > tol * scale:
            failed.append(j)
    return {"stationary_within_tolerance": not failed, "failed_gradient_indices": failed,
            "intercept_checked": intercept is not None, "dimensions": [len(rows), p]}
