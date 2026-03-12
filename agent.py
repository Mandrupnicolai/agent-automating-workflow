import csv
import json
import os
import re
from datetime import datetime


DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%m/%d/%Y",
]


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def ensure_parent_dir(path):
    parent = os.path.dirname(path)
    if parent and not os.path.exists(parent):
        os.makedirs(parent, exist_ok=True)


def parse_date(value):
    value = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def coerce_value(value, expected_type):
    if value is None:
        return None, "empty"

    raw = value
    value = value.strip()
    if value == "":
        return "", "empty"

    if expected_type == "str":
        return value, None
    if expected_type == "int":
        try:
            return str(int(float(value))), None
        except ValueError:
            return raw, "type_error"
    if expected_type == "float":
        try:
            return str(float(value)), None
        except ValueError:
            return raw, "type_error"
    if expected_type == "date":
        parsed = parse_date(value)
        if parsed is None:
            return raw, "type_error"
        return parsed, None

    return value, None


def read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        headers = reader.fieldnames or []
    return headers, rows


def write_csv(path, headers, rows):
    ensure_parent_dir(path)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def run_agent_with_config(config):

    input_path = config["input_path"]
    output_path = config["output_path"]
    qa_report_json_path = config["qa_report_json_path"]
    qa_report_md_path = config["qa_report_md_path"]

    required_columns = config.get("required_columns", [])
    key_columns = config.get("key_columns", [])
    column_types = config.get("column_types", {})
    ranges = config.get("ranges", {})
    regex_rules = config.get("regex", {})
    thresholds = config.get("thresholds", {})

    headers, rows = read_csv(input_path)

    report = {
        "input_path": input_path,
        "output_path": output_path,
        "row_count": len(rows),
        "column_count": len(headers),
        "missing_required_columns": [],
        "missing_required_values": {},
        "duplicate_keys": [],
        "type_errors": {},
        "range_errors": {},
        "regex_errors": {},
        "thresholds": thresholds,
        "pass": True,
    }

    # Column checks
    for col in required_columns:
        if col not in headers:
            report["missing_required_columns"].append(col)

    # Initialize error buckets
    for col in required_columns:
        report["missing_required_values"][col] = 0
    for col in column_types:
        report["type_errors"][col] = 0
    for col in ranges:
        report["range_errors"][col] = 0
    for col in regex_rules:
        report["regex_errors"][col] = 0

    cleaned_rows = []
    key_seen = set()

    for row in rows:
        cleaned = {}
        for col in headers:
            val = row.get(col, "")
            expected_type = column_types.get(col)
            if expected_type:
                coerced, err = coerce_value(val, expected_type)
                cleaned[col] = coerced
                if err == "type_error":
                    report["type_errors"][col] = report["type_errors"].get(col, 0) + 1
                elif err == "empty" and col in required_columns:
                    report["missing_required_values"][col] = report["missing_required_values"].get(col, 0) + 1
            else:
                cleaned[col] = val.strip() if isinstance(val, str) else val
                if col in required_columns and (cleaned[col] is None or str(cleaned[col]).strip() == ""):
                    report["missing_required_values"][col] = report["missing_required_values"].get(col, 0) + 1

        # Range checks
        for col, rule in ranges.items():
            if col in cleaned and cleaned[col] not in ("", None):
                try:
                    num = float(cleaned[col])
                    if "min" in rule and num < rule["min"]:
                        report["range_errors"][col] += 1
                    if "max" in rule and num > rule["max"]:
                        report["range_errors"][col] += 1
                except ValueError:
                    report["range_errors"][col] += 1

        # Regex checks
        for col, pattern in regex_rules.items():
            if col in cleaned and cleaned[col] not in ("", None):
                if not re.match(pattern, str(cleaned[col])):
                    report["regex_errors"][col] += 1

        # Duplicate checks
        if key_columns:
            key = tuple(cleaned.get(k, "") for k in key_columns)
            if key in key_seen:
                report["duplicate_keys"].append({k: cleaned.get(k, "") for k in key_columns})
            else:
                key_seen.add(key)

        cleaned_rows.append(cleaned)

    # Threshold checks for pass/fail
    total_rows = max(len(rows), 1)
    missing_pct = max(report["missing_required_values"].values() or [0]) / total_rows * 100.0
    duplicate_pct = len(report["duplicate_keys"]) / total_rows * 100.0
    type_err_pct = max(report["type_errors"].values() or [0]) / total_rows * 100.0
    regex_err_pct = max(report["regex_errors"].values() or [0]) / total_rows * 100.0
    range_err_pct = max(report["range_errors"].values() or [0]) / total_rows * 100.0

    def exceeds(pct, threshold_key):
        if threshold_key not in thresholds:
            return False
        return pct > thresholds[threshold_key]

    if report["missing_required_columns"]:
        report["pass"] = False
    if exceeds(missing_pct, "max_missing_pct"):
        report["pass"] = False
    if exceeds(duplicate_pct, "max_duplicate_pct"):
        report["pass"] = False
    if exceeds(type_err_pct, "max_type_error_pct"):
        report["pass"] = False
    if exceeds(regex_err_pct, "max_regex_error_pct"):
        report["pass"] = False
    if exceeds(range_err_pct, "max_range_error_pct"):
        report["pass"] = False

    # Write outputs
    write_csv(output_path, headers, cleaned_rows)
    ensure_parent_dir(qa_report_json_path)
    ensure_parent_dir(qa_report_md_path)

    with open(qa_report_json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    with open(qa_report_md_path, "w", encoding="utf-8") as f:
        f.write("# QA Report\n\n")
        f.write(f"- Input: {input_path}\n")
        f.write(f"- Output: {output_path}\n")
        f.write(f"- Rows: {report['row_count']}\n")
        f.write(f"- Columns: {report['column_count']}\n")
        f.write(f"- Pass: {report['pass']}\n\n")

        if report["missing_required_columns"]:
            f.write("## Missing Required Columns\n")
            for col in report["missing_required_columns"]:
                f.write(f"- {col}\n")
            f.write("\n")

        f.write("## Missing Required Values\n")
        for col, count in report["missing_required_values"].items():
            f.write(f"- {col}: {count}\n")
        f.write("\n")

        f.write("## Duplicate Keys\n")
        f.write(f"- Count: {len(report['duplicate_keys'])}\n\n")

        f.write("## Type Errors\n")
        for col, count in report["type_errors"].items():
            f.write(f"- {col}: {count}\n")
        f.write("\n")

        f.write("## Range Errors\n")
        for col, count in report["range_errors"].items():
            f.write(f"- {col}: {count}\n")
        f.write("\n")

        f.write("## Regex Errors\n")
        for col, count in report["regex_errors"].items():
            f.write(f"- {col}: {count}\n")
        f.write("\n")

    return report


def run_agent(config_path):
    config = load_config(config_path)
    return run_agent_with_config(config)


if __name__ == "__main__":
    default_config_path = os.path.join(
        os.path.dirname(__file__),
        "config.json",
    )
    run_agent(default_config_path)
