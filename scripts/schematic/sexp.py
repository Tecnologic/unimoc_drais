import re
class Q(str):
    """A quoted string atom."""
TOK=re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')
def parse(text):
    pos=0; stack=[[]]
    n=len(text)
    while True:
        m=TOK.match(text,pos)
        if not m or m.end()==pos:
            break
        pos=m.end()
        o,c,s,a=m.groups()
        if o: stack.append([])
        elif c:
            x=stack.pop(); stack[-1].append(x)
        elif s is not None: stack[-1].append(Q(s.replace('\\n','\n').replace('\\"','"').replace('\\\\','\\')))
        elif a is not None: stack[-1].append(a)
    return stack[0][0]
def fmt_atom(a):
    if isinstance(a,Q): return '"'+a.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')+'"'
    if isinstance(a,float):
        s=('%.4f'%a).rstrip('0').rstrip('.')
        return '0' if s in('-0','') else s
    return str(a)
def dump(e,ind=0):
    if not isinstance(e,list): return fmt_atom(e)
    simple=all(not isinstance(x,list) for x in e)
    if simple: return '('+' '.join(fmt_atom(x) for x in e)+')'
    # keep short lists of atoms + (xy) inline
    if e and e[0]=='pts':
        return '('+'pts '+' '.join(dump(x) for x in e[1:])+')'
    head=[]; rest=[]
    for i,x in enumerate(e):
        if isinstance(x,list): rest=e[i:]; break
        head.append(x)
    out='('+' '.join(fmt_atom(x) for x in head)
    for x in rest:
        out+='\n'+'\t'*(ind+1)+dump(x,ind+1)
    return out+'\n'+'\t'*ind+')'
def find(e,key):
    return [x for x in e if isinstance(x,list) and x and x[0]==key]
def find1(e,key):
    r=find(e,key); return r[0] if r else None
