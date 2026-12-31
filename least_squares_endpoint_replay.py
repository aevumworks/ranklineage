"""Native sklearn Lars/least-squares endpoint trials using synthetic integer data."""
import json
from least_squares_endpoint import stationarity


def replay():
    import numpy as np
    import sklearn
    from sklearn.linear_model import Lars
    cases = []
    for intercept in (False, True):
        lars_failed = oracle_failed = rank_failed = coefficient_different = disagreement = 0
        for seed in range(150):
            rng = np.random.default_rng(seed)
            X = rng.integers(-9, 10, (30, 8))
            y = rng.integers(-20, 21, 30)
            design = np.column_stack((X, np.ones(len(y)))) if intercept else X
            oracle, _, rank, _ = np.linalg.lstsq(design.astype(float), y.astype(float), rcond=None)
            if rank != design.shape[1]:
                rank_failed += 1
                continue
            m = Lars(n_nonzero_coefs=8, fit_intercept=intercept).fit(X, y)
            args = (X.tolist(), y.tolist())
            reference = stationarity(*args, [str(float(v)) for v in oracle[:8]],
                                     intercept=str(float(oracle[-1])) if intercept else None)
            actual = stationarity(*args, [str(float(v)) for v in m.coef_],
                                  intercept=str(float(m.intercept_)) if intercept else None)
            oracle_failed += not reference["stationary_within_tolerance"]
            bad = not actual["stationary_within_tolerance"]
            lars_failed += bad
            different = not np.allclose(m.coef_, oracle[:8], atol=1e-7, rtol=1e-7)
            if intercept:
                different |= not np.isclose(m.intercept_, oracle[-1], atol=1e-7, rtol=1e-7)
            coefficient_different += different
            disagreement += bool(different) != bad
        cases.append({"fit_intercept": intercept, "attempts": 150, "rank_failures": rank_failed,
                      "lars_failed_stationarity": int(lars_failed), "reference_failed_stationarity": int(oracle_failed),
                      "coefficient_different": int(coefficient_different), "criterion_disagreement": int(disagreement)})
    return {"sklearn": sklearn.__version__, "numpy": np.__version__, "cases": cases}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True))
