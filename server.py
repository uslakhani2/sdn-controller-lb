import sys
from http.server import HTTPServer, BaseHTTPRequestHandler

class NodeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Health check endpoint
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            self.wfile.write(b"OK")
            return
            
        # Standard content endpoint
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(f"<html><body><h1>Response from Node Server on Port: {self.server.server_port}</h1></body></html>".encode())

    # Silences logs so we only see traffic on the controller console
    def log_message(self, format, *args):
        return

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python server.py <port>")
        sys.exit(1)
    port = int(sys.argv[1])
    server = HTTPServer(('127.0.0.1', port), NodeHandler)
    print(f"[*] Node Server started online on port {port}")
    server.serve_forever()
