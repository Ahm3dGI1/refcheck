import json
import os

from refcheck.reporting import build_report


class CaseRecorder:
    def __init__(self, file_path : str = "") -> None:
        if not file_path:
            file_path = os.getenv("CASE_RECORD_FILE")
        self.file_path = file_path

        self.case_counter :int = 0

    def record_case(self, input_data, output_data) -> None:
        
        self.case_counter += 1
        case_name = f"case_{self.case_counter}"

        report = build_report({case_name: output_data})
        case = report["cases"][0]

        line = json.dumps(case, allow_nan=False)

        with open(self.file_path, "a", encoding="utf-8") as file:
            file.write(line + "\n")