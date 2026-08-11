#!/usr/bin/env python3
import argparse,asyncio,sys,threading
from pathlib import Path
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from serve_local import make_server
ROOT=Path(__file__).parents[1]; HTML=sorted(p.name for p in (ROOT/'public').glob('*.html'))
async def run(base,shots=False):
 errs=[];tested=decoded=navs=0
 async with async_playwright() as pw:
  b=await pw.chromium.launch(headless=True)
  for label,w,h in [('desktop',1280,800),('mobile',390,844)]:
   ctx=await b.new_context(viewport={'width':w,'height':h})
   for fn in HTML:
    p=await ctx.new_page(); cons=[]; pes=[]
    p.on('console',lambda m,bag=cons: bag.append(m.text) if m.type=='error' else None);p.on('pageerror',lambda e,bag=pes:bag.append(str(e)))
    r=await p.goto(base+fn,wait_until='networkidle');
    if not r or r.status!=200:errs.append(f'{label}/{fn}: response')
    if 'Beam Desk Notes' not in await p.title() or await p.locator('h1').count()!=1:errs.append(f'{label}/{fn}: identity')
    ov=await p.evaluate('document.documentElement.scrollWidth-document.documentElement.clientWidth')
    if ov:errs.append(f'{label}/{fn}: overflow={ov}')
    if label=='desktop':
     if await p.locator('.drop-menu').evaluate('e=>getComputedStyle(e).display')!='none':errs.append(f'{fn}: dropdown initially open')
     await p.locator('.guide-btn').click();navs+=1
     box=await p.locator('.drop-menu').bounding_box()
     if not box or box['x']<0 or box['x']+box['width']>w:errs.append(f'{fn}: dropdown bounds')
     await p.keyboard.press('Escape')
    else:
     if await p.locator('nav').evaluate('e=>getComputedStyle(e).display')!='none':errs.append(f'{fn}: mobile nav open')
     await p.locator('.nav-toggle').click();navs+=1
     if await p.locator('nav').evaluate('e=>getComputedStyle(e).display')=='none':errs.append(f'{fn}: mobile nav failed')
     if await p.locator('nav a').count()<9:errs.append(f'{fn}: mobile destinations')
    for im in await p.locator('img').all():
     await im.scroll_into_view_if_needed()
     try: await asyncio.wait_for(im.evaluate('i=>i.decode()'),8)
     except Exception as e:errs.append(f'{label}/{fn}: decode {e}')
     st=await im.evaluate('i=>({c:i.complete,w:i.naturalWidth,h:i.naturalHeight})')
     if not st['c'] or st['w']<1 or st['h']<1:errs.append(f'{label}/{fn}: image {st}')
     else:decoded+=1
    if cons or pes:errs.append(f'{label}/{fn}: console={cons} page={pes}')
    if shots and fn=='index.html':await p.screenshot(path=str(ROOT/'screenshots'/f'{label}-index.png'),full_page=True)
    tested+=1;await p.close()
   await ctx.close()
  await b.close()
 print(f'RENDER pages={tested}/20 viewports=desktop-1280x800,mobile-390x844 overflow_failures={sum("overflow=" in x for x in errs)} nav_checks={navs}/20 decoded_images={decoded} console_page_errors={sum("console=" in x for x in errs)}')
 if errs:print('\n'.join(errs));return 1
 print('RENDER PASS');return 0
p=argparse.ArgumentParser();p.add_argument('base',nargs='?');p.add_argument('--screenshots',action='store_true');a=p.parse_args();srv=None
if a.base:base=a.base.rstrip('/')+'/'
else:srv=make_server();threading.Thread(target=srv.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{srv.server_port}/'
try:sys.exit(asyncio.run(run(base,a.screenshots)))
finally:
 if srv:srv.shutdown();srv.server_close()
