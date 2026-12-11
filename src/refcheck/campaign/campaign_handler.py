import json
import os
from dataclasses import asdict, dataclass
from typing import Any, Literal

from refcheck.checkers.compare import compare
from refcheck.generators.input_generation import generate_inputs_strategies
from refcheck.loader.loader import load_function_from_file
from refcheck.models import ComparisonResults
from refcheck.recorder.recording import CaseRecorder


@dataclass(frozen=True)
class CampaignConfig:
    original_function_path: str
    migrated_function_path: str
    engine: Literal["hypothesis", "hypofuzz"]
    max_cases: int = 100
    output_report_path: str = "comparison_report.jsonl"


class Campaign:
    def __init__(self, config: CampaignConfig):
        self.config = config
        self.original_function = load_function_from_file(config.original_function_path)
        self.migrated_function = load_function_from_file(config.migrated_function_path)
        self.input_strategies = generate_inputs_strategies(self.original_function)
        self.recorder = CaseRecorder(config.output_report_path)

    def evaluate_case(
        self,
        inputs: tuple[Any, ...],
    ) -> ComparisonResults:
        result = compare(
            self.original_function,
            self.migrated_function,
            input_data=inputs,
        )

        self.recorder.record_case(result)

        return result


def store_configuration(config: CampaignConfig) -> None:
    config_file_path = os.getenv("CONFIG_FILE_PATH", "config.json")

    with open(config_file_path, "w") as f:
        json.dump(asdict(config), f, indent=4)


def load_configuration() -> CampaignConfig:
    config_file_path = os.getenv("CONFIG_FILE_PATH", "config.json")

    if not os.path.exists(config_file_path):
        raise FileNotFoundError(f"Configuration file not found at {config_file_path}")

    with open(config_file_path, "r") as f:
        return CampaignConfig(**json.load(f))
