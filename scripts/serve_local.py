from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import functools
ROOT=Path(__file__).resolve().parents[1]/'public'
class Handler(SimpleHTTPRequestHandler):
 extensions_map={**SimpleHTTPRequestHandler.extensions_map,'.html':'text/html; charset=utf-8','.css':'text/css; charset=utf-8','.js':'application/javascript; charset=utf-8','.webp':'image/webp','.xml':'application/xml; charset=utf-8','.txt':'text/plain; charset=utf-8'}
 def log_message(self,*a): pass
def make_server(): return ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(ROOT)))
