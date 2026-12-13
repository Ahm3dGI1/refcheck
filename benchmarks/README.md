# refcheck benchmarks

Run `python -m benchmarks` from the repository root to compare all fixed inputs.
`python -m benchmarks.comparison_cases` still runs just the original small cases.

The fixed inputs show whether refcheck recognizes a known difference. To measure
whether an engine can *discover* it, give the engine only the two functions.
For instance, run this in PowerShell with the project environment active.

```powershell
$env:CONFIG_FILE_PATH = (New-TemporaryFile).FullName
python -m refcheck.cli benchmarks.search_cases:stock_original benchmarks.search_cases:stock_migrated --engine hypofuzz --output stock.jsonl
```

Press Ctrl+C to stop HypoFuzz. For a bounded run, use `--engine hypothesis --max-cases 100`
and a fresh output file. Each pair below uses the suffixes `_original` and `_migrated`.

## Search cases

| Pair in `benchmarks.search_cases` | What to look for |
|---|---|
| `delivery` | Free shipping starts at exactly 12,475 cents after credit. Try a total of 12,500 and a credit of 25. |
| `stock` | With 3 units and orders of `[2, 2]`, both calls raise the same error. Only the second removes the first order. |
| `label` | Lowercasing and case folding agree on ASCII but differ on `Straße`. |
| `unique` | Both implementations preserve the first occurrence of each integer. This is a control for false positives. |

## Cases from GitHub

These are small, dependency-free reproductions of the linked changes. Each
models a specific behavior. The functions do not run historical library releases.
Some changes were intentional, so a difference alone does not identify a bug.

| Pair in `benchmarks.github_cases` | Scope and upstream change |
|---|---|
| `floatformat` | [Django](https://github.com/django/django/commit/3cf907c20c4f4d94f649fbb93a006af5c61b30b8) removed the minus sign from values rounded to zero. This version uses finite floats and up to six decimal places, without localization. |
| `grouped` | [CPython](https://github.com/python/cpython/commit/e01eeb7b4b8d00b9f5c6acb48957f46ac4e252c0) changed the return type for a single observation. Pass that integer directly. Python considers `7` and `7.0` equal, while converting `2**53 + 1` loses precision. |
| `wrap` | [CPython](https://github.com/python/cpython/commit/1c598e04361dbfc9cf465f3a02f83715c11b028c) fixed a trailing space before a long word. Only the first line is modeled. |
| `quote` | [Werkzeug](https://github.com/pallets/werkzeug/commit/c9dbfd15afe191f3637ef309cfb84ad9533c5360) began quoting empty header values. This pair accepts strings with default quoting options. |
| `partial_product` | [more-itertools](https://github.com/more-itertools/more-itertools/commit/2d43036d0c6b4b5ec3a833ac9a42a8cb235d62df) changed results for zero groups, a single group and empty groups. This pair takes a nested list and materializes both outputs. |
| `exactly_n` | [more-itertools](https://github.com/more-itertools/more-itertools/commit/adeda34bd11ff636f5f19238cf422a73e1455483) returns `False` for negative counts. The old implementation raises below `-1`. |
| `unique_everseen` | [more-itertools](https://github.com/more-itertools/more-itertools/commit/ad385b3aae0923daacc85fe2928fdbe872720e8a) simplified deduplication. This control uses nested lists and the default key. |
