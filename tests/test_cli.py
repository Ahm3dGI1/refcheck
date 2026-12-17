import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from benchmarks.simple_tests.mutation_funcs import sort_copy, sort_in_place

from refcheck.checkers.compare import compare
from refcheck.cli import print_results
from refcheck.models import ComparisonResults, ExecutionResult

BENCHMARK = Path(__file__).resolve().parents[1] / "benchmarks" / "comparison_cases.py"


class CliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.workdir = Path(directory.name)
        self.config = self.workdir / "config.json"

    def run_cli(self, *arguments):
        return subprocess.run(
            [sys.executable, "-m", "refcheck.cli", *arguments],
            cwd=self.workdir,
            env={**os.environ, "CONFIG_FILE_PATH": str(self.config)},
            capture_output=True,
            text=True,
            check=False,
            timeout=20,
        )

    def run_comparison(self, migrated, *options):
        return self.run_cli(
            f"{BENCHMARK}:double_original",
            f"{BENCHMARK}:{migrated}",
            "--engine",
            "hypothesis",
            *options,
        )

    def test_equivalent_functions_write_matches_to_the_default_log(self):
        process = self.run_comparison("double_equivalent", "--max-cases", "1")

        self.assertEqual(process.returncode, 0, process.stderr)
        log = self.workdir / "comparison_report.jsonl"
        case = json.loads(log.read_text(encoding="utf-8"))
        self.assertEqual(case["name"], "case_1")
        self.assertEqual(case["status"], "match")
        self.assertEqual(case["original"], case["migrated"])

    def test_each_difference_records_the_input_and_both_returns(self):
        log = self.workdir / "changed cases.jsonl"
        process = self.run_comparison(
            "double_changed", "--max-cases", "3", "--output", str(log)
        )

        self.assertEqual(process.returncode, 0, process.stderr)
        lines = log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 3)
        for index, line in enumerate(lines, start=1):
            case = json.loads(line)
            with self.subTest(case=case["name"]):
                self.assertEqual(case["name"], f"case_{index}")
                original = case["original"]
                migrated = case["migrated"]
                (value,) = original["arguments_before"]
                self.assertEqual(migrated["arguments_before"], [value])
                self.assertEqual(original["value"], value * 2)
                self.assertEqual(migrated["value"], value * 2 + 1)
                self.assertEqual(case["status"], "different")
                self.assertTrue(case["return_diff"])
                self.assertEqual(case["mutation_diff"], {})

    def test_new_run_appends_without_replacing_previous_cases(self):
        log = self.workdir / "cases.jsonl"
        options = ("--max-cases", "1", "--output", str(log))
        for target in ("double_equivalent", "double_changed"):
            process = self.run_comparison(target, *options)
            self.assertEqual(process.returncode, 0, process.stderr)

        lines = log.read_text(encoding="utf-8").splitlines()
        self.assertEqual(
            [json.loads(line)["status"] for line in lines], ["match", "different"]
        )

    def test_invalid_budget_does_not_overwrite_existing_config(self):
        self.config.write_text("{}", encoding="utf-8")
        for budget in ("0", "-1"):
            with self.subTest(budget=budget):
                process = self.run_comparison("double_changed", "--max-cases", budget)
                self.assertEqual(process.returncode, 2)
                self.assertIn("--max-cases must be positive", process.stderr)
                self.assertEqual(self.config.read_text(encoding="utf-8"), "{}")

    def test_missing_output_directory_fails_the_run(self):
        process = self.run_comparison(
            "double_equivalent", "--max-cases", "1", "--output", "missing/cases.jsonl"
        )
        self.assertNotEqual(process.returncode, 0)
        self.assertIn("cases.jsonl", process.stderr)

    def test_missing_function_prints_usage(self):
        process = self.run_cli()
        self.assertEqual(process.returncode, 2)
        self.assertIn("usage:", process.stderr)
        self.assertIn("original_func_path", process.stderr)
        self.assertIn("migrated_func_path", process.stderr)


class ConsoleSummaryTests(unittest.TestCase):
    def test_summary_counts_both_matching_and_different_returns(self):
        def identity(value):
            return value

        results = {
            "positive": compare(identity, abs, (1,)),
            "negative": compare(identity, abs, (-1,)),
        }
        output = StringIO()
        with redirect_stdout(output):
            print_results(results)

        self.assertIn("positive: MATCH", output.getvalue())
        self.assertIn("negative: DIFFERENT", output.getvalue())
        self.assertIn("Compared 2 cases; 1 different.", output.getvalue())

    def test_mutation_only_difference_is_reported(self):
        result = compare(sort_copy, sort_in_place, ([2, 1],))
        output = StringIO()
        with redirect_stdout(output):
            print_results({"unsorted": result})

        self.assertIn("unsorted: DIFFERENT", output.getvalue())
        self.assertIn("1 different.", output.getvalue())

    def test_unknown_mutations_do_not_print_match(self):
        result = ComparisonResults(
            ExecutionResult(arguments=(1,)),
            ExecutionResult(arguments=(1,)),
            False,
            None,
            None,
        )
        output = StringIO()
        with redirect_stdout(output):
            print_results({"case": result})

        self.assertIn("case: INCOMPLETE", output.getvalue())
        self.assertIn("mutation comparison unavailable", output.getvalue())
        self.assertNotIn("MATCH", output.getvalue())

    def test_return_difference_is_reported_with_unknown_mutations(self):
        result = ComparisonResults(
            ExecutionResult(arguments=(1,), value=1),
            ExecutionResult(arguments=(1,), value=2),
            True,
            None,
            None,
        )
        output = StringIO()
        with redirect_stdout(output):
            print_results({"case": result})

        self.assertIn("case: DIFFERENT", output.getvalue())
        self.assertIn("mutation comparison unavailable", output.getvalue())
