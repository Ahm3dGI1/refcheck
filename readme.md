# refcheck

Compare two Python functions on the same arguments. refcheck checks what
each function returns or raises and what happens to its arguments.

## Run the examples

Use Python 3.11 or newer. From the repository root in PowerShell, run

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -e .
python -m benchmarks.comparison_cases
```

Look for these two examples in the output.

```text
boundary regression
  (-1,)  MATCH
  (0,)  DIFFERENT (outcome)
  (1,)  MATCH

argument mutation
  ({},)  MATCH
  ({'count': 0},)  DIFFERENT (arguments)
```

The first pair disagrees only at zero, where `>= 0` and `> 0` give different
answers. In the second pair, both functions return `0`. One reads the
`count` key with `get` and the other removes it with `pop`.

## Compare one case in Python

```python
from benchmarks.simple_tests.mutation_funcs import sort_copy, sort_in_place
from refcheck.checkers.compare import compare

values = [3, 1, 2]
result = compare(sort_copy, sort_in_place, (values,))

print(result.return_diff)  # False
print(result.mutation_diff[0]["original_value"])  # [3, 1, 2]
print(result.mutation_diff[0]["migrated_value"])  # [1, 2, 3]
print(values)  # [3, 1, 2]
```

`compare()` takes one tuple of positional arguments and returns one
`ComparisonResults`. The comma in `(values,)` passes the whole list as one
argument. Use `()` for no arguments or `(4.0, 2.0)` for two arguments.

Each function receives a separate deep copy. `return_diff` covers unequal
returns, a return versus an exception, and differences in exception type or
message. `mutation_diff` compares the final arguments by position. An empty
dictionary means the final values match, even if both functions changed them.

To measure the same case, use `compare_with_performance()` from
`refcheck.checkers.compare`. After the initial comparison, it calls each
function `num_executions` more times (default 1,000). `performance_original`
and `performance_migrated` give the average seconds per call, excluding
argument copying. If either initial call raises, both timings are `None`.

## Generate cases from the CLI

Pass the original function first and the migrated function second. Each
reference can be `module:function` or `.\path\file.py:function`.
The CLI generates argument tuples from the original
function's type annotations. Both functions must accept the same positional
call. Generation supports fixed positional parameters, including those with
defaults.

The CLI overwrites `config.json` in the current directory unless you set
`CONFIG_FILE_PATH`. The following example uses a separate temporary file
and requests up to three cases from Hypothesis.

```powershell
$env:CONFIG_FILE_PATH = (New-TemporaryFile).FullName
python -m refcheck.cli benchmarks.comparison_cases:double_original benchmarks.comparison_cases:double_changed --engine hypothesis --max-cases 3 --output cases.jsonl
```

Hypothesis records differences and continues through its budget (default
100 examples). HypoFuzz, the default engine, uses coverage to explore
inputs and treats differences as test failures. Use **Ctrl+C** to stop it.
`--max-cases` only applies to Hypothesis.

```powershell
python -m refcheck.cli benchmarks.comparison_cases:boundary_original benchmarks.comparison_cases:boundary_changed --engine hypofuzz --output boundary.jsonl
```

### Read the log

The recorder appends one JSON object per evaluated case. Use a fresh output
path for each run because numbering restarts at `case_1`. HypoFuzz can
repeat an input while reproducing or simplifying a failure.

```powershell
Get-Content .\cases.jsonl -Tail 1 | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

`original` and `migrated` contain the arguments before and after each call
and either a return value or an exception. A case is `different` if either
check finds a difference. Otherwise it is `match` if both checks completed
or `incomplete` if mutation data is missing.

## Limits

Use synchronous functions with arguments and returns that support deep
copying. refcheck compares final values, so it misses changes that a function
undoes before returning. It runs both functions in the same process. Globals,
files and databases can affect the second call and are outside the comparison.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The CLI tests use temporary directories. The HypoFuzz tests exercise the
comparison assertions with known inputs without starting a dashboard.
