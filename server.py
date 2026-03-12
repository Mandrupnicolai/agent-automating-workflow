import json
import os
import uuid
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import cgi

from agent import run_agent_with_config


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
UI_DIR = os.path.join(ROOT_DIR, "ui")
RUNS_DIR = os.path.join(ROOT_DIR, "out", "runs")


class AgentHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=UI_DIR, **kwargs)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/process":
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return

        content_type = self.headers.get("content-type", "")
        if "multipart/form-data" not in content_type:
            self.send_error(HTTPStatus.BAD_REQUEST, "Expected multipart/form-data")
            return

        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type},
        )

        upload_field = form["file"] if "file" in form else None
        if upload_field is None or not upload_field.filename:
            self.send_error(HTTPStatus.BAD_REQUEST, "No file uploaded")
            return

        run_id = uuid.uuid4().hex[:8]
        run_dir = os.path.join(RUNS_DIR, run_id)
        os.makedirs(run_dir, exist_ok=True)

        input_path = os.path.join(run_dir, upload_field.filename)
        with open(input_path, "wb") as f:
            f.write(upload_field.file.read())

        output_path = os.path.join(run_dir, "cleaned.csv")
        qa_report_json_path = os.path.join(run_dir, "qa-report.json")
        qa_report_md_path = os.path.join(run_dir, "qa-report.md")

        config = {
            "input_path": input_path,
            "output_path": output_path,
            "qa_report_json_path": qa_report_json_path,
            "qa_report_md_path": qa_report_md_path,
            "required_columns": ["id", "name", "email", "age", "signup_date"],
            "key_columns": ["id"],
            "column_types": {
                "id": "int",
                "name": "str",
                "email": "str",
                "age": "int",
                "signup_date": "date",
            },
            "ranges": {"age": {"min": 0, "max": 120}},
            "regex": {"email": "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$"},
            "thresholds": {
                "max_missing_pct": 1.0,
                "max_duplicate_pct": 0.5,
                "max_type_error_pct": 0.5,
                "max_regex_error_pct": 0.5,
                "max_range_error_pct": 0.5,
            },
        }

        report = run_agent_with_config(config)

        response = {
            "run_id": run_id,
            "pass": report["pass"],
            "row_count": report["row_count"],
            "missing_required_columns": report["missing_required_columns"],
            "missing_required_values": report["missing_required_values"],
            "duplicate_count": len(report["duplicate_keys"]),
            "type_errors": report["type_errors"],
            "range_errors": report["range_errors"],
            "regex_errors": report["regex_errors"],
            "output_files": {
                "cleaned_csv": f"/runs/{run_id}/cleaned.csv",
                "qa_report_json": f"/runs/{run_id}/qa-report.json",
                "qa_report_md": f"/runs/{run_id}/qa-report.md",
            },
        }

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(response).encode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path.startswith("/runs/"):
            runs_root = os.path.join(ROOT_DIR, "out")
            self.directory = runs_root
            return super().do_GET()
        return super().do_GET()


def run_server(host="127.0.0.1", port=8080):
    os.makedirs(RUNS_DIR, exist_ok=True)
    server = ThreadingHTTPServer((host, port), AgentHandler)
    print(f"Server running at http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
