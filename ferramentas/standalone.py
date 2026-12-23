import re,base64,io,os,json
from PIL import Image
SRC='/home/user/detalhamento-pack-lanches/planta_interativa'
OUT='/home/user/detalhamento-pack-lanches/entrega/PAC_Lanches_Apresentacao.html'
s=open(SRC+'/index.html',encoding='utf-8').read()
def enc(path,maxw,q):
    im=Image.open(SRC+'/'+path).convert('RGB'); im.thumbnail((maxw,maxw),Image.LANCZOS)
    b=io.BytesIO(); im.save(b,'JPEG',quality=q,optimize=True,progressive=True)
    return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode()
IM={}
for f in sorted(os.listdir(SRC+'/img')):
    p='img/'+f
    if f.startswith('g_'): IM[p]=enc(p,1800,80)
    elif f.startswith('cena'): IM[p]=enc(p,1280,78)
    elif f.startswith('planta'): IM[p]=enc(p,2400,82)
    elif f.startswith('eq_'): IM[p]=enc(p,1800,86)
# static
s=re.sub(r'<meta name="claude:search"[^>]*>\n','',s)
s=s.replace('src="img/g_fachada.jpg"','src="'+IM['img/g_fachada.jpg']+'"')
for k in ['eq_fundos','eq_frente']:
    s=re.sub(r'<a href="img/%s.png" target="_blank" rel="noopener">(<img src=")img/%s.png("[^>]*>)</a>'%(k,k), lambda m:'<div class="sh">'+m.group(1)+IM['img/%s.png'%k]+m.group(2)+'</div>', s)
s=s.replace('.sheets a{','.sheets .sh{')
# dynamic
R=[("src=\"img/'+g[0]+'.jpg\"","src=\"'+U('img/'+g[0]+'.jpg')+'\""),
   (".src='img/'+G[li][0]+'.jpg'",".src=U('img/'+G[li][0]+'.jpg')"),
   ("src=\"img/cena'+pad(n)+'.jpg\"","src=\"'+U('img/cena'+pad(n)+'.jpg')+'\""),
   ("$('pimg').src='img/planta_'+(fl=='T'?'terreo':'mezanino')+'.jpg'","$('pimg').src=U('img/planta_'+(fl=='T'?'terreo':'mezanino')+'.jpg')"),
   ("$('vimg').src='img/cena'+pad(n)+'.jpg'","$('vimg').src=U('img/cena'+pad(n)+'.jpg')")]
for a,b in R:
    assert a in s,a; s=s.replace(a,b)
assert 'img/' not in re.sub(r"U\('img/[^)]*\)","",s), [m for m in re.findall(r".{20}img/.{20}",s) if "U('img/" not in m]
lib='const IMGS='+json.dumps(IM)+';const U=p=>IMGS[p]||p;\n'
s=s.replace('<script>\n{\n','<script>\n{\n'+lib,1)
assert lib in s
# head polish: favicon, theme color, share preview
fav="data:image/svg+xml,"+"%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%231d1d1f'/%3E%3Cpath d='M32 12a20 20 0 1 0 17.3 30L32 32l17.3-10A20 20 0 0 0 32 12z' fill='%23f6cf1d'/%3E%3C/svg%3E"
s=s.replace('<meta name="viewport" content="width=device-width, initial-scale=1">',
 '<meta name="viewport" content="width=device-width, initial-scale=1">\n<meta name="theme-color" content="#1d1d1f">\n<meta name="description" content="PAC Lanches — Estudo Preliminar 02. Arq. Alice Manhanini Paschoal e Arq. Dayane Ferreira Daloz.">\n<link rel="icon" href="'+fav+'">')
open(OUT,'w',encoding='utf-8').write(s)
print(OUT, round(os.path.getsize(OUT)/1e6,2),'MB')
