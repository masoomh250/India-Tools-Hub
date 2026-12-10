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


def convert_docx(data):
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        raise RuntimeError("LibreOffice is unavailable.")
    with tempfile.TemporaryDirectory(prefix="india-tools-docx-") as temp:
        root = Path(temp)
        source = root / "source.docx"
        output = root / "source.pdf"
        profile = root / "profile"
        source.write_bytes(data)
        command = [
            soffice, "--headless", "--nologo", "--nodefault", "--nolockcheck",
            "--norestore", "-env:UserInstallation=" + profile.as_uri(),
            "--convert-to", "pdf:writer_pdf_Export", "--outdir", str(root), str(source),
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=MAX_SECONDS, check=False)
        if result.returncode != 0 or not output.is_file():
            raise RuntimeError("LibreOffice could not convert this DOCX.")
        pdf = output.read_bytes()
        if not pdf.startswith(b"%PDF-"):
            raise RuntimeError("LibreOffice did not produce a valid PDF.")
        return pdf


class Handler(BaseHTTPRequestHandler):
    server_version = "IndiaToolsRenderer"
    sys_version = ""

    def log_message(self, format, *args):
        # Avoid recording request bodies or potentially sensitive document details.
        print("%s - %s" % (self.address_string(), format % args))

    def _cors(self):
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin and origin != ALLOWED_ORIGIN:
            return False
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "no-store")
        return True

    def _json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        if urlparse(self.path).path != "/convert-docx":
            self._json(404, {"error": "Not found."})
            return
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin and origin != ALLOWED_ORIGIN:
            self._json(403, {"error": "Origin not allowed."})
            return
        self.send_response(204)
        self._cors()
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "86400")
        self.end_headers()

    def do_GET(self):
        if urlparse(self.path).path != "/health":
            self._json(404, {"error": "Not found."})
            return
        if not (shutil.which("soffice") or shutil.which("libreoffice")):
            self._json(503, {"status": "unavailable"})
            return
        self._json(200, {"status": "ok"})

    def do_POST(self):
        if urlparse(self.path).path != "/convert-docx":
            self._json(404, {"error": "Not found."})
            return
        if not self._cors():
            self._json(403, {"error": "Origin not allowed."})
            return
        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        if content_type != DOCX_MIME:
            self._json(415, {"error": "Send a DOCX file."})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            self._json(411, {"error": "Content-Length is required."})
            return
        if length < 1 or length > MAX_BYTES:
            self._json(413, {"error": "DOCX must be between 1 byte and 20 MB."})
            return

        data = self.rfile.read(length)
        if len(data) != length:
            self._json(400, {"error": "The file upload was incomplete."})
            return
        try:
            with CONVERT_LOCK:
                pdf = convert_docx(data)
        except subprocess.TimeoutExpired:
            self._json(504, {"error": "Conversion timed out. Try a smaller document."})
            return
        except Exception:
            self._json(422, {"error": "This DOCX could not be converted. Check that it opens correctly, then try again."})
            return

        self.send_response(200)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Disposition", 'attachment; filename="converted.pdf"')
        self.send_header("Content-Length", str(len(pdf)))
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        self.wfile.write(pdf)


def main():
    port = int(os.environ.get("PORT", "10000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    server.serve_forever()


if __name__ == "__main__":
    main()
