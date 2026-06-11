from __future__ import annotations

import cgi
import csv
import io
import json
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.settings import load_settings
from qa import read_csv_column_a_bytes, run_questions, initialize_runtime

ROOT = Path(__file__).resolve().parent
WEB_DIR = ROOT / "web"


def build_csv_bytes(pairs: list[tuple[str, str]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerows(pairs)
    return buffer.getvalue().encode("utf-8-sig")


class LocalQAHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_DIR), **kwargs)

    def log_message(self, format: str, *args) -> None:
        return

    def _send_json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def do_POST(self) -> None:
        if self.path != "/api/process":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        content_type = self.headers.get("Content-Type", "")
        if not content_type.startswith("multipart/form-data"):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Expected multipart/form-data"})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0

        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={
                "REQUEST_METHOD": "POST",
                "CONTENT_TYPE": content_type,
                "CONTENT_LENGTH": str(content_length),
            },
            keep_blank_values=True,
        )

        if "input_csv" not in form:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Missing input_csv file"})
            return

        file_item = form["input_csv"]
        raw = file_item.file.read()
        if not raw:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Uploaded file is empty"})
            return

        try:
            workers_raw = form.getfirst("workers", "4")
            workers = max(1, int(workers_raw))
        except ValueError:
            workers = 4

        try:
            questions = read_csv_column_a_bytes(raw)
            if not questions:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "No questions found in the CSV"})
                return

            settings = load_settings()
            pairs, layer_counts, elapsed = run_questions(
                questions,
                workers=workers,
                settings=settings,
                initialize=False,
            )
            csv_bytes = build_csv_bytes(pairs)
        except Exception as exc:  # pragma: no cover - surface the error to the browser
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="result.csv"')
        self.send_header("Content-Length", str(len(csv_bytes)))
        self.send_header("X-Processing-Seconds", f"{elapsed:.2f}")
        self.send_header("X-Layer-Counts", json.dumps(layer_counts, ensure_ascii=False))
        self.end_headers()
        self.wfile.write(csv_bytes)


def main() -> None:
    settings = load_settings()
    initialize_runtime(settings)

    port = int(settings.get("web_port", 8000))
    server = ThreadingHTTPServer(("127.0.0.1", port), LocalQAHandler)
    print(f"Serving web UI at http://127.0.0.1:{port}")
    print("Open the page, upload a CSV, and download result.csv")
    server.serve_forever()


if __name__ == "__main__":
    main()
