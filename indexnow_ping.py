#!/usr/bin/env python3
"""Ping IndexNow (Bing, Yandex, Seznam, Naver...) about new or changed pages on dailywordptl.com.
Usage: python3 indexnow_ping.py URL [URL ...]      e.g. python3 indexnow_ping.py https://dailywordptl.com/verses/2026-12-11-.../
       python3 indexnow_ping.py --sitemap          submit every URL in docs/sitemap.xml
The key lives in indexnow.json and is served at https://dailywordptl.com/<key>.txt (written by build.py).
Never fatal: any error is printed and the script exits 0, so a failed ping cannot break the daily publish."""
import sys, os, re, json, urllib.request
ROOT=os.path.dirname(os.path.abspath(__file__)); HOST='dailywordptl.com'; ENDPOINT='https://api.indexnow.org/indexnow'
def key():
    return json.load(open(os.path.join(ROOT,'indexnow.json'),encoding='utf-8'))['key'].strip()
def sitemap_urls():
    x=open(os.path.join(ROOT,'docs','sitemap.xml'),encoding='utf-8').read()
    return re.findall(r'<loc>(.*?)</loc>',x)
def ping(urls):
    try:
        k=key(); urls=[u for u in dict.fromkeys(urls) if u.startswith(f'https://{HOST}/')][:10000]
        if not k or not urls: print('IndexNow: nothing to submit'); return None
        body=json.dumps({'host':HOST,'key':k,'keyLocation':f'https://{HOST}/{k}.txt','urlList':urls}).encode()
        req=urllib.request.Request(ENDPOINT,data=body,headers={'Content-Type':'application/json; charset=utf-8'},method='POST')
        with urllib.request.urlopen(req,timeout=15) as r:
            print(f'IndexNow: HTTP {r.status} ({len(urls)} urls)'); return r.status
    except urllib.error.HTTPError as e:
        print(f'IndexNow: HTTP {e.code} (ping failed, publish continues)'); return e.code
    except Exception as e:
        print(f'IndexNow: ping failed ({type(e).__name__}: {e}), publish continues'); return None
if __name__=='__main__':
    a=sys.argv[1:]
    ping(sitemap_urls() if '--sitemap' in a else [x for x in a if not x.startswith('--')])
