import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from refcheck.campaign.campaign_handler import store_configuration
from refcheck.execution.runner import run_hypofuzz
from refcheck.models import ComparisonResults


def print_results(results: dict[str, ComparisonResults]) -> None:
    differences = 0
    incomplete = 0
    for case_name, result in results.items():
        different = result.return_diff or bool(result.mutation_diff)
        if different:
            status = "DIFFERENT"
            differences += 1
        elif result.mutation_diff is None:
            status = "INCOMPLETE"
        else:
            status = "MATCH"
        if result.mutation_diff is None:
            incomplete += 1
            status += " (mutation comparison unavailable)"
        print(f"{case_name}: {status}")
    print(f"Compared {len(results)} cases; {differences} different.")
    if incomplete:
        print(f"Mutation comparison unavailable for {incomplete} cases.")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare two Python functions.")
    parser.add_argument(
        "original_func_path", help="Original module:function or file.py:function"
    )
    parser.add_argument(
        "modified_func_path", help="Migrated module:function or file.py:function"
    )
    parser.add_argument(
        "--output",
        type=Path,
        metavar="PATH",
        help="Write a JSON report (replaces an existing file)",
        default=Path("comparison_report.json"),
    )
    parser.add_argument(
        "--max-cases",
        type=int,
        metavar="INT",
        help="Generation budget (default: 100; cannot be used with --replay)",
    )

    options = parser.parse_args(argv)

    if options.max_cases is not None and options.max_cases < 1:
        parser.error("--max-cases must be positive")

    config = {
        "original_function_path": options.original_func_path,
        "migrated_function_path": options.modified_func_path,
        "output_report_path": str(options.output.resolve()),
        "max_cases": options.max_cases,
    }

    store_configuration(config)

    run_hypofuzz()

    return 0


if __name__ == "__main__":
    sys.exit(main())
