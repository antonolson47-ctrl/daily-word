#!/usr/bin/env python3
"""Build The Daily Word static site: content/ -> docs/ (served by GitHub Pages from main:/docs)."""
import os, re, json, shutil, html, sys, datetime
import markdown
ROOT=os.path.dirname(os.path.abspath(__file__)); C=os.path.join(ROOT,'content'); OUT=os.path.join(ROOT,'docs')
BASE=''
# ---- analytics / Search Console config (analytics.json). Empty values emit nothing.
def _analytics():
    try: return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'analytics.json')))
    except Exception: return {}
_A=_analytics(); GA_ID=_A.get('ga4_measurement_id','').strip(); GTM_ID=_A.get('gtm_container_id','').strip(); GSC_TOKEN=_A.get('google_site_verification','').strip()
def analytics_head():
    out=''
    if GSC_TOKEN: out+=f'<meta name="google-site-verification" content="{html.escape(GSC_TOKEN)}">'
    if GTM_ID: out+=f'<script async src="https://www.googletagmanager.com/gtm.js?id={GTM_ID}"></script>\n<script>\n  window.dataLayer = window.dataLayer || [];\n  function gtag(){{dataLayer.push(arguments);}}\n  gtag(\'js\', new Date());\n</script>'
    return out
def md(t): return markdown.markdown(t,extensions=['tables','md_in_html'])
# Render plain URLs in verse Sources and Dig Deeper as links, preserving existing links.
_VERSE_URL=re.compile(
 r'https?://[^\s<>"“”]+'
 r'|(?<![\w./@-])(?:www\.)?(?:[a-zA-Z0-9-]+\.)+(?:com|org|net|edu|gov|de|uk|il|va|info|io)(?![\w-])(?:/[^\s<>"“”]*)?'
 r'|(?<![\w./-])\d+-\d+\.htm\b',re.I)

def url_spans(text,previous=None):
 """Yield text and optional destinations for plain URLs."""
 pos=0
 for m in _VERSE_URL.finditer(text):
  u=m.group()
  while u:
   end=u[-1]
   if end in ".,;:!?\"'”’":
    u=u[:-1]; continue
   if end in ')]}':
    opening={')':'(',']':'[','}':'{'}[end]
    if u.count(end)>u.count(opening):
     u=u[:-1]; continue
   break
  target=None
  if re.fullmatch(r'\d+-\d+\.htm',u,re.I):
   if previous and previous.startswith('https://biblehub.com/text/') and text[:m.start()].endswith(' and '):
    target=previous.rsplit('/',1)[0]+'/'+u
  else:
   target=u if re.match(r'^https?://',u,re.I) else 'https://'+u
   previous=target
  if target:
   yield text[pos:m.start()],None
   yield u,target
   pos=m.start()+len(u)
 yield text[pos:],None

def link_verse_sources(rendered):
 def section(m):
  protected=[]; previous=None; out=[m.group(1)]
  for part in re.split(r'(<[^>]+>)',m.group(2)):
   if part.startswith('<') and part.endswith('>'):
    t=re.match(r'<\s*(/)?\s*([a-zA-Z0-9]+)',part)
    if t:
     close,name=t.group(1),t.group(2).lower()
     if name in ('a','code','pre','script','style'):
      if close:
       if name in protected:
        del protected[len(protected)-1-protected[::-1].index(name):]
      else: protected.append(name)
     if name=='a' and not close:
      href=re.search(r"""\bhref=["']([^"']+)["']""",part)
      if href: previous=html.unescape(href.group(1))
    out.append(part)
   elif protected or not part:
    out.append(part)
   else:
    spans=list(url_spans(html.unescape(part),previous))
    if not any(target for _,target in spans):
     out.append(part); continue
    for text,target in spans:
     if target:
      attrs='' if re.match(r'^https?://(?:www\.)?dailywordptl\.com(?:[/:?#]|$)',target,re.I) else ' target="_blank" rel="noopener noreferrer"'
      out.append(f'<a href="{html.escape(target,quote=True)}"{attrs}>{html.escape(text,quote=False)}</a>')
      previous=target
     else: out.append(html.escape(text,quote=False))
  return ''.join(out)
 return re.sub(r'(<h2[^>]*>(?:Sources|References|Dig Deeper\b.*?)</h2>)(.*?)(?=<h[12]\b|<figure class=band|<div class=sub|\Z)',section,rendered,flags=re.S|re.I)

def link_source_markdown(text):
 tick=chr(96)
 protected=re.compile(r'(!?\[[^\]]*\]\((?:[^\s()]|\((?:[^\s()]|\([^\s()]*\))*\))+\)|<https?://[^>]+>|<a\b[^>]*>.*?</a>|'+tick+'[^'+tick+']*'+tick+r')')
 bits=protected.split(text)
 previous=None
 for i in range(0,len(bits),2):
  out=[]
  for u,target in url_spans(bits[i],previous):
   if target:
    out.append(f'[{u}]({target})'); previous=target
   else: out.append(u)
  bits[i]=''.join(out)
  if i+1<len(bits):
   m=re.search(r'\]\(((?:[^\s()]|\((?:[^\s()]|\([^\s()]*\))*\))+)\)',bits[i+1])
   if m: previous=m.group(1)
 return ''.join(bits)

def more(label):
    return f'<span class=more>{html.escape(label)} <span aria-hidden=true>→</span></span>'
def load(p):
    s=open(p,encoding='utf-8').read(); meta={}
    if s.startswith('---'):
        _,fm,s=s.split('---',2)
        for l in fm.strip().splitlines():
            if ':' in l:
                k,v=l.split(':',1); v=v.strip()
                if v.startswith('[') or v.startswith('{'): v=json.loads(v)
                meta[k.strip()]=v
    return meta,s.strip()
SUB='<div class=sub><h2 style="border:0;margin-top:0">✉ Get the Daily Word by email (free)</h2><p class=src>One New Testament verse each morning, with the scene, the Greek, Latin and English, and a story.</p><iframe src="https://dailywordptl.substack.com/embed" title="Subscribe to The Daily Word on Substack" loading=lazy frameborder=0 scrolling=no></iframe><p style="text-align:center;margin:6px 0 10px"><a class=subbtn href="https://dailywordptl.substack.com/subscribe">Subscribe on Substack →</a></p></div>'
def page(title,body,desc='',hero=None):
    return f'''<!doctype html><html lang=en><head><meta charset=utf-8>{analytics_head()}<meta name=viewport content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · The Daily Word</title><meta name=description content="{html.escape(desc)}">
<link rel=preconnect href=https://fonts.googleapis.com><link href="https://fonts.googleapis.com/css2?family=Noto+Serif:ital,wght@0,400;0,600;0,700;1,400&display=swap" rel=stylesheet>
<link rel=stylesheet href="{BASE}/static/style.css"></head><body>
<div class=bar><a href="{BASE}/"><b>✠ The Daily Word</b></a><button class=menu aria-label=Menu onclick="document.querySelector('.bar nav').classList.toggle('open')">☰</button>
<nav><a href="{BASE}/verses/">Verses</a><a href="{BASE}/pilgrimage/">Pilgrimage</a><a href="{BASE}/pilgrimage/st-michael/">St Michael</a><a href="{BASE}/saints/">Saints</a><a href="{BASE}/church-year/">Church Year</a><a href="{BASE}/music/">Music</a><a href="{BASE}/timeline/">Timeline</a><a href="{BASE}/gallery/">Gallery</a><a href="{BASE}/intelligent-design/">Intelligent Design</a><a href="{BASE}/search/" aria-label="Search">🔍 Search</a><a href="{BASE}/about/">About</a><a class=subnav href="https://dailywordptl.substack.com/subscribe">Subscribe</a></nav></div>
<main>{body}</main><script src="{BASE}/static/rotate.js"></script><script src="{BASE}/static/churchyear.js"></script><footer>The Daily Word · Scripture quotations marked ESV are from the ESV® Bible (The Holy Bible, English Standard Version®), © 2001 by Crossway, a publishing ministry of Good News Publishers. Used by permission. All rights reserved.<br>Greek: SBL Greek New Testament (SBLGNT), © 2010 Society of Biblical Literature and Logos Bible Software. KJV and Vulgate: public domain.<br>Travel facts change. Always confirm before you go.</footer></body></html>'''
SITE='https://dailywordptl.com'
# ---- media on Cloudflare R2 (Dec 2026): art/ and maps/ are served from MEDIA_BASE_URL instead of docs/static/.
# Set DAILYWORD_MEDIA_BASE_URL="" to build the old way (art/maps copied into docs/static, local /static paths).
MEDIA_BASE_URL=os.environ.get("DAILYWORD_MEDIA_BASE_URL","https://media.dailywordptl.com").rstrip("/")
MEDIA_DIRS=('art','maps')
# static/art and static/maps are kept on R2 and are not tracked in git (Dec 23 2026). When a local folder is
# missing, fall back to data/media-manifest.json (refresh it with scripts/update_media_manifest.py after adding media).
MEDIA_MANIFEST=os.path.join(ROOT,'data','media-manifest.json')
_MEDIA_INDEX={}
def media_index(d):
    """{relative name: None if the file is local, else manifest entry [bytes, width, height]} for static/<d>."""
    if d in _MEDIA_INDEX: return _MEDIA_INDEX[d]
    base=os.path.join(ROOT,'static',d)
    try: man=json.load(open(MEDIA_MANIFEST,encoding='utf-8')).get(d,{})
    except Exception: man={}
    if not os.path.isdir(base):
        idx=dict(man)
        if not man: print(f'WARNING: static/{d} is absent and data/media-manifest.json has no {d} entries')
    else:
        idx={}
        for dp,dn,fn in os.walk(base):
            for f in fn:
                p=os.path.join(dp,f); idx[os.path.relpath(p,base).replace(os.sep,'/')]=None  # None = read from disk
    _MEDIA_INDEX[d]=idx
    return idx
def media_exists(d,name):
    return bool(name) and name in media_index(d)
def media_info(d,name):
    """(size_bytes, (width,height) or None) for static/<d>/<name>, or None if it does not exist."""
    idx=media_index(d)
    if name not in idx: return None
    ent=idx[name]
    if ent is None:
        p=os.path.join(ROOT,'static',d,name)
        return os.path.getsize(p),(img_size(p) if d=='art' else None)
    return ent[0],(tuple(ent[1:3]) if len(ent)>=3 else None)
def copy_static():
    """Copy static/ into docs/static/; when MEDIA_BASE_URL is set, skip art/ and maps/ (they live on R2)."""
    src=os.path.join(ROOT,'static'); dst=os.path.join(OUT,'static')
    if not MEDIA_BASE_URL:
        shutil.copytree(src,dst); return
    os.makedirs(dst)
    for name in sorted(os.listdir(src)):
        if name in MEDIA_DIRS: continue
        a=os.path.join(src,name); b=os.path.join(dst,name)
        if os.path.isdir(a): shutil.copytree(a,b)
        else: shutil.copy2(a,b)
def rewrite_media_urls():
    """Point every /static/art/ and /static/maps/ reference in docs/ at MEDIA_BASE_URL, and drop any leftover copies."""
    if not MEDIA_BASE_URL: return
    for d in MEDIA_DIRS:
        p=os.path.join(OUT,'static',d)
        if os.path.isdir(p): shutil.rmtree(p)
    exts=('.html','.js','.css','.json','.xml','.txt','.svg','.webmanifest','.ics')
    changed=0
    for dp,dn,fn in os.walk(OUT):
        for f in fn:
            if not f.lower().endswith(exts): continue
            p=os.path.join(dp,f)
            try: t=open(p,encoding='utf-8').read()
            except (UnicodeDecodeError,OSError): continue
            n=t
            for d in MEDIA_DIRS:
                n=n.replace(f'{SITE}/static/{d}/',f'{MEDIA_BASE_URL}/{d}/')
                n=n.replace(f'/static/{d}/',f'{MEDIA_BASE_URL}/{d}/')
            if n!=t:
                open(p,'w',encoding='utf-8').write(n); changed+=1
    print(f'media: art/maps served from {MEDIA_BASE_URL}; rewrote references in {changed} files')
INDEX=[]
OGMAP=[('pilgrimage/st-michael','og-stmichael'),('pilgrimage/camino','og-camino'),('pilgrimage','og-pilgrimage'),('saints','og-saints'),('verses','og-verses'),('timeline','og-timeline'),('gallery','og-gallery')]
def ogimg(rel):
    r=rel.strip('/')
    for pre,img in OGMAP:
        if r==pre or r.startswith(pre+'/'): return img
    return 'og-home'
LBL={'church-year':'Church Year','meditations':'Meditations','verses':'Verses','pilgrimage':'Pilgrimage','saints':'Saints','music':'Music'}
def homecrumb(r,h):
    m=re.search(r'<main>(\s*)(<div class=crumb>)?',h)
    if not m: return h
    if m.group(2):
        i=m.end()
        if h[i:i+20].startswith('<a href="/">Home'): return h
        return h[:i]+'<a href="/">Home</a> › '+h[i:]
    segs=[s for s in r.split('/') if s][:-1]; parts=['<a href="/">Home</a>']
    for k in range(len(segs)):
        parts.append(f'<a href="/{"/".join(segs[:k+1])}/">{LBL.get(segs[k],segs[k].replace("-"," ").title())}</a>')
    return h[:m.end()]+'<div class=crumb>'+' › '.join(parts)+'</div>'+h[m.end():]
# ---- social previews (SEO step 2): better meta descriptions, page-specific og:image, og:type.
GENERIC_DESC='A New Testament verse each day in Greek, Latin and English, plus pilgrimage guides and the lives of the saints.'
PAGE_DESC={
 'about':'About The Daily Word: one New Testament verse a day in Greek, Latin and English, with the setting, the key words and the story behind it.',
 'verses':'Verse Archive: every daily Verse of the Day from The Daily Word, in Greek (or Hebrew), Latin and English, with the scene, key words and a story.',
 'pilgrimage':'Pilgrimage guides from The Daily Word: the Camino de Santiago, St Michael\'s Line, Rome, the Holy Land, Assisi and more, compiled from trusted pilgrim sources.',
 'gallery':'Gallery: original paintings made for The Daily Word, new adaptations inspired by the Old Masters, from the Last Supper to Mont-Saint-Michel.',
 'church-year/feasts':'Feast days of the Church year, 2026–27: movable feasts and fixed feasts and saints, following the General Roman Calendar with Lutheran commemorations noted.',
 'church-year/meditations':'Meditations through the year: Advent, Christmas, Epiphany, Lent, Holy Week, Easter, Pentecost and Ordinary Time meditations with readings.',
 'church-year/sundays':'Sunday readings for 2026–27 (Year B) from the Revised Common Lectionary, with Catholic differences noted, linked to the daily meditations.',
 'church-year/through-the-year':'Every daily verse from The Daily Word, sorted by the season of the Church year in which it was published, from October 2026 through Advent.',
}
def social_desc(r,title,desc):
    """Meta/OG description: keep good ones; replace the generic fallback and bare verse references with something specific."""
    if desc==GENERIC_DESC or not desc:
        if r in PAGE_DESC: return PAGE_DESC[r]
        mm=re.match(r'church-year/meditations/([^/]+)$',r)
        if mm:
            name=title.replace(' · The Daily Word','').replace(' Meditations','')
            return f'{name} meditations: Sunday and daily readings with reflections for this season of the Church year, from The Daily Word.'
    return desc
def plain_text(t):
    t=re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',t); t=re.sub(r'<[^>]+>','',t); return re.sub(r'\s+',' ',t.replace('*','')).strip()
def clip_text(t,n):
    if len(t)<=n: return t
    cut=t[:n-1]; i=cut.rfind(' ')
    return cut[:i].rstrip(' ,;:—-"“\'')+'…'
def verse_desc(m):
    """Verse page description (<160 chars): 'Ref: subtitle. scene…' or 'Ref — "KJV text" scene…'."""
    ref=m['ref']; t=(m.get('title') or '').strip()
    scene=plain_text(re.sub(r'^#+\s.*$','',m.get('body','').split('<!--texts-->')[0],flags=re.M))
    sents=[x for x in re.split(r'(?<=[.!?])\s+(?=[A-Z"“])',scene) if x]
    if t and t!=ref: out=f'{ref}: {t}'+('' if t[-1] in '.!?' else '.')
    else: out=f'{ref} — "'+clip_text(plain_text(m.get('kjv','')),100)+'"'
    for x in sents:
        cand=out+' '+x
        if len(cand)<=157: out=cand
        elif len(out)<90 and 157-len(out)-1>=50: out=clip_text(cand,157); break
        else: break
    return clip_text(out,157)
def img_size(path):
    """(width,height) of a PNG/JPEG/GIF/WebP file, or None."""
    import struct
    try:
        with open(path,'rb') as f: d=f.read(1<<20)
        if d[:8]==b'\x89PNG\r\n\x1a\n': return struct.unpack('>II',d[16:24])
        if d[:6] in (b'GIF87a',b'GIF89a'): return struct.unpack('<HH',d[6:10])
        if d[:4]==b'RIFF' and d[8:12]==b'WEBP':
            c=d[12:16]
            if c==b'VP8X': return (1+int.from_bytes(d[24:27],'little'),1+int.from_bytes(d[27:30],'little'))
            if c==b'VP8 ': return (struct.unpack('<H',d[26:28])[0]&0x3fff,struct.unpack('<H',d[28:30])[0]&0x3fff)
            if c==b'VP8L':
                b=int.from_bytes(d[21:25],'little'); return ((b&0x3fff)+1,((b>>14)&0x3fff)+1)
        if d[:2]==b'\xff\xd8':
            i=2
            while i<len(d)-9:
                if d[i]!=0xff: i+=1; continue
                mk=d[i+1]
                if mk in (0xd8,0x01) or 0xd0<=mk<=0xd7: i+=2; continue
                ln=struct.unpack('>H',d[i+2:i+4])[0]
                if mk in (0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf):
                    h,w=struct.unpack('>HH',d[i+5:i+9]); return (w,h)
                i+=2+ln
    except Exception: pass
    return None
def social_image(r,h,default):
    """og:image / twitter:image: verse card on verse pages, hero art on saint pages (if landscape and large enough), else the section default."""
    cand=None
    if re.match(r'verses/\d{4}-\d{2}-\d{2}-',r):
        m=re.search(r'<img class=v[^>]*\ssrc="(/static/img/verses/[^"]+)"',h); cand=m.group(1) if m else None
    elif re.match(r'saints/[^/]+$',r):
        m=re.search(r"background-image:[^;]*?url\((/static/art/[^)'\"]+\.jpg)\)",h); cand=m.group(1) if m else None
    if not cand: return default,None
    rel=cand.lstrip('/')
    if rel.startswith('static/art/'):
        info=media_info('art',rel[len('static/art/'):]); nbytes,size=(info if info else (0,None))
    else:
        p=os.path.join(ROOT,rel); size=img_size(p); nbytes=os.path.getsize(p) if size else 0
    if not size or size[0]<600 or size[1]>size[0]*1.05 or nbytes>5*1024*1024: return default,None
    return SITE+cand,size
# ---- schema.org JSON-LD structured data (SEO step 1): Article on verse and saint pages, WebSite + Organization on the home page.
ORG={'@type':'Organization','name':'The Daily Word','url':SITE+'/'}
_FIRST=None
def first_added(path):
    """Date (YYYY-MM-DD) of the first commit that added a repo file; today if new/uncommitted."""
    global _FIRST
    if _FIRST is None:
        import subprocess
        _FIRST={}; cur=None
        try:
            for l in subprocess.run(['git','-C',ROOT,'log','--diff-filter=A','--name-only','--format=@@%cs'],capture_output=True,text=True,check=True).stdout.splitlines():
                if l.startswith('@@'): cur=l[2:]
                elif l: _FIRST.setdefault(l,cur)
        except Exception: pass
    return _FIRST.get(path) or datetime.date.today().isoformat()
def ldjson(r,h,url,title,desc):
    head=title.replace(' · The Daily Word','')
    if r=='':
        data={'@context':'https://schema.org','@graph':[{'@type':'WebSite',**{k:v for k,v in ORG.items() if k!='@type'},'description':desc},{k:v for k,v in ORG.items()}]}
    else:
        v=re.match(r'verses/(\d{4}-\d{2}-\d{2})-',r); s=re.match(r'saints/([^/]+)$',r)
        if not (v or s): return h
        if v:
            date=v.group(1); im=re.search(r'<img class=v[^>]*\ssrc="([^"]+)"',h)
        else:
            date=first_added(f'content/saints/{s.group(1)}.md'); im=re.search(r"background-image:[^;]*?url\((/static/art/[^)'\"]+\.jpg)\)",h)
        data={'@context':'https://schema.org','@type':'Article','headline':head,'datePublished':date,'author':ORG,'publisher':ORG}
        if im: data['image']=SITE+im.group(1) if im.group(1).startswith('/') else im.group(1)
        data['mainEntityOfPage']={'@type':'WebPage','@id':url}
        if desc and desc!=head: data['description']=desc
    j=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
    return h.replace('</head>','<script type="application/ld+json">'+j+'</script></head>',1)
# ---- BreadcrumbList JSON-LD (Dec 2026): mirrors the visible breadcrumb trail (<div class=crumb>) and ends with the page itself.
def breadcrumb_ld(r,h,url,title):
    if not r: return h  # home page: no trail needed
    m=re.search(r'<div class=crumb>(.*?)</div>',h,re.S)
    trail=[]
    if m:
        for href,label in re.findall(r'<a href="([^"]*)"[^>]*>(.*?)</a>',m.group(1),re.S):
            name=html.unescape(re.sub(r'<[^>]+>','',label)).strip()
            trail.append((name,SITE+href if href.startswith('/') else href))
    if not trail or trail[0][1]!=SITE+'/': trail.insert(0,('Home',SITE+'/'))
    head=title.replace(' · The Daily Word','')
    head=re.sub(r' · Church Year$','',head).strip() or r.rsplit('/',1)[-1].replace('-',' ').title()
    if trail[-1][1]!=url: trail.append((head,url))
    data={'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[
        {'@type':'ListItem','position':i,'name':n,'item':u} for i,(n,u) in enumerate(trail,1)]}
    j=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\/')
    return h.replace('</head>','<script type="application/ld+json">'+j+'</script></head>',1)
def write(rel,h):
    r=rel.strip('/')
    if r: h=homecrumb(r,h)
    url=SITE+'/'+(r+'/' if r else '')
    t=re.search(r'<title>(.*?)</title>',h,re.S); title=html.unescape(t.group(1)) if t else 'The Daily Word'
    d=re.search(r'<meta name=description content="(.*?)">',h); desc=html.unescape(d.group(1)) if d and d.group(1) else 'A New Testament verse each day in Greek, Latin and English, plus pilgrimage guides and the lives of the saints.'
    desc=social_desc(r,title,desc)
    img=f"{SITE}/static/og/{ogimg(rel)}.jpg"; e=html.escape
    simg,ssize=social_image(r,h,img)
    dims=f'<meta property=og:image:width content={ssize[0]}><meta property=og:image:height content={ssize[1]}>' if ssize else ('' if simg!=img else '<meta property=og:image:width content=1200><meta property=og:image:height content=630>')
    otype='article' if re.match(r'(verses/\d{4}-\d{2}-\d{2}-|saints/[^/]+$)',r) else 'website'
    og=(f'<meta property=og:type content={otype}><meta property=og:site_name content="The Daily Word"><meta property=og:title content="{e(title)}"><meta property=og:description content="{e(desc)}">'
        f'<meta property=og:url content="{url}"><meta property=og:image content="{simg}">{dims}'
        f'<meta name=twitter:card content=summary_large_image><meta name=twitter:title content="{e(title)}"><meta name=twitter:description content="{e(desc)}"><meta name=twitter:image content="{simg}"><link rel=canonical href="{url}">')
    dm=re.search(r'<meta name=description content="(.*?)">',h)
    if dm: h=h[:dm.start()]+f'<meta name=description content="{e(desc)}">'+h[dm.end():]
    else: h=h.replace('</title>','</title><meta name=description content="'+e(desc)+'">',1)
    h=h.replace('</head>',og+'</head>',1)
    h=ldjson(r,h,url,title,desc)
    h=breadcrumb_ld(r,h,url,title)
    if r and r!='search':
        m=re.search(r'<main>(.*?)</main>',h,re.S); body=m.group(1) if m else ''
        body=re.sub(r'<(script|style|figure|iframe)[^>]*>.*?</\1>',' ',body,flags=re.S)
        txt=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',body))).strip()
        sec=r.split('/')[0].capitalize() if '/' in r or r in ('verses','saints','pilgrimage') else 'Page'
        if r.startswith('pilgrimage/'): sec='Pilgrimage'
        INDEX.append({'t':title.replace(' · The Daily Word',''),'u':'/'+r+'/','s':sec,'d':desc[:160],'x':txt[:1500]})
    h=re.sub(r'<a (?![^>]*target=)([^>]*href="https?://(?!dailywordptl\.com)[^"]*"[^>]*)>',r'<a \1 target="_blank" rel="noopener noreferrer">',h)
    p=os.path.join(OUT,r,'index.html'); os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'w',encoding='utf-8').write(h)
def art(name):
    n=name.rsplit('.',1)[0] if name else None
    return n if n and media_exists('art',n+'.jpg') else None
def bg(n,shade='linear-gradient(#0000 40%,#000a)'):
    j=f'{BASE}/static/art/{n}.jpg'; w=f'{BASE}/static/art/{n}.webp'
    return f'background-image:{shade},url({j});background-image:{shade},image-set(url({w}) type("image/webp"),url({j}) type("image/jpeg"))'
def hero(meta,title,sub='',rotate=None):
    n=art(meta.get('hero')); st=f' style=\'{bg(n)}\'' if n else ''
    rot=''
    if rotate:
        rot=' data-rotate=\''+json.dumps([bg(x) for x in rotate])+'\''
    cr=f'<p class=credit>{meta["hero_credit"]}</p>' if n and meta.get('hero_credit') else ''
    return f'<div class="hero tall"{st}{rot}>{html.escape(title)}<small>{html.escape(sub)}</small></div>'+cr
def addmap(m,b):
    if not m.get('map'): return b
    fig=f'\n\n<figure class=map><a href="{BASE}/static/maps/{m["map"]}"><img src="{BASE}/static/maps/{m["map"]}" alt="{html.escape(m.get("map_alt","Map"))}" loading=lazy></a><figcaption>{html.escape(m.get("map_caption",""))} Tap to enlarge.</figcaption></figure>\n\n'
    for key in ('\n## Good to know','\n## '):
        i=b.find(key)
        if i>=0: return b[:i]+fig+b[i:]
    return b+fig
def band(n,cap):
    return f'<figure class=band><picture><source srcset="{BASE}/static/art/{n}-600.webp 600w,{BASE}/static/art/{n}.webp 1280w" sizes="(max-width:760px) 100vw,760px" type=image/webp><img src="{BASE}/static/art/{n}.jpg" alt="{html.escape(cap)}" loading=lazy></picture><figcaption>{html.escape(cap)} · <a href="{BASE}/gallery/">Gallery</a></figcaption></figure>'
GALLERY=[('last-supper','The Last Supper','after Leonardo da Vinci'),('sermon-on-the-mount','The Sermon on the Mount','after Carl Bloch'),('calling-fishermen','The Calling of the Fishermen','in the manner of the Old Masters'),('pieta','Pietà','after Michelangelo\'s statue in St Peter\'s'),('st-michael-dragon','St Michael Defeating the Dragon','after Raphael and Guido Reni'),('pilgrim-camino','A Pilgrim at Sunrise near Santiago','in the classical landscape tradition'),('mont-saint-michel','Mont-Saint-Michel at Tide','after J. M. W. Turner'),('skellig-michael','Skellig Michael','in the Romantic tradition')]
def verified(meta,rel):
    if 'last_verified' not in meta: sys.exit(f'ERROR: {rel} missing last_verified')
    return f'<p class=src><b>Last verified:</b> {meta["last_verified"]}. Prices, hours and rules change: confirm with the official source before you go.</p>'

def write_sitemap():
    """Write docs/sitemap.xml (every public page, with lastmod) and docs/robots.txt. Runs at the end of every build,
    so publish_verse.py and the saint-page flow keep the sitemap current with no extra step.
    lastmod = date of the last commit that touched the page, or today if the page is new/changed in the working tree."""
    import subprocess, urllib.parse
    today=datetime.date.today().isoformat(); last={}
    try:
        cur=None
        for l in subprocess.run(['git','-C',ROOT,'log','--name-only','--format=@@%cs','--','docs'],capture_output=True,text=True,check=True).stdout.splitlines():
            if l.startswith('@@'): cur=l[2:]
            elif l and l not in last: last[l]=cur
        dirty=set()
        for l in subprocess.run(['git','-C',ROOT,'status','--porcelain','--','docs'],capture_output=True,text=True,check=True).stdout.splitlines():
            dirty.add(l[3:].strip().strip('"'))
    except Exception: dirty=set()
    top=os.path.basename(OUT); urls=[]
    for dp,dn,fn in os.walk(OUT):
        if 'index.html' not in fn: continue
        rel=os.path.relpath(dp,OUT).replace(os.sep,'/'); rel='' if rel=='.' else rel
        if rel=='search' or rel.startswith('static'): continue
        f=f'{top}/{rel}/index.html' if rel else f'{top}/index.html'
        lm=today if (f in dirty or f not in last) else last[f]
        urls.append((SITE+'/'+(urllib.parse.quote(rel)+'/' if rel else ''),lm))
    urls.sort()
    x='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{html.escape(u)}</loc><lastmod>{m}</lastmod></url>\n' for u,m in urls)+'</urlset>\n'
    open(os.path.join(OUT,'sitemap.xml'),'w',encoding='utf-8').write(x)
    open(os.path.join(OUT,'robots.txt'),'w').write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
    print(f'sitemap: {len(urls)} urls')
def build():
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT); copy_static()
    open(os.path.join(OUT,'.nojekyll'),'w').close()
    # ---- verses
    vs=[]
    for f in sorted(os.listdir(os.path.join(C,'verses'))):
        if f.endswith('.md'):
            m,b=load(os.path.join(C,'verses',f)); m['slug']=f[:-3]; m['body']=b; vs.append(m)
    vs.sort(key=lambda m:m['date'])
    esv=sum(int(m.get('verse_count',1)) for m in vs)
    for dp,_,fs in os.walk(os.path.join(C,'pilgrimage')):
        for f in fs:
            if f.endswith('.md'): esv+=int(load(os.path.join(dp,f))[0].get('esv_verses',0))
    if os.path.exists(os.path.join(C,'intelligent-design.md')): esv+=int(load(os.path.join(C,'intelligent-design.md'))[0].get('esv_verses',0))
    for i,m in enumerate(vs):
        heb=m.get('lang')=='he'
        grattr=' dir=rtl lang=he style="font-family:\'SBL Hebrew\',\'Ezra SIL\',Cardo,\'Times New Roman\',serif;font-size:28px;line-height:1.6;text-align:right"' if heb else ''
        rows=f'''<div class=card><div class=row><div class=k>{html.escape(m.get('orig_label','Greek · SBLGNT'))}</div><div class=gr{grattr}>{html.escape(m['greek'])}</div><div class=it>{html.escape(m.get('translit',''))}</div></div>
<div class=row><div class=k>Latin · Vulgate</div>{html.escape(m['latin'])}</div><div class=row><div class=k>KJV</div>{html.escape(m['kjv'])}</div><div class=row><div class=k>ESV</div>{html.escape(m['esv'])}</div></div>'''
        nav=[]
        if i>0: nav.append(f'<a href="{BASE}/verses/{vs[i-1]["slug"]}/">← {vs[i-1]["ref"]}</a>')
        nav.append(f'<a href="{BASE}/verses/">Archive</a>')
        if i<len(vs)-1: nav.append(f'<a href="{BASE}/verses/{vs[i+1]["slug"]}/">{vs[i+1]["ref"]} →</a>')
        d=datetime.date.fromisoformat(m['date'])
        body=(hero(m,m['ref'],m.get('title','')) if m.get('hero') else '')+f'''<div class=k>Verse a Day #{m['number']} · {d:%B} {d.day}, {d.year}</div><h1>{m['ref']}</h1><span class=badge>Alignment: {html.escape(m.get('alignment','—'))}</span>
<img class=v style="margin-top:12px" src="{BASE}/static/img/verses/{m['image']}" alt="{m['ref']} in {'Hebrew' if m.get('lang')=='he' else 'Greek'}, Latin and English">
{md(m['body'].split('<!--texts-->')[0])}{band('calling-fishermen','The Calling of the Fishermen')}<h2>Four witnesses</h2>{rows}{link_verse_sources(md(m['body'].split('<!--texts-->')[1])) if '<!--texts-->' in m['body'] else ''}{band('pieta','Pietà, after Michelangelo')}<p class=src>{' &nbsp;·&nbsp; '.join(nav)}</p>'''+SUB
        write(f'verses/{m["slug"]}',page(m['ref'],body,verse_desc(m)))
    def vcard(m): return f'<a class=card href="{BASE}/verses/{m["slug"]}/" data-s="{html.escape((m["ref"]+" "+m.get("title","")+" "+m["book"]).lower())}">{m["date"][5:].replace("-","/")} · <b>{m["ref"]}</b> — {html.escape(m.get("title",""))} <span class=badge>{html.escape(m.get("alignment","").split(".")[0].split(",")[0][:18])}</span>{more("Read the verse")}</a>'
    books=sorted({m['book'] for m in vs})
    arch=f'''{hero({'hero':'sermon-on-the-mount'},'Verse Archive','One New Testament verse a day, in Greek, Latin and English')}<input id=q placeholder="Search verses (e.g. kingdom, John)" oninput="for(const c of document.querySelectorAll('.cards .card'))c.style.display=c.dataset.s.includes(this.value.toLowerCase())?'':'none'">
<p class=src>Books: {' · '.join(books)}</p><div class=cards>{''.join(vcard(m) for m in reversed(vs))}</div>'''
    write('verses',page('Verse Archive',arch))
    # ---- wiki pages
    roads=json.load(open(os.path.join(C,'pilgrimage','roads.json')))
    SECS=[(f'pilgrimage/{r["id"]}',)*2+(('Pilgrimage','pilgrimage'),) for r in roads if r['status']=='live' and os.path.isdir(os.path.join(C,'pilgrimage',r['id']))]+[('saints','saints',('Home',''))]
    for sec,url,top in SECS:
        d=os.path.join(C,sec); items=[]
        for f in sorted(os.listdir(d)):
            if not f.endswith('.md'): continue
            m,b=load(os.path.join(d,f)); slug=f[:-3]; m['slug']=slug; items.append((m,b))
        idx=[x for x in items if x[0]['slug']=='index'][0]; subs=sorted([x for x in items if x[0]['slug']!='index'],key=lambda x:float(x[0].get('order',99)))
        secname=idx[0]['title']
        for m,b in subs:
            crumb=f'<div class=crumb><a href="{BASE}/{top[1]}/">{top[0]}</a> › <a href="{BASE}/{url}/">{secname}</a></div>'.replace('//"','/"')
            facts=''
            if m.get('facts'): facts='<div class="facts'+(' long' if max(len(v) for v in m['facts'].values())>22 else '')+'">'+''.join(f'<div>{html.escape(k)}<b>{html.escape(v)}</b></div>' for k,v in m['facts'].items())+'</div>'
            write(f'{url}/{m["slug"]}',page(m['title'],crumb+hero(m,m['title'],m.get('subtitle',''))+facts+md(addmap(m,b))+verified(m,m['slug']),m.get('subtitle','')))
        groups={}
        for m,b in subs: groups.setdefault(m.get('group','Pages'),[]).append(m)
        notes=idx[0].get('group_notes') or {}
        def glist(g,ms):
            cards=''.join(f'<a class=card href="{BASE}/{url}/{m["slug"]}/"><b>{html.escape(m["title"])}</b><br><span class=src>{html.escape(m.get("subtitle",""))}</span>{more("Read more")}</a>' for m in ms)
            note=notes.get(g,'')
            extra=md(note).replace('<p>','<p class=src>',1) if note else ''
            return f'<h2>{g}</h2><div class=cards>{cards}</div>'+extra
        lists=''.join(glist(g,ms) for g,ms in groups.items())
        m,b=idx; parts=addmap(m,b).split('<!--list-->')
        write(url,page(m['title'],f'<div class=crumb><a href="{BASE}/{top[1]}/">{top[0]}</a></div>'.replace('//"','/"')+hero(m,m['title'],m.get('subtitle',''))+md(parts[0])+lists+(md(parts[1]) if len(parts)>1 else '')+verified(m,sec),m.get('subtitle','')))
    m,b=load(os.path.join(C,'pilgrimage','index.md'))
    cards=''.join(f'<a class=card href="{BASE}/pilgrimage/{r["id"]}/"><b>{r["name"]}</b><br><span class=src>{r["summary"]}</span>{more("Explore")}</a>' if r['status']=='live' else f'<div class="card soon"><b>{r["name"]}</b> <span class=badge>Coming soon</span><br><span class=src>{r["summary"]}</span></div>' for r in roads)
    write('pilgrimage',page('Pilgrimage Roads',hero(m,m['title'],m.get('subtitle',''))+md(b)+'<div class=cards>'+cards+'</div>'))
    g=''.join(f'<figure class=gal><picture><source srcset="{BASE}/static/art/{n}.webp" type=image/webp><img src="{BASE}/static/art/{n}.jpg" alt="{t}" loading=lazy></picture><figcaption><b>{t}</b><br><span class=src>{by}</span></figcaption></figure>' for n,t,by in GALLERY if art(n))
    write('gallery',page('Gallery','<h1>Gallery</h1><p>Original paintings made for The Daily Word. They are new adaptations inspired by the Old Masters (da Vinci, Michelangelo, Raphael, Guido Reni, Carl Bloch and Turner), not copies of their works.</p>'+g))
    # ---- about
    m,b=load(os.path.join(C,'about.md')); b=b.replace('{{ESV_COUNT}}',str(esv))
    write('about',page('About',f'<h1>{m["title"]}</h1>'+md(b)+SUB))
    # ---- home
    t=vs[-1]; scene=re.search(r'## Setting the scene\s+(.+?)(\n\n|$)',t['body'],re.S)
    ex=(scene.group(1)[:260].rsplit(' ',1)[0]+'…') if scene else t.get('title','')
    hm,hb=load(os.path.join(C,'home.md'))
    from cy.explore import explore; EXP=explore(ROOT,C,len(vs))
    d=datetime.date.fromisoformat(t['date'])
    home=hero(hm,hm['title'],hm.get('subtitle',''),rotate=['last-supper','sermon-on-the-mount','calling-fishermen'])+f'''<div class=k>{d:%A, %B} {d.day} · Day {t['number']}</div><h1>{html.escape(t.get('title',''))}</h1><div class=it>{t['ref']}</div>
<a class=card href="{BASE}/verses/{t['slug']}/"><img class=v src="{BASE}/static/img/verses/{t['image']}" alt="{html.escape(t['ref'])}"><p style="margin:.6em 0 0">{html.escape(ex)}</p>{more("Read today's verse")}</a>
'''+EXP+SUB+f'''<h2>Recent verses</h2><div class=cards>{''.join(vcard(m) for m in list(reversed(vs))[1:4])}</div><p><a href="{BASE}/verses/">All verses →</a></p>
<h2>Explore</h2><div class=doors><a class=door href="{BASE}/pilgrimage/">🥾 Pilgrimage Roads<small>Camino de Santiago & more</small>{more("Explore")}</a><a class=door href="{BASE}/pilgrimage/st-michael/">⚔ St Michael's Line<small>Seven sanctuaries, Ireland to Carmel</small>{more("Explore")}</a><a class=door href="{BASE}/saints/">✨ Saints<small>Lives, miracles, feast days & trivia</small>{more("Explore")}</a><a class=door href="{BASE}/church-year/">⛪ The Church Year<small>Seasons, meditations, calendar & music</small>{more("Explore")}</a></div>'''+md(hb)
    write('',page('Home',home,'A New Testament verse each day in Greek, Latin and English, plus pilgrimage guides.'))
    # ---- timeline
    m,b=load(os.path.join(C,'timeline.md'))
    write('timeline',page(m['title'],hero({'hero':'sermon-on-the-mount'},m['title'],m.get('subtitle',''))+md(b),m.get('subtitle','')))
    # ---- intelligent design (standalone feature page)
    if os.path.exists(os.path.join(C,'intelligent-design.md')):
        m,b=load(os.path.join(C,'intelligent-design.md'))
        write('intelligent-design',page(m['title'],hero(m,m['title'],m.get('subtitle',''))+md(b),m.get('subtitle','')))
    # ---- search
    sp='<h1>Search the Daily Word</h1><input id=q type=search autofocus placeholder="Search saints, pilgrimages, verses (e.g. Lourdes, Greek, dragon)" aria-label="Search the site"><p class=src id=cnt></p><div class=cards id=res></div><script src="/static/search.js"></script>'
    write('search',page('Search',sp,'Search every saint, pilgrimage road and verse on The Daily Word.'))
    import cy.gen; MISSING=cy.gen.build(sys.modules[__name__],vs)
    json.dump(MISSING,open(os.path.join(ROOT,'cy','missing_saints.json'),'w'),indent=1)
    json.dump(INDEX,open(os.path.join(OUT,'search-index.json'),'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
    open(os.path.join(OUT,'CNAME'),'w').write('dailywordptl.com\n')
    try:  # IndexNow key file (SEO step 3): docs/<key>.txt holds just the key
        k=json.load(open(os.path.join(ROOT,'indexnow.json'),encoding='utf-8'))['key'].strip()
        if re.fullmatch(r'[A-Za-z0-9-]{8,128}',k): open(os.path.join(OUT,k+'.txt'),'w').write(k)
    except Exception as e: print('IndexNow key file skipped:',e)
    open(os.path.join(OUT,'404.html'),'w').write(homecrumb('404',re.sub(r'<a (?![^>]*target=)([^>]*href="https?://(?!dailywordptl\.com)[^"]*"[^>]*)>',r'<a \1 target="_blank" rel="noopener noreferrer">',page('Not found','<h1>Page not found</h1><p><a href="/">Home</a></p>'))))
    write_sitemap()
    rewrite_media_urls()
    if os.path.exists(os.path.join(ROOT,'_headers')): shutil.copy2(os.path.join(ROOT,'_headers'),os.path.join(OUT,'_headers'))  # Cloudflare Pages security headers
    import cy.gen as G; print('listen: specific',len(G.STATS['specific']),'search',len(G.STATS['search']),sorted(G.STATS['search']))
    print(f'built {len(vs)} verses; ESV verses quoted: {esv}/500')
    if esv>=450: print('WARNING: approaching Crossway 500-verse limit; plan the switch to NRSV/BSB/WEB')
if __name__=='__main__': build()
