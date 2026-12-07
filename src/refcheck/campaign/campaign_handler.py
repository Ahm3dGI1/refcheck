import json
import os

from refcheck.generators.input_generation import generate_inputs_strategies
from refcheck.loader.loader import load_function_from_file


def store_configuration(config: dict) -> None:
    config_file_path = os.getenv("CONFIG_FILE_PATH", "config.json")

    with open(config_file_path, "w") as f:
        json.dump(config, f, indent=4)


def load_configuration() -> dict:
    config_file_path = os.getenv("CONFIG_FILE_PATH", "config.json")

    if not os.path.exists(config_file_path):
        raise FileNotFoundError(f"Configuration file not found at {config_file_path}")

    with open(config_file_path, "r") as f:
        return json.load(f)


def load_function_from_config(key: str):
    config = load_configuration()
    func_path = config.get(key)
    if not func_path:
        raise ValueError(f"{key} not specified in configuration.")

    return load_function_from_file(func_path)


def get_current_original_function():
    return load_function_from_config("original_function_path")


def get_current_migrated_function():
    return load_function_from_config("migrated_function_path")


def get_current_inputs_strategies():
    return generate_inputs_strategies(get_current_original_function())


def get_current_max_cases():
    config = load_configuration()
    return config.get("max_cases", 100)


def get_current_output_report_path():
    config = load_configuration()
    return config.get("output_report_path", "comparison_report.json")
