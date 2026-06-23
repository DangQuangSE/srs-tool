from http.server import BaseHTTPRequestHandler
import json
import sys
import os
import io

# Append root directory to path to import python_builder
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

try:
    import python_builder
except ImportError as err:
    print(f"[API Error] Failed to import python_builder: {err}")

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            # 1. Read Content-Length and Payload
            content_length = int(self.headers.get('Content-Length', 0))
            if content_length == 0:
                self.send_error_response(400, "Empty payload received.")
                return

            body = self.rfile.read(content_length)
            payload = json.loads(body.decode('utf-8'))
        except json.JSONDecodeError:
            self.send_error_response(400, "Invalid JSON payload.")
            return
        except Exception as e:
            self.send_error_response(500, f"Error reading request: {str(e)}")
            return

        # 2. Build document in memory
        try:
            output_stream = io.BytesIO()
            success = python_builder.build_document(payload, output_stream)
            
            if not success:
                self.send_error_response(500, "Document generation failed in compiler engine.")
                return
            
            # 3. Stream binary back to client
            output_stream.seek(0)
            binary_data = output_stream.read()
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            self.send_header('Content-Disposition', 'attachment; filename=srs_document.docx')
            self.send_header('Content-Length', str(len(binary_data)))
            # CORS headers
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()
            
            self.wfile.write(binary_data)
        except Exception as e:
            self.send_error_response(500, f"Compiler execution error: {str(e)}")
            return

    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def send_error_response(self, status_code, message):
        """Sends a JSON formatted error response to client."""
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        response = {
            "error": True,
            "message": message
        }
        self.wfile.write(json.dumps(response).encode('utf-8'))
