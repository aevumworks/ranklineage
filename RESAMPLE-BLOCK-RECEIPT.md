# Detect exact repeated resampling blocks

Parallel work can report 2,048 draws while actually repeating the same
512-draw block four times. An explicitly declared **distinct-block**
experiment must not count that as four independent worker results.

The read-only receiver `resample_block_receipt.py plan.json observed.json`
matches a caller-approved worker roster, expected draw count and context
hash, and groups equal full-block hashes. Exit 0 means all declared block
digests are present and distinct; 1 means a duplicate, missing, or
mismatched worker; 2 means invalid input. Digest collection must occur
on the complete ordered draw arrays at the producer. The caller must
define the common context (dataset, sampling semantics, encoding and
shape) independently, not infer it from results. Distinct block hashes
do not prove independence or rule out partial overlaps. Intentionally
shared draws for paired experiments are not subject to a distinct-block
contract.

Actual NumPy 2.3.5, 40 seed groups × two configurations × four process
workers, 512 bootstrap draws of 80 invented squared integer values per
worker. Repeated seed construction produces just one distinct full
block in every group; child SeedSequence.spawn produces four distinct
blocks in every group. Both report 2,048 draws. Across those 40 groups,
the RMSE of estimated bootstrap mean relative to its known input mean
was 8.279538 versus 4.611762, respectively (1.80× in this example,
not a universal uncertainty multiplier).

`python -B resample_block_native_replay.py` runs the actual process
experiment, checks the receiver for each of its 80 records, and prints
the reproducible [capture](resample-block-observed.json).
`python -S -B -m unittest test_resample_block_receipt` uses no NumPy.
