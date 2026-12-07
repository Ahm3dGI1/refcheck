from hypothesis import given, settings

from refcheck.campaign.campaign_handler import load_configuration
from refcheck.checkers.compare import compare
from refcheck.generators.input_generation import generate_inputs_strategies
from refcheck.loader.loader import load_function_from_file
from refcheck.recorder.recording import CaseRecorder

config = load_configuration()
original = load_function_from_file(config["original_function_path"])
migrated = load_function_from_file(config["migrated_function_path"])
recorder = CaseRecorder(config["output_report_path"])


@settings(deadline=None)
@given(inputs=generate_inputs_strategies(original))
def test_comparison(inputs):
    results = compare(
        original,
        migrated,
        input_data={"Hypofuzz_case": list(inputs)},
    )

    for case_name, result in results.items():
        recorder.record_case(inputs, result)
        assert not result.return_diff, (
            f"Different outcomes in {case_name!r}, inputs={inputs!r}: "
            f"original={result.execution_Result_original!r}, "
            f"migrated={result.execution_Result_migrated!r}"
        )

        assert result.mutation_diff == {}, (
            f"Argument comparison differs or is unavailable "
            f"for inputs={inputs!r}: {result.mutation_diff!r}"
        )
