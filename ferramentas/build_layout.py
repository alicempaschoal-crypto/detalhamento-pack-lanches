import re,os,shutil,zipfile,sys,datetime
sys.path.insert(0,os.path.dirname(__file__))
from layents import top_entities,bbox
from PIL import Image
SRC='/tmp/claude-0/s/066271757716/scratchpad/lay/x'
OUT='/tmp/claude-0/s/066271757716/scratchpad/lay/out'
P='/home/user/detalhamento-pack-lanches/'
shutil.rmtree(OUT,ignore_errors=True); shutil.copytree(SRC,OUT)
doc=open(OUT+'/document.xml').read(); ref=open(OUT+'/references.xml').read()
nid=[int(re.search(r'nextId="id(\d+)"',ref).group(1))+100]
def new():
    nid[0]+=1; return 'id%d'%nid[0]
now=datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ')
removed=set()
def add_imgref(path):
    rid=new(); ext=os.path.splitext(path)[1]
    tgt='ref/pac_%s%s'%(rid,ext); shutil.copy(path,OUT+'/'+tgt)
    global ref
    ref=ref.replace('</references>','  <r:imageFileReference r:id="%s" type="0" internalTarget="%s" externalTarget="" modificationDate="%s" insertDate="%s"/>\n</references>'%(rid,tgt,now,now))
    return rid
def fit(path,rect):
    x,y,w,h=rect; W,H=Image.open(path).size; a=W/H
    if w/h>a: nw=h*a; return (x+(w-nw)/2,y,nw,h)
    nh=w/a; return (x,y+(h-nh)/2,w,nh)
def img_xml(path,rect):
    rid=add_imgref(path); x,y,w,h=fit(path,rect)
    return ('<e:image id="%s">\n<e:placedFileReference>\n<e:rectangleBase x="%.6f" y="%.6f" width="%.6f" height="%.6f">\n'
            '<e:graphicEntity shouldFill="0" shouldStroke="0">\n<e:entity/>\n</e:graphicEntity>\n</e:rectangleBase>\n</e:placedFileReference>\n'
            '<r:imageFileReference r:id="%s"/>\n</e:image>\n')%(new(),x,y,w,h,rid)
def inside(bb,R):
    x0,y0,x1,y1=R
    return bb and bb[0]>=x0-0.05 and bb[1]>=y0-0.05 and bb[2]<=x1+0.05 and bb[3]<=y1+0.05
def overlaps(bb,R):
    return bb and bb[0]<R[2] and bb[2]>R[0] and bb[1]<R[3] and bb[3]>R[1]
def process(page_xml,placements,clear=(0.3,0.3,10.6,7.3),ov=False):
    """placements: list of (path, rect) ; removes viewports + on-page entities inside clear region"""
    s=page_xml; a,b,L=top_entities(s); keep=[]
    for st,en,t in L:
        x=s[st:en]; bb=bbox(x)
        if t=='e:skpModelRef' or inside(bb,clear) or (ov and overlaps(bb,clear)):
            removed.update(re.findall(r'\bid="(id\d+)"',x)); continue
        keep.append(x)
    body='\n'.join(img_xml(p,r) for p,r in placements)+'\n'.join(keep)
    return s[:a]+'\n'+body+'\n'+s[b:]
def page_file(rid):
    return re.search(r'r:id="%s" type="0" internalTarget="([^"]+)"'%rid,ref).group(1)
def rename(rid,name):
    global doc
    doc=re.sub(r'(<ld:pageRef r:id="%s" id="\w+" name=")[^"]*'%rid,lambda m:m.group(1)+name,doc)
def dup(rid,name):
    """duplicate page rid after itself with fresh ids; return new rid"""
    global doc,ref
    f=page_file(rid); s=open(OUT+'/'+f).read()
    s=re.sub(r'\bid="(id\d+)"',lambda m:'id="%s"'%new(),s)
    nr=new(); nf='pages/page%s.xml'%nr[2:]; open(OUT+'/'+nf,'w').write(s)
    ref=ref.replace('</references>','  <r:pageFileReference r:id="%s" type="0" internalTarget="%s" externalTarget="" modificationDate="%s" insertDate="%s"/>\n</references>'%(nr,nf,now,now))
    m=re.search(r'(    <ld:pageRef r:id="%s" id="\w+" name="[^"]*" showMasterLayers="\d">\s*<r:layerVisibility>[^<]*</r:layerVisibility>\s*</ld:pageRef>\n)'%rid,doc)
    blk=m.group(1); nb=re.sub(r'r:id="\w+" id="\w+" name="[^"]*"','r:id="%s" id="%s" name="%s"'%(nr,new(),name),blk)
    doc=doc.replace(blk,blk+nb); return nr
def do(rid,placements,name=None):
    f=OUT+'/'+page_file(rid); s=open(f).read()
    open(f,'w').write(process(s,placements,(0.3,0.3,11.0,7.3),ov=True))
    if name: rename(rid,name)
SHEET=(0.45,0.40,10.75,6.95)   # area above the carimbo
RENDER={2:P+'renders/render_fachada.jpg',5:P+'renders/render_atendimento.jpg',3:P+'renders/render_fachada.jpg'}  # renders finais
pr=lambda n:RENDER.get(n,P+'prints/%02d_Cena%d.png'%(n,n))
# plan sheets (ground) + duplicated mezzanine pages
pairs=[('id405','01_demolir_construir_terreo','02_demolir_construir_mezanino','Planta de Demolir e Construir'),
       ('id96','03_layout_tecnico_terreo','04_layout_tecnico_mezanino','Planta Layout Técnico'),
       ('id104','05_humanizada_terreo','06_humanizada_mezanino','Planta Humanizada')]
for rid,t,m,name in pairs:
    nr=dup(rid,name+' — Mezanino')
    do(rid,[(P+'plantas/%s.png'%t,SHEET)],name+' — Térreo')
    do(nr,[(P+'plantas/%s.png'%m,SHEET)])
# equipment sheets: bancadas, cubas e chapas
nr=dup('id675','Planta de Equipamentos — Frente e quadro')
do('id675',[(P+'plantas/07_equipamentos_fundos.png',SHEET)],'Planta de Equipamentos — Fundos e linha quente')
do(nr,[(P+'plantas/08_equipamentos_frente_quadro.png',SHEET)])
# perspectives: main render + key plan in the small frame
KEY=P+'planta_interativa/img/planta_terreo.jpg'
persp=[('id374',1,'Perspectiva Estudo — Produção'),('id1220',2,'Perspectiva 1 — Fachada'),('id1357',5,'Perspectiva 2 — Atendimento e caixa'),
       ('id1363',6,'Perspectiva 3 — Embalagem e expedição'),('id27442',11,'Perspectiva 4 — Câmara fria'),('id1368',12,'Perspectiva Corte — Produção'),
       ('id1376',15,'Perspectiva 5 — Copa (mezanino)'),('id1382',16,'Perspectiva 6 — Estoque (mezanino)')]
for rid,n,name in persp:
    s=open(OUT+'/'+page_file(rid)).read(); a,b,L=top_entities(s)
    rects=[bbox(s[st:en]) for st,en,t in L if t=='e:skpModelRef']
    main=max(rects,key=lambda r:(r[2]-r[0])*(r[3]-r[1]))
    pl=[(pr(n),(main[0],main[1],main[2]-main[0],main[3]-main[1]))]
    small=[r for r in rects if (r[2]-r[0])<4]
    if small:
        r=small[0]; pl.append((KEY,(r[0],r[1],r[2]-r[0],r[3]-r[1])))
        clear=(min(main[0],r[0])-0.1,min(main[1],r[1])-0.1,max(main[2],r[2])+0.1,max(main[3],r[3])+0.1)
    else: clear=(main[0]-0.1,main[1]-0.1,main[2]+0.1,main[3]+0.1)
    f=OUT+'/'+page_file(rid); open(f,'w').write(process(s,pl,clear)); rename(rid,name)
# capa: façade render in the big frame
s=open(OUT+'/pages/page213.xml').read(); a,b,L=top_entities(s)
rects=[bbox(s[st:en]) for st,en,t in L if t=='e:skpModelRef']
r=rects[0]; open(OUT+'/pages/page213.xml','w').write(process(s,[(pr(3),(r[0],r[1],r[2]-r[0],r[3]-r[1]))],(r[0]-.02,r[1]-.02,r[2]+.02,r[3]+.02)))
# drop connections that pointed at removed entities
def dropconn(m):
    return '' if set(re.findall(r'l:ref="(id\d+)"',m.group(0)))&removed else m.group(0)
doc=re.sub(r'\s*<n0:connection>.*?</n0:connection>',dropconn,doc,flags=re.S)
doc=doc.replace('name="PROJETO" type="3" textValue="AMBIENTE X"','name="PROJETO" type="3" textValue="PAC LANCHES — ESTUDO PRELIMINAR 02"')
doc=doc.replace('name="ESCALA" type="3" textValue="Indicada"','name="ESCALA" type="3" textValue="Indicada na prancha"')
ref=re.sub(r'nextId="id\d+"','nextId="id%d"'%(nid[0]+10),ref)
open(OUT+'/document.xml','w').write(doc); open(OUT+'/references.xml','w').write(ref)
# orphaned refs: remove image/vector refs no longer used by any page
used=set()
for fn in os.listdir(OUT+'/pages'): used|=set(re.findall(r'r:id="(id\d+)"',open(OUT+'/pages/'+fn).read()))
used|=set(re.findall(r'r:id="(id\d+)"',doc))|set(re.findall(r'l:ref="(id\d+)"',doc))
print('removed entities',len(removed))
# zip
dst=P+'PAC_Lanches_EP02.layout'
if os.path.exists(dst): os.remove(dst)
src=zipfile.ZipFile('/home/user/detalhamento-pack-lanches/template/TEMPLATE_A4_ALICE_ARQ.layout')
order=[i.filename for i in src.infolist()]
z=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)
allf=[]
for root,_,fs in os.walk(OUT):
    for f in fs: allf.append(os.path.relpath(os.path.join(root,f),OUT))
for f in sorted(allf,key=lambda f:(order.index(f) if f in order else 10**6,f)):
    z.write(OUT+'/'+f,f)
z.close(); print(dst,os.path.getsize(dst))
