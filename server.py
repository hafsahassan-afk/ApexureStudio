import http.server
import json
import os
import ssl
import urllib.request
import urllib.error
from pathlib import Path

def load_env():
    env_path = Path(__file__).parent / '.env'
    if env_path.exists():
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()

load_env()

API_KEY = os.environ.get('GROQ_API_KEY', '')
GROQ_URL = 'https://api.groq.com/openai/v1/chat/completions'
PORT = 5000

class Handler(http.server.SimpleHTTPRequestHandler):

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        if self.path == '/api/generate':
            self.handle_generate()
        else:
            self.send_response(404)
            self.end_headers()

    def handle_generate(self):
        if not API_KEY:
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'GROQ_API_KEY not found in .env file'}).encode())
            return

        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length)

        try:
            parsed = json.loads(body)
            messages = parsed.get('messages', [])
        except Exception:
            self.send_response(400)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': 'Invalid JSON'}).encode())
            return

        try:
            import http.client
            payload = json.dumps({
                'model': 'llama-3.3-70b-versatile',
                'messages': messages,
                'max_tokens': 4096,
                'temperature': 0.7
            })

            conn = http.client.HTTPSConnection('api.groq.com')
            conn.request(
                'POST',
                '/openai/v1/chat/completions',
                body=payload,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': f'Bearer {API_KEY}',
                    'User-Agent': 'python-httpx/0.24.0'
                }
            )
            resp = conn.getresponse()
            result = resp.read()
            status = resp.status

            print(f'[Groq Response] {status}')

            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(result)

        except Exception as e:
            print(f'[ERROR] {e}')
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'error': str(e)}).encode())

    def log_message(self, format, *args):
        print(f'[Server] {self.address_string()} - {format % args}')

if __name__ == '__main__':
    if not API_KEY:
        print('WARNING: GROQ_API_KEY not found in .env file!')
    else:
        print('Groq API key loaded!')
    print(f'Apexure Studio running at http://localhost:{PORT}')
    print('Press Ctrl+C to stop')
    server = http.server.HTTPServer(('', PORT), Handler)
    server.serve_forever()