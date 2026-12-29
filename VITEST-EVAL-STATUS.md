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
