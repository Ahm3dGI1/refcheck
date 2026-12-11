import json
import os
import runpy
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from refcheck.cli import main


class FuzzCampaignTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.config = Path(directory.name) / "campaign.json"
        self.log = Path(directory.name) / "cases.jsonl"

    def run_cases(self, arguments, inputs):
        # Load the real adapter at launch time, but feed it known cases instead
        # of starting an open-ended worker and a dashboard.
        def run_adapter():
            module = runpy.run_module("refcheck.exposed_module")
            check = module["test_comparison"].hypothesis.inner_test
            for args in inputs:
                check(inputs=args)

        with (
            patch.dict(os.environ, CONFIG_FILE_PATH=str(self.config)),
            patch("refcheck.cli.run_hypofuzz", side_effect=run_adapter),
            redirect_stdout(StringIO()),
        ):
            main([*arguments, "--output", str(self.log)])

    def test_default_engine_records_the_boundary_case_before_raising(self):
        targets = [
            "benchmarks.comparison_cases:boundary_original",
            "benchmarks.comparison_cases:boundary_changed",
        ]
        with self.assertRaisesRegex(AssertionError, "Different outcomes"):
            self.run_cases(targets, [(1,), (0,)])

        lines = self.log.read_text(encoding="utf-8").splitlines()
        passing, failing = map(json.loads, lines)
        self.assertEqual(passing["status"], "match")
        self.assertEqual(passing["original"]["arguments_before"], [1])
        self.assertEqual(failing["status"], "different")
        self.assertEqual(failing["original"]["arguments_before"], [0])
        self.assertIs(failing["original"]["value"], True)
        self.assertIs(failing["migrated"]["value"], False)

    def test_equal_returns_still_fail_when_only_one_function_sorts_in_place(self):
        arguments = [
            "benchmarks.simple_tests.mutation_funcs:sort_copy",
            "benchmarks.simple_tests.mutation_funcs:sort_in_place",
            "--engine",
            "hypofuzz",
        ]
        with self.assertRaisesRegex(AssertionError, "Argument comparison"):
            self.run_cases(arguments, [([2, 1],)])

        case = json.loads(self.log.read_text(encoding="utf-8"))
        self.assertEqual(case["status"], "different")
        self.assertFalse(case["return_diff"])
        self.assertEqual(case["original"]["arguments_after"], [[2, 1]])
        self.assertEqual(case["migrated"]["arguments_after"], [[1, 2]])
