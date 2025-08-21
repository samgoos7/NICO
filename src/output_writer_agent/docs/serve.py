#!/usr/bin/env python3
"""
Simple HTTP server for serving the Swagger UI documentation locally.
Handles CORS issues and serves static files.

Usage:
    python serve.py [port]

Default port: 8080
Access the documentation at: http://localhost:8080/swagger-ui.html
"""

import http.server
import socketserver
import sys
import os
from urllib.parse import urlparse

class CORSHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, x-api-key, Authorization')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def log_message(self, format, *args):
        # Custom logging to show helpful messages
        if args[1] == '200':
            if 'swagger-ui.html' in args[0]:
                print(f"📖 Serving Swagger UI: {args[0]}")
            elif 'output_writer_agent_openapi.json' in args[0]:
                print(f"📋 Serving OpenAPI spec: {args[0]}")
            else:
                print(f"📄 Serving file: {args[0]}")
        else:
            super().log_message(format, *args)

def main():
    port = 8080
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Invalid port number. Using default port 8080.")
    
    # Change to the directory containing this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    print(f"🚀 Starting Swagger UI server...")
    print(f"📂 Serving files from: {script_dir}")
    print(f"🌐 Server running at: http://localhost:{port}")
    print(f"📖 Swagger UI available at: http://localhost:{port}/swagger-ui.html")
    print(f"📋 OpenAPI spec at: http://localhost:{port}/output_writer_agent_openapi.json")
    print(f"\n💡 Tips:")
    print(f"   • Use Ctrl+C to stop the server")
    print(f"   • Remember to add your x-api-key header when testing")
    print(f"   • Use smaller family structures for testing to save processing time")
    print(f"\n" + "="*60 + "\n")
    
    try:
        with socketserver.TCPServer(("", port), CORSHTTPRequestHandler) as httpd:
            httpd.serve_forever()
    except KeyboardInterrupt:
        print(f"\n🛑 Server stopped.")
    except OSError as e:
        if e.errno == 48:  # Address already in use
            print(f"❌ Port {port} is already in use. Try a different port:")
            print(f"   python serve.py {port + 1}")
        else:
            print(f"❌ Error starting server: {e}")

if __name__ == "__main__":
    main()
