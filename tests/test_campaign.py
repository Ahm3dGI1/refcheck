import json
import tempfile
import unittest
from pathlib import Path

from benchmarks.simple_tests.boolean_funcs import greet
from hypothesis import given, settings

from refcheck.campaign.campaign_handler import Campaign, CampaignConfig
from refcheck.generators.input_generation import generate_inputs_strategies


class CampaignTests(unittest.TestCase):
    def test_one_evaluation_returns_and_records_the_same_result(self):
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / "cases.jsonl"
            campaign = Campaign(
                CampaignConfig(
                    original_function_path="benchmarks.comparison_cases:boundary_original",
                    migrated_function_path="benchmarks.comparison_cases:boundary_changed",
                    engine="hypothesis",
                    output_report_path=str(log),
                )
            )

            result = campaign.evaluate_case((0,))
            case = json.loads(log.read_text(encoding="utf-8"))

        self.assertTrue(result.return_diff)
        self.assertEqual(case["return_diff"], result.return_diff)
        self.assertEqual(case["original"]["arguments_before"], [0])
        self.assertIs(case["original"]["value"], True)
        self.assertIs(case["migrated"]["value"], False)


class InputGenerationTests(unittest.TestCase):
    @settings(max_examples=10, database=None, deadline=None)
    @given(inputs=generate_inputs_strategies(greet))
    def test_generated_tuple_includes_the_defaulted_parameter(self, inputs):
        self.assertIsInstance(inputs, tuple)
        name, excited = inputs
        self.assertIsInstance(name, str)
        self.assertIsInstance(excited, bool)
        self.assertEqual(greet(*inputs), f"Hello, {name}" + ("!" if excited else "."))

    def test_missing_annotation_identifies_the_parameter(self):
        def target(quantity: int, price):
            return quantity * price

        with self.assertRaisesRegex(ValueError, "price: missing type annotation"):
            generate_inputs_strategies(target)

    def test_keyword_only_parameters_cannot_be_passed_in_a_positional_tuple(self):
        def target(*, quantity: int):
            return quantity

        with self.assertRaisesRegex(ValueError, "quantity: only fixed positional"):
            generate_inputs_strategies(target)
