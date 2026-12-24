# First fan data logger · 20 December

These are the earlier K-format firmware, command-line study and negative fixtures. Use the [current station](../README.md) for a new demonstration. Both implementations import the same gateway code from this repository. Keep the examples synthetic and the two recording directories separate.

From the repository root with the bench dependencies installed, enter this directory and run the tests.

```sh
cd bench/legacy
python test_bench.py
python bench.py --help
```

The original sketch uses amps and device milliseconds. The new one uses milliamps and the conversion count. Only the new station understands both. The serial protocol is documented in the current guide. The headers in `host_check` are test doubles for the first sketch. The lab template and comparison tool are for the independent-reference experiment only.
