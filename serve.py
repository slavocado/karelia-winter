#!/usr/bin/env python3
"""Статика без кеша из папки этого файла: после правок страница всегда свежая."""
import os, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

os.chdir(os.path.dirname(os.path.abspath(__file__)))


class NoCache(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def log_message(self, fmt, *args):
        sys.stderr.write("%s\n" % (fmt % args))


port = int(sys.argv[1]) if len(sys.argv) > 1 else 8853
ThreadingHTTPServer(("127.0.0.1", port), NoCache).serve_forever()
