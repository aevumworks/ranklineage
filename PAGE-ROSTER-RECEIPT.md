# Page roster receipt

A successful table request and correct total row count do not prove that
pagination delivered every record once. The independent acceptance contract
is an approved ordered string-ID roster and page limit. Record each fetched
page as {"offset":0,"total":3,"ids":["A","B"]}; offsets are zero-based.

```sh
python -S -B page_roster_receipt.py plan.json delivery.json --require-plan-sha256 APPROVED_SHA256
```

For plan {"ids":["A","B","C"],"limit":2}, delivering A,B at offset 0
and A at offset 2 returns review: 3 rows and total 3, but C missing and A
duplicated. The command reports missing/extra offsets, incorrect ordered
page identities, totals, duplicates and unexpected IDs. Exit 0 exact,
1 mismatch, 2 incomplete/invalid contract. An empty roster expects one
empty page at offset 0; page responses may arrive in any order. It performs
no requests, reads bounded explicit files, and does not log other record data.
Pin the plan from a trusted independent source, not the same page results.

## Actual SQLAlchemy study

[Calibre-Web issue 3807](https://github.com/janeczku/calibre-web/issues/3807)
reports duplicate books across pages sorted on many-to-many names.
The [routing code](https://github.com/janeczku/calibre-web/blob/c9b2e58/cps/web.py#L866-L882)
and [paging code](https://github.com/janeczku/calibre-web/blob/c9b2e58/cps/db.py#L884-L901)
join related records before limiting ORM entities.

Using a synthetic 30-book SQLite database with zero to three labels per
book, we independently replayed this query shape in SQLAlchemy 1.4.54 and
2.0.46. Each version ran 16 complete page batches: two label types, both
sort directions, four page limits. All 16 old batches differed from the
approved roster despite total=30. Across these batches 156 expected IDs were
missing and 114 repeated-ID observations occurred. Group first, then order
one selected label per ID and break ties by ID: all 16 matched the independent
Python order. Explicit alternative policy: min label ascending / max label
descending, no-label records last, ID ascending ties. This is not a proposed
Calibre-Web sort policy or deployed server reproduction; actual author/series
ordering and filters are outside this experiment.

```sh
python -m pip install SQLAlchemy==2.0.46
python -B page_roster_native.py
python -S -B -m unittest test_page_roster_receipt
```

The [native observations](page-roster-observed.json) are identical for both
tested versions. The acceptor itself is standard-library only.

## Try an actual captured page batch without SQLAlchemy

The pinned 30-book trial was exported from both native versions with identical
values. It includes the independent ordered plan and two actual ORM page
rosters (seven books per requested page). No media or real account data.

```sh
python -S -B page_roster_receipt.py examples/page-roster/plan.json examples/page-roster/grouped.json --require-plan-sha256 67b8e26b328066ca7223142cb12b0c99d6c18d0ef8515d7cb8fd432335e1b33e
```

Replace grouped.json with legacy.json to inspect the missing and repeated IDs.
Run page_roster_native.py --trial to regenerate the three rosters.
