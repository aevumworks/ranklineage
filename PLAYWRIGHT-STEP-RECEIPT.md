# A green test does not prove complete step evidence

A JSON test report can say a test passed while omitting explicit steps from
its lifecycle. This receipt compares a separately approved ordered roster of
fully-qualified step title paths with the native reporter tree. It preserves
nested path identity and multiplicity, reports missing and extra paths, compares
ordering separately, and requires a passed result. It is limited to one
project, one attempt per test, and unique test titles; a retry or ambiguous
identity is rejected rather than merged. No browser or target website is used.

```sh
node playwright_step_receipt.mjs plan.json reporter.json PLAN_SHA256
node --test playwright_step_receipt.test.mjs
```

Plan: array of `{id,steps}`, with id the unique test title and steps the
ordered arrays of explicit step titles, e.g.
`[["setup"],["body"],["body","nested"],["cleanup"]]`.
Second input is Playwright JSON reporter output, bounded to 4 MiB per file.
Exit 0 matches, 1 incomplete/different evidence, 2 unsupported or invalid.
The independent plan must not be derived from the report under review.
This verifies reported explicit steps, not actual test effects or quality.

## Native local test-runner evidence

Motivated by [Playwright #45223](https://github.com/microsoft/playwright/issues/45223).
Using @playwright/test 1.65.1 and 1.66.1, three fictional local tests use 11
explicit steps: a body-only control, before/after hooks, and fixture setup/
teardown, including nested steps. A separately written local journal records
every explicit callback entry and matches the approved plan. Both native
runners exit 0 and report three passed tests; the body control has all three
steps, but hooks and fixtures each omit three (including nested steps).
The native JSON reporter contains five of eleven steps in both versions.

Replay without browser installation:
```sh
npm install --ignore-scripts --no-audit --no-fund @playwright/test@1.66.1
node playwright_step_native.mjs node_modules/@playwright/test
```

The runner creates only local temporary synthetic tests, a trace and JSON
report, with one worker and no retries. No third-party websites, real checkout
operations or accounts are involved. This is a reporter acceptance witness,
not a fix to Playwright.
