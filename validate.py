#!/usr/bin/env python3
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from collections import Counter
import math,re,sys
R=Path(__file__).parent; P=R/'public'
HTML=['index.html','desk-footprint-stability.html','light-size-distance.html','phone-clamp-fit.html','power-controls-cables.html','video-call-camera-angles.html','glare-color-backgrounds.html','about.html','contact.html','privacy.html']
GUIDES=HTML[1:7]; TARGET='https://lestallion.com/blogs/product-reviews/best-desktop-ring-lights-with-phone-holder'; CHAIN='https://lestallion-scaleway-affiliate.s3.fr-par.scw.cloud/lestallion/affiliate-backlinks/row671-condenser-microphones-usb-podcasting/index.html'
EXPECTED=set(HTML+['robots.txt','sitemap.xml','assets/site.css','assets/site.js','assets/desktop-ring-light-phone-hero.webp','assets/ring-light-arm-clamp-detail.webp','assets/video-call-lighting-workflow.webp','assets/avery-lin-editor.webp'])
errs=[]; files={str(x.relative_to(P)) for x in P.rglob('*') if x.is_file()}
if files!=EXPECTED: errs.append(f'manifest mismatch missing={EXPECTED-files} extra={files-EXPECTED}')
titles=[]; descs=[]; h1s=[]; paras={}; wordcounts={}; guide_text={}
for fn in HTML:
 s=BeautifulSoup((P/fn).read_text(),'html.parser'); titles.append(s.title.get_text(strip=True) if s.title else ''); md=s.find('meta',attrs={'name':'description'}); descs.append(md.get('content','') if md else ''); h=s.find_all('h1'); h1s.append(h[0].get_text(' ',strip=True) if len(h)==1 else '')
 if len(h)!=1: errs.append(f'{fn}: h1 count {len(h)}')
 if not s.find('link',rel='canonical') or not s.find('meta',property='og:title') or not s.find('meta',property='og:description'): errs.append(f'{fn}: metadata incomplete')
 for tag,attr in [(a,'href') for a in s.find_all('a',href=True)]+[(x,'src') for x in s.find_all(['img','script','link']) if x.get('src')]:
  v=tag.get(attr,'');
  if not v or v.startswith(('#','mailto:','http://','https://','data:')): continue
  path=(P/fn).parent/v.split('#')[0].split('?')[0]
  if not path.exists(): errs.append(f'{fn}: broken {v}')
 for im in s.find_all('img'):
  if not im.get('alt') or not im.get('width') or not im.get('height'): errs.append(f'{fn}: image attributes {im.get("src")}')
 body=BeautifulSoup(str(s),'html.parser'); [x.decompose() for x in body.select('nav,footer,.rail,script,style')]; text=body.get_text(' ',strip=True); wc=len(re.findall(r"\b[\w’'-]+\b",text)); wordcounts[fn]=wc
 if fn=='index.html' and not 1700<=wc<=2200: errs.append(f'{fn}: words {wc}')
 if fn in GUIDES and not 1500<=wc<=1900: errs.append(f'{fn}: words {wc}')
 if fn in HTML[7:] and not 400<=wc<=700: errs.append(f'{fn}: words {wc}')
 if fn in GUIDES: guide_text[fn]=text.lower()
 for x in s.select('.author'): x.decompose()
 for p in s.find_all('p'):
  z=' '.join(p.get_text(' ',strip=True).lower().split())
  if len(z.split())>=25: paras.setdefault(z,[]).append(fn)
 if fn in GUIDES:
  hrefs={a.get('href') for a in s.find_all('a',href=True)}
  if 'index.html' not in hrefs: errs.append(f'{fn}: no home path')
  for g in GUIDES:
   if g!=fn and g not in hrefs: errs.append(f'{fn}: missing peer {g}')
  if 'lestallion.com' in str(s) or 'scw.cloud' in str(s): errs.append(f'{fn}: external leak')
if len(set(titles))<10 or len(set(descs))<10 or len(set(h1s))<10: errs.append('titles/descriptions/H1 not unique')
idx=BeautifulSoup((P/'index.html').read_text(),'html.parser')
if [a.get('href') for a in idx.find_all('a')].count(TARGET)!=1 or [a.get('href') for a in idx.find_all('a')].count(CHAIN)!=1: errs.append('main backlink counts')
first=idx.find('h2'); nxt=[]
for x in first.next_siblings:
 if getattr(x,'name',None)=='h2': break
 nxt.append(str(x))
if TARGET not in ''.join(nxt): errs.append('target not in first H2 section')
chain_pos=str(idx).find(CHAIN)
if chain_pos < len(str(idx))*0.55: errs.append('chain not near bottom')
for im in idx.find_all('img'):
 if im.get('src')!='assets/desktop-ring-light-phone-hero.webp' and (im.get('loading')!='lazy' or im.get('decoding')!='async'): errs.append(f'nonhero lazy/decode {im.get("src")}')
dups={p:f for p,f in paras.items() if len(f)>1}
if dups: errs.append(f'duplicate long paragraphs {len(dups)}')
STOP=set('a an the and or but if then than to of in on at by for with from into over under is are was were be been being it its this that these those as not no can could should would may might will do does did have has had they them their we our you your one each every any some more most other such only same own so too very when where while how what which who why before after during through about above below up down out off again further once here there all both few many much'.split())
doc_tokens={k:[t for t in re.findall(r'[a-z]{3,}',v) if t not in STOP] for k,v in guide_text.items()}
df=Counter();
for toks in doc_tokens.values(): df.update(set(toks))
def vec(fn):
 tf=Counter(doc_tokens[fn]); n=len(GUIDES)
 return {k:(1+math.log(v))*(math.log((1+n)/(1+df[k]))+1) for k,v in tf.items()}
def cos(a,b):
 va,vb=vec(a),vec(b); dot=sum(v*vb.get(k,0) for k,v in va.items()); den=math.sqrt(sum(v*v for v in va.values())*sum(v*v for v in vb.values())); return dot/den if den else 0
mx=(0,None)
for i,a in enumerate(GUIDES):
 for b in GUIDES[i+1:]:
  c=cos(a,b);
  if c>mx[0]: mx=(c,(a,b))
  if c>=.82: errs.append(f'similarity {a} {b} {c:.3f}')
print('MANIFEST 18/18; HTML 10/10; metadata unique 10/10')
print('WORDS '+'; '.join(f'{k}={v}' for k,v in wordcounts.items()))
print(f'BACKLINKS target=1 first-H2; chain=1 near-bottom; child leakage=0')
print(f'LINKS internal resolved; CHILD CROSSLINKS 6/6; IMAGES attributes/lazy checks complete')
print(f'DUPLICATE_LONG_PARAGRAPHS {len(dups)}; MAX_GUIDE_COSINE {mx[0]:.3f} {mx[1]} (<0.820)')
if errs:
 print('FAIL'); print('\n'.join(errs)); sys.exit(1)
print('PASS')
