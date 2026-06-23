import os
import sys

# Reconfigure stdout/stderr to UTF-8 for Windows console log redirection
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except:
        pass
if hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8")
    except:
        pass

from http.server import HTTPServer
import mimetypes

# Append current directory to path so we can import python_builder and api.compile
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

try:
    from api.compile import handler as CompileHandler
except ImportError as e:
    print(f"[Local Server] Error importing compile handler from api/compile.py: {e}")
    sys.exit(1)

class LocalRequestHandler(CompileHandler):
    def do_GET(self):
        # Serve static files from the 'public' directory
        path = self.path.split('?')[0] # remove query params
        if path == '/':
            path = '/index.html'
        
        # Build path to the public file
        public_dir = os.path.join(os.path.dirname(__file__), 'public')
        file_path = os.path.abspath(os.path.join(public_dir, path.lstrip('/')))
        
        # Security check: ensure path is within the public folder
        if not file_path.startswith(public_dir):
            self.send_error(403, "Forbidden")
            return
            
        if os.path.exists(file_path) and os.path.isfile(file_path):
            # Determine content type
            mime_type, _ = mimetypes.guess_type(file_path)
            if mime_type is None:
                mime_type = 'application/octet-stream'
                
            try:
                with open(file_path, 'rb') as f:
                    content = f.read()
                self.send_response(200)
                self.send_header('Content-Type', mime_type)
                self.send_header('Content-Length', str(len(content)))
                self.end_headers()
                self.wfile.write(content)
            except Exception as e:
                self.send_error(500, f"Internal Server Error: {e}")
        else:
            self.send_error(404, "File Not Found")

def run(port=3000):
    server_address = ('', port)
    httpd = HTTPServer(server_address, LocalRequestHandler)
    print(f"\n========================================================")
    print(f"  Local Development Server for Markdown to Word Tool    ")
    print(f"========================================================")
    print(f"  Web UI:     http://localhost:{port}/")
    print(f"  API Route:  http://localhost:{port}/api/compile (POST)")
    print(f"========================================================")
    print("  Press Ctrl+C to stop.\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server...")
        httpd.server_close()
        print("Server stopped.")

if __name__ == '__main__':
    port = 3000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    run(port)
