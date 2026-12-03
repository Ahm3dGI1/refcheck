from hypothesis import given, settings

from refcheck.campaign.campaign_handler import (
    get_current_inputs_strategies,
    get_current_migrated_function,
    get_current_original_function,
    get_current_output_report_path,
)
from refcheck.checkers.compare import compare
from refcheck.recorder.recording import CaseRecorder


recorder = CaseRecorder(get_current_output_report_path())

@settings(deadline=None)
@given(inputs=get_current_inputs_strategies())
def test_comparison(inputs):
    
    original = get_current_original_function()
    migrated = get_current_migrated_function()
    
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