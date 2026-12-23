#!/usr/bin/env python3
"""Refresh data/media-manifest.json from the local static/art and static/maps folders.

static/art and static/maps live on Cloudflare R2 (https://media.dailywordptl.com) and are no longer
tracked in git. build.py uses this manifest to know which art files exist and how big the hero
images are when the local folders are absent (fresh clone / Cloudflare build).

Run this after adding or changing Saint Treatment images or maps, together with
scripts/sync_media_r2.sh, and commit data/media-manifest.json.

  python3 scripts/update_media_manifest.py           # rewrite the manifest from local folders
  python3 scripts/update_media_manifest.py --check   # exit 1 if the manifest is out of date

Manifest format: {"art": {name: [bytes, width, height] or [bytes]}, "maps": {name: [bytes]}}.
When a local folder is present, build.py also adds any local file missing from the manifest, so a
forgotten refresh never drops a new local image from a local build.
"""
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
MANIFEST = os.path.join(ROOT, 'data', 'media-manifest.json')
NL = chr(10)

def img_size(path):
    """Same header parsing as build.img_size (importing build.py does not run the build)."""
    import build
    return build.img_size(path)

def scan():
    out = {'art': {}, 'maps': {}}
    for d in ('art', 'maps'):
        base = os.path.join(ROOT, 'static', d)
        if not os.path.isdir(base):
            sys.exit(f'ERROR: {base} is missing; restore it from R2 before regenerating the manifest')
        for dp, dn, fn in os.walk(base):
            for f in fn:
                p = os.path.join(dp, f); rel = os.path.relpath(p, base).replace(os.sep, '/')
                ent = [os.path.getsize(p)]
                if d == 'art' and f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif')):
                    s = img_size(p)
                    if s: ent += [int(s[0]), int(s[1])]
                out[d][rel] = ent
        out[d] = dict(sorted(out[d].items()))
    return out

def dump(m):
    lines = ['{']
    for i, d in enumerate(('art', 'maps')):
        lines.append('"' + d + '":{')
        items = list(m[d].items())
        for j, (k, v) in enumerate(items):
            lines.append(json.dumps(k) + ':' + json.dumps(v, separators=(',', ':')) + (',' if j < len(items) - 1 else ''))
        lines.append('}' + (',' if i == 0 else ''))
    lines.append('}')
    return NL.join(lines) + NL

def main():
    new = dump(scan())
    old = open(MANIFEST, encoding='utf-8').read() if os.path.exists(MANIFEST) else ''
    m = json.loads(new)
    if '--check' in sys.argv:
        ok = json.loads(old) == m if old else False
        print('manifest up to date' if ok else 'manifest OUT OF DATE: run python3 scripts/update_media_manifest.py')
        sys.exit(0 if ok else 1)
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    open(MANIFEST, 'w', encoding='utf-8').write(new)
    print(f'media manifest: {len(m["art"])} art files, {len(m["maps"])} maps -> data/media-manifest.json' + ('' if new != old else ' (unchanged)'))

if __name__ == '__main__':
    main()
