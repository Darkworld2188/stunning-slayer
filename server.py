import http.server
import socketserver
import email
import html
import time
import os
from datetime import datetime

PORT = int(os.environ.get("PORT", 8000))
MAX_DATA_SIZE = 5 * 1024 * 1024
LAST_SUBMIT_TIME = 0
COOLDOWN_SECONDS = 8
ALLOWED_EXT = {'.jpg', '.jpeg', '.png', '.webp'}
ADMIN_SECRET = "slayer2026"  # Aapka secret password messages dekhne ke liye

os.makedirs("uploads", exist_ok=True)

def is_real_image(data):
    if data.startswith(b'\xff\xd8\xff'): return True
    if data.startswith(b'\x89PNG\r\n\x1a\n'): return True
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP': return True
    return False

class CloudSlayerHandler(http.server.SimpleHTTPRequestHandler):
    def version_string(self):
        return "ProtectedNode"

    def list_directory(self, path):
        self.send_error(403, "Access Denied")
        return None

    def do_GET(self):
        # Secret Admin Page to view messages & photos online
        if self.path == f"/admin-{ADMIN_SECRET}":
            self.send_response(200)
            self.send_header('Content-type', 'text/html')
            self.end_headers()
            msgs = "Abhi tak koi message nahi aaya hai."
            if os.path.exists("messages.txt"):
                with open("messages.txt", "r") as f:
                    msgs = f.read()
            page = f"<html><body style='background:#09090b;color:#f4f4f5;font-family:monospace;padding:20px;'><h2 style='color:#e11d48;'>Stunning Slayer - Client Proposals</h2><pre style='background:#141418;padding:15px;border-radius:6px;white-space:pre-wrap;'>{msgs}</pre></body></html>"
            self.wfile.write(page.encode())
            return
        super().do_GET()

    def do_POST(self):
        global LAST_SUBMIT_TIME
        if self.path != '/submit':
            self.send_error(404, "Not Found")
            return

        current_time = time.time()
        if current_time - LAST_SUBMIT_TIME < COOLDOWN_SECONDS:
            self.send_response(429)
            self.end_headers()
            self.wfile.write(b"Please wait 8 seconds.")
            return

        length = int(self.headers.get('Content-Length', 0))
        if length <= 0 or length > MAX_DATA_SIZE:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Invalid or oversized request (Max 5MB).")
            return

        content_type = self.headers.get('Content-Type', '')
        raw_data = self.rfile.read(length)
        msg_bytes = f"Content-Type: {content_type}\r\n\r\n".encode() + raw_data
        msg = email.message_from_bytes(msg_bytes)

        fields = {}
        saved_file = "No Photo Attached"

        if msg.is_multipart():
            for part in msg.walk():
                disp = part.get("Content-Disposition", "")
                if "form-data" in disp:
                    name_param = part.get_param("name", header="Content-Disposition")
                    filename = part.get_filename()
                    payload = part.get_payload(decode=True)

                    if filename:
                        ext = os.path.splitext(filename)[1].lower()
                        if ext in ALLOWED_EXT and payload and is_real_image(payload):
                            safe_name = f"img_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext}"
                            with open(os.path.join("uploads", safe_name), "wb") as img_file:
                                img_file.write(payload)
                            saved_file = safe_name
                        else:
                            saved_file = "BLOCKED_INVALID_FILE"
                    elif name_param and payload:
                        fields[name_param] = payload.decode('utf-8', errors='ignore')

        name = html.escape(fields.get('name', 'Unknown')[:50])
        contact = html.escape(fields.get('contact', 'No Contact')[:80])
        ctype = html.escape(fields.get('type', 'General')[:40])
        details = html.escape(fields.get('details', '')[:1000])
        time_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with open("messages.txt", "a") as f:
            f.write(f"--- [{time_now}] ---\nName: {name}\nClient Contact: {contact}\nType: {ctype}\nPhoto: {saved_file}\nDetails: {details}\n\n")

        LAST_SUBMIT_TIME = current_time

        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"<html><body style='background:#09090b;color:#f4f4f5;font-family:sans-serif;text-align:center;padding:50px;'><h2 style='color:#e11d48;'>Proposal Received Securely!</h2><p>Aapka message verify karke save kar liya gaya hai.</p><br><a href='/' style='color:#38bdf8;'>Wapas Website Par Jayein</a></body></html>")

class ThreadedHTTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True
    daemon_threads = True

with ThreadedHTTPServer(("0.0.0.0", PORT), CloudSlayerHandler) as httpd:
    print(f"Cloud Slayer Server active on port {PORT}")
    httpd.serve_forever()
