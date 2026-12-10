import json
import os
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

MAX_BYTES = 20 * 1024 * 1024
MAX_SECONDS = 90
ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "https://masoomh250.github.io").rstrip("/")
CONVERT_LOCK = threading.Lock()
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PDF_MIME = "application/pdf"

CONVERSIONS = {
    "/convert-docx": {
        "input_mime": DOCX_MIME,
        "input_suffix": ".docx",
        "signature": b"PK",
        "input_label": "DOCX",
        "output_suffix": ".pdf",
        "output_mime": PDF_MIME,
        "output_signature": b"%PDF-",
        "output_filter": "pdf:writer_pdf_Export",
        "input_filter": None,
        "failure": "This DOCX could not be converted. Check that it opens correctly, then try again.",
    },
    "/convert-pdf": {
        "input_mime": PDF_MIME,
        "input_suffix": ".pdf",
        "signature": b"%PDF-",
        "input_label": "PDF",
        "output_suffix": ".docx",
        "output_mime": DOCX_MIME,
        "output_signature": b"PK",
        "output_filter": "docx:Office Open XML Text",
        "input_filter": "writer_pdf_import",
        "failure": "This PDF could not be converted. Check that it opens correctly, then try another file.",
    },
}


def convert_document(data, conversion):
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("LibreOffice is unavailable.")
    with tempfile.TemporaryDirectory(prefix="india-tools-document-") as temp:
        root = Path(temp)
        source = root / ("source" + conversion["input_suffix"])
        output = root / ("source" + conversion["output_suffix"])
        profile = root / "profile"
        source.write_bytes(data)
        command = [
            soffice, "--headless", "--nologo", "--nodefault", "--nolockcheck",
            "--norestore", "-env:UserInstallation=" + profile.as_uri(),
        ]
        # Prefer layout-aware reconstruction for editable text, tables, and images.
        # Keep LibreOffice PDF import as a compatibility fallback.
        if conversion["input_suffix"] == ".pdf":
            try:
                from pdf2docx import Converter
                converter = Converter(str(source))
                try:
                    converter.convert(str(output), multi_processing=False)
                finally:
                    converter.close()
                converted = output.read_bytes()
                if converted.startswith(conversion["output_signature"]):
                    return converted
            except Exception:
                pass
            output.unlink(missing_ok=True)

        if conversion["input_filter"]:
            command.append("--infilter=" + conversion["input_filter"])
        command.extend([
            "--convert-to", conversion["output_filter"], "--outdir", str(root), str(source),
        ])
        result = subprocess.run(command, capture_output=True, text=True, timeout=MAX_SECONDS, check=False)
        if result.returncode != 0 or not output.is_file():
            raise RuntimeError("LibreOffice could not convert the document.")
        converted = output.read_bytes()
        if not converted.startswith(conversion["output_signature"]):
            raise RuntimeError("LibreOffice produced an invalid output document.")
        return converted


class Handler(BaseHTTPRequestHandler):
    server_version = "IndiaToolsRenderer"
    sys_version = ""

    def log_message(self, format, *args):
        # Avoid recording request bodies or potentially sensitive document details.
        print("%s - %s" % (self.address_string(), format % args))

    def _origin(self):
        return self.headers.get("Origin", "").rstrip("/")

    def _origin_allowed(self, origin):
        return not origin or origin == ALLOWED_ORIGIN

    def _cors_headers(self, origin):
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "no-store")

    def _json(self, status, payload, origin=""):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors_headers(origin if self._origin_allowed(origin) else "")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        origin = self._origin()
        if not self._origin_allowed(origin):
            self._json(403, {"error": "Origin not allowed."})
            return
        if urlparse(self.path).path not in CONVERSIONS:
            self._json(404, {"error": "Not found."}, origin)
            return
        self.send_response(204)
        self._cors_headers(origin)
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_GET(self):
        origin = self._origin()
        if not self._origin_allowed(origin):
            self._json(403, {"error": "Origin not allowed."})
            return
        if urlparse(self.path).path != "/health":
            self._json(404, {"error": "Not found."}, origin)
            return
        if not (shutil.which("soffice") or shutil.which("libreoffice")):
            self._json(503, {"status": "unavailable"}, origin)
            return
        self._json(200, {"status": "ok"}, origin)

    def do_POST(self):
        origin = self._origin()
        if not self._origin_allowed(origin):
            self._json(403, {"error": "Origin not allowed."})
            return
        conversion = CONVERSIONS.get(urlparse(self.path).path)
        if not conversion:
            self._json(404, {"error": "Not found."}, origin)
            return

        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != conversion["input_mime"]:
            self._json(415, {"error": "Send a " + conversion["input_label"] + " file."}, origin)
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._json(411, {"error": "Content-Length is required."}, origin)
            return
        if length < 1 or length > MAX_BYTES:
            self._json(413, {"error": conversion["input_label"] + " must be between 1 byte and 20 MB."}, origin)
            return

        data = self.rfile.read(length)
        if len(data) != length:
            self._json(400, {"error": "The file upload was incomplete."}, origin)
            return
        if not data.startswith(conversion["signature"]):
            self._json(422, {"error": "This does not appear to be a valid " + conversion["input_label"] + " file."}, origin)
            return
        try:
            with CONVERT_LOCK:
                converted = convert_document(data, conversion)
        except subprocess.TimeoutExpired:
            self._json(504, {"error": "Conversion timed out. Try a smaller document."}, origin)
            return
        except Exception:
            self._json(422, {"error": conversion["failure"]}, origin)
            return

        self.send_response(200)
        self.send_header("Content-Type", conversion["output_mime"])
        filename = "converted" + conversion["output_suffix"]
        self.send_header("Content-Disposition", 'attachment; filename="' + filename + '"')
        self.send_header("Content-Length", str(len(converted)))
        self._cors_headers(origin)
        self.end_headers()
        self.wfile.write(converted)


def main():
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    server.serve_forever()


if __name__ == "__main__":
    main()
