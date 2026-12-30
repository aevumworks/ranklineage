# Forecast roster receipt

A nonempty prediction CSV with the expected number of rows can still contain
the wrong question IDs, and a float conversion can hide a descending quantile.
The ordered columns and question-to-study mapping are declared independently
in a pinned JSON plan. The receipt checks finite bounded decimal strings
without converting them to binary float. It does not score prediction quality
or prescribe quantile levels, interpolation, weighting, or an official contest format.

## Try the synthetic receipt (Python 3.10+, standard library only)

```sh
python3 -B forecast_roster_receipt.py examples/forecast-roster-plan.json examples/forecast-roster-predictions.csv --require-plan-sha256 0c9538a52ebfa8942e014d6d003848eacfb56af8960317c5556d7fe572ef3f85
```

Expected exit 1 and one descending row, despite three expected/observed IDs.
Exit 0 means matching roster and order within this declared schema;
exit 2 means the contract or input could not be evaluated.
On Windows use `py -3` instead of `python3`.

The plan's column order is the approved quantile order. Equal values are
allowed. Missing, unexpected, duplicate IDs and non-finite or non-decimal
values are rejected. The study counts come from the approved roster, not
the observed file. Inputs are read-only; no repair is attempted.

## Why retain decimal order?

A synthetic test used 208 ascending/reversed cases over 13 magnitude orders
and eight adjacent integer gaps. pandas 2.2.3 explicitly parsed float64:
17 of 104 descending cases passed, and 40 of 104 ascending cases were
incorrectly rejected. For example, at 10^17 with gap 1, numeric conversion
in that version returned values in descending order for ascending input.
pandas 3.1.2 explicit float64: 54 false accepts and zero false rejects.
Both native round-trip float64 comparison routes missed 54 descending cases.
Reading lexical strings and comparing Decimal values made zero errors in
both versions. These results are limited to synthetic data and the tested
conversion paths; they do not establish a real forecast failure rate or
a general upstream defect.

Native replay (optional pandas dependency): run
`python3 -B forecast_precision_replay.py` using pandas 2.2.3 or 3.1.2.
The captured outputs are [2.2.3](forecast-precision-223.json) and
[3.1.2](forecast-precision-312.json).
