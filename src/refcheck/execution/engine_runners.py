import shutil
import subprocess
import sys
from pathlib import Path

from hypothesis import given, settings

from refcheck.campaign.campaign_handler import Campaign


def run_hypothesis(campaign: Campaign) -> None:

    @settings(
        max_examples=campaign.config.max_cases,
        deadline=None,
        database=None,
    )
    @given(inputs=campaign.input_strategies)
    def run_case(inputs):
        campaign.evaluate_case(inputs)

    run_case()


def run_hypofuzz(workers: int = 1) -> None:
    executable = shutil.which("hypothesis", path=str(Path(sys.executable).parent))
    executable = executable or shutil.which("hypothesis")
    if executable is None:
        raise RuntimeError("Install HypoFuzz in the active Python environment.")

    adapter = Path(__file__).resolve().parents[1] / "exposed_module.py"
    subprocess.run(
        [executable, "fuzz", "-n", str(workers), "--", str(adapter)],
        check=True,
    )
