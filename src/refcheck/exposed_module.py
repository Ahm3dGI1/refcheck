from hypothesis import given, settings

from refcheck.campaign.campaign_handler import (
    Campaign,
    load_configuration,
)

campaign = Campaign(load_configuration())


@settings(deadline=None)
@given(inputs=campaign.input_strategies)
def test_comparison(inputs):
    result = campaign.evaluate_case(inputs)

    assert not result.return_diff, (
        f"Different outcomes for inputs={inputs!r}: "
        f"original={result.execution_Result_original!r}, "
        f"migrated={result.execution_Result_migrated!r}"
    )

    assert result.mutation_diff == {}, (
        f"Argument comparison differs or is unavailable "
        f"for inputs={inputs!r}: {result.mutation_diff!r}"
    )
