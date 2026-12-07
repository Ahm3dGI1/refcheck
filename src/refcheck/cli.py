import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from refcheck.campaign.campaign_handler import store_configuration
from refcheck.checkers.compare import compare
from refcheck.execution.runner import run_hypofuzz
from refcheck.loader.loader import load_function_from_file
from refcheck.models import ComparisonResults
from refcheck.recorder.recording import CaseRecorder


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
        help="Append comparison cases as JSON Lines",
        default=Path("comparison_report.jsonl"),
    )
    parser.add_argument(
        "--engine",
        choices=["hypothesis", "hypofuzz"],
        default="hypofuzz",
        help="Select the input generation engine (default: hypofuzz)",
    )
    parser.add_argument(
        "--max-cases",
        type=int,
        metavar="INT",
        help="Hypothesis generation budget (default: 100)",
    )

    options = parser.parse_args(argv)

    if options.max_cases is not None and options.max_cases < 1:
        parser.error("--max-cases must be positive")

    config = {
        "original_function_path": options.original_func_path,
        "migrated_function_path": options.modified_func_path,
        "output_report_path": str(options.output.resolve()),
        "max_cases": options.max_cases,
        "engine": options.engine,
    }

    store_configuration(config)

    if config["engine"] == "hypofuzz":
        print("Running hypofuzz...")
        run_hypofuzz()

    else:
        print("Running hypothesis...")
        results = compare(
            original_func=load_function_from_file(config["original_function_path"]),
            migrated_func=load_function_from_file(config["migrated_function_path"]),
            max_cases=config["max_cases"] or 100,
        )

        recorder = CaseRecorder(config["output_report_path"])
        for result in results.values():
            recorder.record_case(result.execution_Result_original.arguments, result)
        print_results(results)

    return 0


if __name__ == "__main__":
    sys.exit(main())
