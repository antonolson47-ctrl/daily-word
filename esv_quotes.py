"""Close quotations left open when an ESV verse continues into the next verse."""
import re

def close_esv_quotes(text):
    core=text.rstrip()
    trailing=text[len(core):]
    stack=[]
    def opening(i):
        prev=core[i-1] if i else ''
        nxt=core[i+1] if i+1<len(core) else ''
        return bool(nxt and not nxt.isspace()) and (not prev or prev.isspace() or prev in '([{—–-“‘"\'/:')
    for i,c in enumerate(core):
        if c=='“':
            stack.append('”')
        elif c=='‘':
            stack.append('’')
        elif c=='”':
            if '”' in stack:
                del stack[len(stack)-1-stack[::-1].index('”'):]
        elif c=='’':
            prev=core[i-1] if i else ''
            nxt=core[i+1] if i+1<len(core) else ''
            if prev.isalnum() and nxt.isalnum(): continue  # apostrophe
            if stack and stack[-1]=='’': stack.pop()
        elif c=='"':
            if stack and stack[-1]=='"' and not opening(i):
                stack.pop()
            elif opening(i):
                stack.append('"')
            elif '"' in stack:
                del stack[len(stack)-1-stack[::-1].index('"'):]
        elif c=="'":
            prev=core[i-1] if i else ''
            nxt=core[i+1] if i+1<len(core) else ''
            if prev.isalnum() and nxt.isalnum(): continue
            if opening(i):
                stack.append("'")
            elif stack and stack[-1]=="'":
                stack.pop()
    return core+''.join(reversed(stack))+trailing

def close_esv_note(note):
    """Normalize only ESV verse lines in a daily study note."""
    def fix(m):
        label,value,tail=m.group(1),m.group(2),m.group(3) or ''
        return label+close_esv_quotes(value)+tail
    return re.sub(r'(?m)^((?:\*\*)?ESV(?:\s*\([^)\n]*\))?(?:\*\*)?:(?:\*\*)?[ \t]+)([^\r\n]*?)(\*\*)?\r?$',fix,note)
