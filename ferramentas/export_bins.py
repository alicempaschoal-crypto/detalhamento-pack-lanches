import pickle,numpy as np,json,os
import sys
SC='/tmp/claude-0/s/066271757716/scratchpad'
R=sys.argv[1] if len(sys.argv)>1 else SC+'/r3/'
F=pickle.load(open(sys.argv[2] if len(sys.argv)>2 else SC+'/flat.pkl','rb'))
SHIFT=np.array([float(x) for x in sys.argv[3].split(',')],np.float32) if len(sys.argv)>3 else np.zeros(3,np.float32)
BOX=[float(x) for x in sys.argv[4].split(',')] if len(sys.argv)>4 else None
T=F['T']; info=F['info']; LAY=F['LAY']; MAT=F['MAT']
OFF=np.array([44,8,0],np.float32)
skip=('ELE - LEG','ELE-Guia','ESQ- 2D','[ARQ] ESQUADRIAS 2D','XY-X')
CTX=('Farmácia','Sorveteria','calçada','Agrupar#258','Agrupar#255','Agrupar#259')
n=len(T); cols=np.zeros((n,4),np.uint8); keep=np.zeros(n,bool); ctx=np.zeros(n,bool); leaf=np.zeros(n,np.int64)
for i,(m,l,h,lc,p,lf,*_) in enumerate(info):
    if h: continue
    ln=[LAY.get(x,'') for x in lc]+[LAY.get(l,'')]
    if any(x and x.startswith(skip) for x in ln): continue
    c,o,_=MAT.get(m,((222,222,218),1.0,''))
    cols[i]=(*c,int(o*255)); keep[i]=True; leaf[i]=lf
    if (p and p[0] in CTX) or 'TERRENO' in ln: ctx[i]=True
if BOX is not None:
    cc=T.mean(1); keep&=(cc[:,0]>BOX[0])&(cc[:,0]<BOX[1])&(cc[:,1]>BOX[2])&(cc[:,1]<BOX[3])
T=T+SHIFT
zc=T[:,:,2]; nl=leaf.max()+1
zmin=np.full(nl,1e9); zmax=np.full(nl,-1e9)
np.minimum.at(zmin,leaf[keep],zc[keep].min(1)); np.maximum.at(zmax,leaf[keep],zc[keep].max(1))
zr=np.stack([zmin[leaf],zmax[leaf]],1).astype(np.float32)
T=T-OFF
for f in os.listdir(R):
    if f.endswith('.bin') and f!='edges.pos.bin': os.remove(R+f)
# edges
ES=[]
for sg,lc,h,p in F['seg']:
    if h or any(LAY.get(x,'').startswith(skip) for x in lc): continue
    ES.append(sg)
ES=np.concatenate(ES)
if BOX is not None:
    cc=ES.mean(1); ES=ES[(cc[:,0]>BOX[0])&(cc[:,0]<BOX[1])&(cc[:,1]>BOX[2])&(cc[:,1]<BOX[3])]
(ES+SHIFT-OFF).astype('<f4').tofile(R+'edges.pos.bin')
parts={}
opq=cols[:,3]>=250
for name,sel in (('opaque',keep&opq&~ctx),('ctx',keep&ctx),('glass',keep&~opq&~ctx)):
    idx=np.nonzero(sel)[0]; k=0
    for i in range(0,len(idx),500000):
        j=idx[i:i+500000]
        T[j].astype('<f4').tofile(f'{R}{name}_{k}.pos.bin'); np.repeat(cols[j],3,axis=0).tofile(f'{R}{name}_{k}.col.bin')
        np.repeat(zr[j],3,axis=0).astype('<f4').tofile(f'{R}{name}_{k}.zr.bin'); k+=1
    parts[name]=k; print(name,len(idx))
json.dump(parts,open(R+'parts.json','w'))
