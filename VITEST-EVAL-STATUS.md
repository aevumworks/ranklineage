# Skipped tests are not failed attempts

[Gemini CLI #31152](https://github.com/google-gemini/gemini-cli/issues/31152)
reports skipped tests being counted as failures. We run the actual
Vitest 3.2.4 JSON reporter and the actual pinned Gemini CLI
[reporting functions](https://github.com/google-gemini/gemini-cli/blob/65067659da4db7a7f354379b7aa118b3cf2b749a/scripts/utils/eval-report.ts)
with five fictional suites. No AI calls are made.

* Pass + skip + todo: legacy 1/3 and two failures; actual one attempt, one
  pass, zero failed, one skipped, one todo; executed pass rate 100%,
  not full-suite success.
* Pass + failure + skip: legacy two failures; one real failure, two
  attempts and 50% executed pass rate.
* All skipped/todo: zero attempts, pass rate undefined, not 0% or 100%.
* Two suites in one file with the same leaf title: legacy one unique case,
  actual two distinct assertion identities.
* Failed beforeAll: one skipped assertion, no attempt, failed file
  without a failed assertion. The report must not be declared successful.

The separate standard-library receiver checks explicit assertion status,
file, ancestor titles and title, reconciliation against report-wide test
counts, and a failed file even when no assertion failed. It refuses
ambiguous identities and unsupported statuses. Suite counters may include
nested suites, so failed file count is deliberately reported separately.
It reports the exact fraction among attempted assertions (null for zero),
skip/todo, and full execution pass as separate quantities.

```sh
python -S -B vitest_eval_receipt.py report.json --report-sha256 APPROVED_SHA256
```

Exit 0 indicates a readable reconciled report, **not** a successful test
run. Exit 2 means unavailable/inconsistent. Use the explicit result
fields for an acceptance policy. Original test data, logs and titles
are not printed or altered. This does not reconstruct missing test
inventory, benchmark success from an untrusted report, or infer retries.

[Native observations](studies/vitest-eval-status/observed.json) show the
five actual runs. The study pins the upstream source SHA-256 and locks
the native reporter dependency; replay is independent, not an upstream
PR or a full Gemini CLI run.

## A 100% executed pass rate is not a complete test inventory

A second real Vitest 3.2.4 experiment declares four tests (three required
to execute, one approved skip) in two files. All three runs exit zero
and report an executed pass rate of 100%. The full run attempts all
three required tests; file filtering omits two planned identities
(including one required test), and name filtering retains all four
assertion records but skips two required tests.

Even `vitest list --json` includes only three runnable entries in this
fixture, omitting the explicitly skipped test. Therefore the checker
requires an independently approved **structured** inventory, not the
list output of the same potentially filtered run. Each entry contains
a literal relative POSIX file, structured ancestorTitles array, title
and explicit execute/skip/todo policy.

```sh
python -S -B vitest_inventory_receipt.py plan.json report.json --plan-sha256 PLAN_SHA --report-sha256 REPORT_SHA --report-root ABSOLUTE_ROOT
```

The checker lexically associates absolute report files under the supplied
root (POSIX or Windows paths; no report-derived files are opened),
checks both pins, compares identities and approved policies, then
requires every required test to pass and the actual report to succeed.
Exit 0 accepted, 1 differs or failed, 2 unavailable. A coherent report
without an approved inventory is not complete evaluation evidence.
No test execution is initiated by the checker.
[Actual inventory experiment](studies/vitest-eval-status/inventory-observed.json).

## A final pass does not prove that the first attempt passed

A third real Vitest 3.2.4 experiment runs five fictional single-test
suites. The test body writes a separate ordered record of each known
synthetic outcome; it is not a generic runner trace. All of the stable,
retry-once, retry-twice and repeat-pass cases report a single passing test
with zero failures and exit 0. Their selected JSON summary fields are
identical, with no `retryCount` or `repeatCount` on the recorded assertion.
They had different actual body execution histories:

| Native control | Report passed/failed | Observed body attempts | Failed body attempts |
| --- | ---: | ---: | ---: |
| Stable first pass | 1 / 0 | 1 | 0 |
| Pass after one retry | 1 / 0 | 2 | 1 |
| Pass after two retries | 1 / 0 | 3 | 2 |
| Exhausted retries | 0 / 1 | 3 | 3 |
| Explicit repeats, all pass | 1 / 0 | 3 | 0 |

This is not a claim that Vitest's final-test report is wrong. The final
outcome is a different metric from first-attempt reliability or the
number of measurements. If a benchmark requires one execution and no
failed attempts, it needs an independently observed attempt record.

[Measured fixture output](studies/vitest-eval-status/retry-observed.json)
contains the final report projection and separately captured body trace.
For the explicit one-attempt policy in the repository, review an observed
case with Python 3.10+, no package installation:

```sh
python -S -B vitest_attempt_receipt.py studies/vitest-eval-status/attempt-strict-plan.json studies/vitest-eval-status/retry-observed.json --case retry_once --plan-sha256 PLAN_SHA --observation-sha256 OBSERVATION_SHA
```

Supply the approved plan and observation digests. Exit 0 accepts the
explicit attempt policy and terminal success; 1 records a policy or
terminal failure; 2 means unavailable or inconsistent evidence. The
receipt records first and final success, count and exact pass fraction.
A policy allowing two failures and three total attempts can accept the
retry-twice case; an exact three-attempt/no-failure policy can accept the
repeat case. These conditions are not inferred from the final report.

The receipt is scoped to this captured **single synthetic assertion body**
trace with ordered complete observations and the selected terminal JSON
summary. It does not infer arbitrary hook runs, retry configuration,
missing body traces, runner crashes, per-attempt timing, or trusted
provenance of an independently provided observation. For a real benchmark
provide an approved attempt-recording method and inventory separately.
To repeat the actual native reporter in the development source:

```sh
npm ci --ignore-scripts --prefix studies/vitest-eval-status
node studies/vitest-eval-status/retry-replay.mjs
python -S -B -m unittest test_vitest_attempt_receipt
```

The replay never invokes a model or a service and uses only invented test
fixtures in a temporary directory. Native cross-platform CI compares
fresh report projections and traces, not timing.
