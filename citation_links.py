"""Create Substack citation links while preserving balanced parentheses in URLs."""
import re, html

_PAIRS={')':'(',']':'[','}':'{'}

def citation_match(line):
    """Parse a numbered citation: 1. Title (https://...). Description."""
    m=re.match(r'(\d\.\s)(.+?)\s+\((https?://)',line)
    if not m: return None
    start=m.start(3)
    depth=0
    for i in range(start,len(line)):
        c=line[i]
        if c.isspace(): return None
        if c=='(':
            depth+=1
        elif c==')':
            if depth==0:
                if line[i+1:i+2]=='.':
                    return m.group(1),m.group(2),line[start:i],line[i+2:]
                return None
            depth-=1
    return None

def link_escaped_urls(escaped):
    text=html.unescape(escaped)
    out=[]; pos=0
    for m in re.finditer(r'https?://[^\s<>"“”]+',text,re.I):
        u=m.group()
        while u:
            end=u[-1]
            if end in ".,;:!?\"'”’":
                u=u[:-1]; continue
            if end in _PAIRS and u.count(end)>u.count(_PAIRS[end]):
                u=u[:-1]; continue
            break
        if not re.match(r'^https?://.+',u,re.I): continue
        out.append(html.escape(text[pos:m.start()],quote=True))
        safe=html.escape(u,quote=True)
        attrs='' if re.match(r'^https?://(?:www\.)?dailywordptl\.com(?:[/:?#]|$)',u,re.I) else ' target="_blank" rel="noopener noreferrer"'
        out.append(f'<a href="{safe}"{attrs}>{safe}</a>')
        pos=m.start()+len(u)
    out.append(html.escape(text[pos:],quote=True))
    return ''.join(out)
