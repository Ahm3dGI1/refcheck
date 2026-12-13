"""Run all fixed examples from the repository root with python -m benchmarks."""

from benchmarks import comparison_cases, github_cases, search_cases

if __name__ == "__main__":
    for suite in (comparison_cases, search_cases, github_cases):
        comparison_cases.run_cases(suite.CASES)
