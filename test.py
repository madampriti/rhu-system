from http.server import HTTPServer, BaseHTTPRequestHandler

class TestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"<h1>Server is working!</h1>")

print("Starting test server on port 8080...")
server = HTTPServer(('127.0.0.1', 8080), TestHandler)
print("Server running at http://127.0.0.1:8080")
server.serve_forever()