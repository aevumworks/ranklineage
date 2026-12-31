# Benchmark latency variance is a squared-unit measurement

[ONNX Runtime #35174](https://github.com/microsoft/onnxruntime/issues/35174) asks the maintainers to confirm the intended variance unit. The author offers a fix. This receiver uses an **explicit policy**: positive integer nanosecond samples; population variance in ms²; average and linearly interpolated 90/95/99 percentiles in ms; throughput per batch in items/s. The exact rational reference checks each reported two-decimal field within half a cent, including either exact halfway rounding outcome. This is not a claim that every tool defines its unlabelled variance this way.

```sh
python -S -B latency_report_receipt.py plan.json report.json --plan-sha256 APPROVED_SHA256
```

Plan: `{"latencies_ns":[10000000,30000000],"batch_size":1}`. Capture the actual complete `get_latency_result` output (including `test_times` and its six two-decimal fields). The independent expected mean is 20.00 ms, population variance 100.00 ms², QPS 50.00. Exit 0 agreement, 1 discrepancy, 2 unavailable evidence. No model inference, modifications or live service.

The actual function extracted from the pinned upstream [8a1c963](https://github.com/microsoft/onnxruntime/blob/8a1c963f3afc7e354ab4eaac5141c9537e5a1afb/onnxruntime/python/tools/transformers/benchmark_helper.py) and [789e8ab](https://github.com/microsoft/onnxruntime/blob/789e8aba2d5e5788f8702f2530e2857c0b15eb65/onnxruntime/python/tools/transformers/benchmark_helper.py) source files was byte-identical (SHA-256 `d9a3701e5f548bda8e55bb83922b7249154bd523f1f448d1833700d64af7b274`). Native NumPy 2.3.5 calibration uses 60 invented vectors (five shapes × four scales × three batch sizes), with 45 variance disagreements per commit and no mismatch in the other reported fields. The two-decimal receipt admits the remaining 15 variance fields, including constant inputs and differences below its reporting precision. Replay admits only this source hash and executes just one inspected function, not the full upstream package.

[Native observations](latency-report-observed.json).

```sh
python -S -B -m unittest test_latency_report_receipt
python -B latency_report_native.py /path/to/pinned/benchmark_helper.py
```
