import pickle,numpy as np,sys,collections
F=pickle.load(open('flat.pkl','rb'))
T,info=F['T'],F['info']
top=np.array([x[6] if x[6] is not None else -1 for x in info])
R=pickle.load(open('tops_bbox.pkl','rb'))
def clusters(P,gap=0.03):
    # split triangle-centroids into spatially separated groups (1D sweeps on x then y)
    c=P.mean(1); groups=[np.arange(len(P))]
    for ax in (0,1):
        new=[]
        for g in groups:
            lo=P[g][:,:,ax].min(1); hi=P[g][:,:,ax].max(1); o=np.argsort(lo); cur=[o[0]]; mx=hi[o[0]]
            for i in o[1:]:
                if lo[i]>mx+gap: new.append(g[cur]); cur=[i]; mx=hi[i]
                else: cur.append(i); mx=max(mx,hi[i])
            new.append(g[cur])
        groups=new
    return groups
def parts(t,depth=1):
    ix=np.where(top==t)[0]; by=collections.defaultdict(list)
    for i in ix:
        p=info[i][4]; by[p[depth] if len(p)>depth else '(geom)'].append(i)
    out=[]
    for name,l in by.items():
        l=np.array(l); P=T[l]
        for g in clusters(P):
            Q=P[g].reshape(-1,3); out.append((name,Q.min(0),Q.max(0),l[g]))
    return out
if __name__=='__main__':
    dep=int(sys.argv[1])
    for t in map(int,sys.argv[2:]):
        print('== top',t,R[t]['name'],np.round(R[t]['lo'],2),np.round(R[t]['hi'],2))
        for n,lo,hi,_ in sorted(parts(t,dep),key=lambda x:(x[1][1],x[1][0])):
            s=hi-lo
            if max(s[:2])<0.08: continue
            print('   %-42s %.2f x %.2f x %.2f  x%.2f-%.2f y%.2f-%.2f z%.2f-%.2f'%(n[:42],s[0],s[1],s[2],lo[0],hi[0],lo[1],hi[1],lo[2],hi[2]))
