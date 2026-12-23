import re,sys
def top_entities(s):
    """yield (start,end,tag) of direct children of the page entityList"""
    a=s.find('<entityList>')+len('<entityList>'); b=s.rfind('</entityList>')
    i=a; out=[]
    tagre=re.compile(r'<(/?)([\w:]+)([^>]*?)(/?)>')
    depth=0; start=None; tag=None
    for m in tagre.finditer(s,a,b):
        close,name,_,selfc=m.groups()
        if close:
            depth-=1
            if depth==0: out.append((start,m.end(),tag))
        elif selfc:
            if depth==0: out.append((m.start(),m.end(),name))
        else:
            if depth==0: start=m.start(); tag=name
            depth+=1
    return a,b,out
def bbox(x):
    xs=[];ys=[]
    for m in re.finditer(r'rectangleBase x="([-\d.e]+)" y="([-\d.e]+)" width="([-\d.e]+)" height="([-\d.e]+)"',x):
        X,Y,W,H=map(float,m.groups()); xs+=[X,X+W]; ys+=[Y,Y+H]
    for m in re.finditer(r'<e:point2f x="([-\d.e]+)" y="([-\d.e]+)"',x):
        xs.append(float(m.group(1))); ys.append(float(m.group(2)))
    return (min(xs),min(ys),max(xs),max(ys)) if xs else None
if __name__=='__main__':
    s=open(sys.argv[1]).read()
    a,b,L=top_entities(s)
    for st,en,t in L:
        x=s[st:en]; txt=re.findall(r'\\fs\d+\\lang\d+ ([^\\]{0,40})',x)
        print(t,bbox(x),txt[:3],len(x))
