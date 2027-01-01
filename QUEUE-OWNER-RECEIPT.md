# Queue selection and user bookkeeping are different contracts

[Linkwarden #2001](https://github.com/linkwarden/linkwarden/issues/2001)
reports an extra per-user existence query in the archive/AI-tagging
batch scheduler. The reporter is preparing an upstream patch.
This independent research examines what the returned user roster
means even when the returned link IDs are unchanged.

The replay takes one fixed SHA-pinned upstream TypeScript file,
extracts only the ordinary `pickInTurns` selection function, and
executes it against an invented in-memory database stand-in. A local
illustrative candidate removes the prefetch and returns the initially
listed users; it is **not the reporter's actual patch**. We do not
execute the surrounding worker, any user updates, billing rules,
real account operations or live databases.

| Bounded invented case | Original mock queries | Illustrative candidate | Returned links |
| --- | ---: | ---: | --- |
| Five balanced users, five slots | 11 | 6 | Same order |
| 25 balanced users, 25 slots | 51 | 26 | Same order |
| Uneven queues | 12 | 9 | Same order |
| First queue empties after listing users | 12 | 9 | Same order |
| First queue empties before first pick | 12 | 9 | Same order |

At 25 users, the mock link rows read fell from 650 to 25. These
are calls and result rows of the stand-in, not SQL round trips,
timings or proof of production behavior. In the after-list case,
the original returned user roster was [2,3] while the illustrative
candidate returned [1,2,3]; selected owners were [2,3]. In the
before-pick case, both returned [1,2,3] while selected owners were
[2,3]. These are explicit scripted queue changes, not evidence of
a real service race or a claim which bookkeeping policy is correct.

## Offline review of the selected owner contract

```sh
python -S -B -m unittest test_queue_owner_receipt
```

The tests read the [actual mock trace](linkwarden-queue-observed.json)
with its SHA pin and compare returned user IDs against independently
joined selected link owners. A project should explicitly choose the
intended policy before deciding if differing rosters are acceptable.

To verify your own already-approved local observation:

```sh
python -S -B queue_owner_receipt.py plan.json actual.json --plan-sha256 SHA256
```

Plan fields: `listed_users` (unique user IDs), `links` (unique
`{"id":10,"owner":1}` source link identities), `max_links`, and
`policy` equal to either `picked_owners` or `listed_users`.
Actual fields: `picked_ids` and `user_ids`. The receipt verifies
the limit, link identity/owner membership and required user roster.
It does not implement a scheduler, infer fairness over time,
update timestamps, validate permissions, or execute a database query.
Exit 0 matches, 1 differs, 2 unavailable/invalid. Inputs unchanged.

Native replay (Node 24; only the pinned source file is accepted):
```sh
curl -fLsS https://raw.githubusercontent.com/linkwarden/linkwarden/3299696aadd67a1c17f7a1ae07690e3d75bfe540/apps/worker/lib/getLinkBatchFairly.ts -o source.ts
node linkwarden_queue_replay.mjs source.ts
```

This does not call Linkwarden or provide an upstream fix.
