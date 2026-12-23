import struct,sys
def try_tlv(d,a,b):
    i=a; items=[]
    while i<b:
        if i+6>b: return None
        t,L=struct.unpack_from('<HI',d,i)
        if i+6+L>b: return None
        items.append((t,i+6,i+6+L)); i+=6+L
    return items if items else None
def show(d,a,b,ind=0,maxdepth=30,out=sys.stdout):
    items=try_tlv(d,a,b)
    if items is None:
        v=d[a:b]; s=v[:64]
        extra=''
        if len(v)==8: extra=' f64=%r'%struct.unpack('<d',v)[0]
        if len(v)==4: extra=' u32=%d'%struct.unpack('<I',v)[0]
        if len(v)==24: extra=' 3f64=%r'%(struct.unpack('<3d',v),)
        if len(v)==128: extra=' 16f64=%r'%([round(x,4) for x in struct.unpack('<16d',v)],)
        try:
            t=v.decode('utf-8')
            if t.isprintable() and len(t)>1: extra+=' str=%r'%t[:80]
        except: pass
        out.write(' '*ind+'RAW[%d] %s%s\n'%(len(v),s.hex(),extra)); return
    for t,x,y in items:
        out.write(' '*ind+'%04x len=%d @%d\n'%(t,y-x,x))
        if ind<maxdepth*2: show(d,x,y,ind+2,maxdepth,out)
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read()
    show(d,int(sys.argv[2]) if len(sys.argv)>2 else 16,len(d))
