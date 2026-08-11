#!/usr/bin/env python3
import argparse,sys,threading,urllib.request
from pathlib import Path
from serve_local import make_server
EXPECTED=[str(p.relative_to(Path(__file__).parents[1]/'public')) for p in (Path(__file__).parents[1]/'public').rglob('*') if p.is_file()]
M={'.html':('text/html',),'.css':('text/css',),'.js':('application/javascript','text/javascript'),'.webp':('image/webp',),'.xml':('application/xml','text/xml'),'.txt':('text/plain',)}
a=argparse.ArgumentParser();a.add_argument('base',nargs='?');x=a.parse_args();srv=None
if x.base: base=x.base.rstrip('/')+'/'
else: srv=make_server();threading.Thread(target=srv.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{srv.server_port}/'
fail=[]
for rel in EXPECTED:
 try:
  with urllib.request.urlopen(base+rel,timeout=20) as r:
   b=r.read();ct=r.headers.get_content_type(); exp=M[Path(rel).suffix]
   if r.status!=200 or not b or ct not in exp: fail.append(f'{rel} status={r.status} bytes={len(b)} mime={ct}')
 except Exception as e: fail.append(f'{rel} {e}')
if srv:srv.shutdown();srv.server_close()
print(f'HTTP checked={len(EXPECTED)}/18 status_200={len(EXPECTED)-len(fail)} nonempty={len(EXPECTED)-len(fail)} mime_correct={len(EXPECTED)-len(fail)}')
if fail: print('\n'.join(fail));sys.exit(1)
print('HTTP/MIME PASS')
