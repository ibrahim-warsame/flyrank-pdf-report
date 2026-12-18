"""Print the report object, to check the numbers by eye before any PDF exists."""
import json
import sys

from report_data import get_report_data

sys.stdout.reconfigure(encoding="utf-8")
print(json.dumps(get_report_data(), indent=2, ensure_ascii=False))
