"""Moldes do usuário para a Margot: molde() reduz a um pixel por quadradinho e limpa o recorte (serve de papel vegetal para
margot_tracos.py e para comparar a silhueta); prancha() monta a prova, com os rostos de perto, e grava as poses e o mapa das partes."""
import json, os, sys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, "..", ".."); sys.path[:0] = [AQUI, os.path.join(RAIZ, "tools", "world")]
P = sys.argv[1] if len(sys.argv) > 1 else "."
def linhas(d,p):
    # programação dinâmica: cortes nos picos de gradiente, passo p±1.5
    n=len(d); d=d/d.std(); best=np.full(n+20,-1e9); prev=np.full(n+20,-1)
    for i in range(n):
        if i<p+1: best[i]=d[i]; continue
        js=np.arange(max(0,i-int(p+2)),i-int(p-2)+1); v=best[js]-((i-js-p)**2)*.35
        k=v.argmax(); best[i]=v[k]+d[i]; prev[i]=js[k]
    i=int(n-p-1+best[int(n-p-1):n].argmax()); L=[]
    while i>=0: L.append(i+1); i=int(prev[i])
    return [0]+[l for l in L[::-1] if l>1]+[n+1]
def reduz(a,al,px,py):
    b=a.astype(int); L=[]
    for ax,p in ((1,px),(0,py)):
        d=np.minimum(np.abs(np.diff(b,axis=ax)).sum(2),150).sum(1-ax).astype(float); L.append(linhas(d,p))
    X,Y=L; out=np.zeros((len(Y)-1,len(X)-1,4),np.uint8)
    for j in range(len(Y)-1):
        for i in range(len(X)-1):
            y0,y1,x0,x1=Y[j],Y[j+1],X[i],X[i+1]
            m=1 if min(y1-y0,x1-x0)>4 else 0
            c=a[y0+m:y1-m,x0+m:x1-m].reshape(-1,3); h=al[y0+m:y1-m,x0+m:x1-m].ravel()
            if not len(c) : continue
            k=h>0
            out[j,i,3]=255 if k.mean()>.5 else 0
            out[j,i,:3]=np.median(c[k] if k.any() else c,axis=0)
    return out
def fecha(a):   # fundo = escuro ligado à beira; escuro preso dentro do corpo fica
    m=a[...,3]==0; H,W=m.shape; f=np.zeros_like(m); q=deque([(y,x) for y in range(H) for x in range(W) if m[y,x] and (y in(0,H-1) or x in (0,W-1))])
    for p in q: f[p]=1
    while q:
        y,x=q.popleft()
        for i,j in((0,1),(1,0),(0,-1),(-1,0)):
            p,r=y+i,x+j
            if 0<=p<H and 0<=r<W and m[p,r] and not f[p,r]: f[p,r]=1; q.append((p,r))
    return ~f
def maior(m):
    l,c=nd.label(m,np.ones((3,3))); return l==1+np.argmax(nd.sum(m,l,range(1,c+1)))
def molde(n):
    if n=='lado':
        a=np.array(Image.open(os.path.join(P,'margot_silhueta.png')).convert('RGBA')); r,g,b=[a[...,i].astype(int) for i in range(3)]
        suja=((r>225)&(g<25)&(b<25))|(a[...,3]<128); a=reduz(a[...,:3],np.where(suja,0,255),8.0,8.9)
    else:
        c=np.array(Image.open(os.path.join(P,'margot_silhueta_2.png')).convert('RGB')); d=reduz(c,np.full(c.shape[:2],255),7.68,6.87)
        c=d[...,:3].astype(int); d[...,3]=np.where((c[...,0]>44)|(c@[.3,.59,.11]>30),255,0)
        a=(d[15:136,0:100] if n=='sentada' else d[72:136,100:209]).copy(); a[...,3]=np.where(fecha(a),255,0)
        if n=='dormindo': a[:12,:27,3]=0; a[:9,:32,3]=0        # os Z
    a[...,3]=np.where(maior(a[...,3]>0),255,0); ys,xs=np.nonzero(a[...,3]); return a[ys.min():ys.max()+1,xs.min():xs.max()+1]
def prancha(saida,T):       # as três poses no campo em 3x, de lado também a da prova 5, e os rostos em 6x ao lado do desenho do usuário
    import margot_previa as V
    from PIL import ImageFont; ft=lambda n: ImageFont.truetype('DejaVuSans.ttf',n)
    W,H,Z=740,520,3; c=V.fundo(W,H,(206,392)); pasta=os.path.join(P,'margot_partes'); os.makedirs(pasta,exist_ok=True)
    def poe(im,x,y,*q):
        s=Image.new('L',(W,H))
        for a,b,d,e in q: ImageDraw.Draw(s).ellipse((x+a-d,y+b-e,x+a+d,y+b+e),fill=90)
        c.paste((24,26,40,255),(0,0),s); c.alpha_composite(im,(x,y))
    p={}
    for n,f in T.POSES.items():
        tl=f(); im=p[n]=Image.fromarray(tl.imagem()); im.save(os.path.join(pasta,n+'.png')); Image.fromarray(tl.P.astype(np.uint8)).save(os.path.join(pasta,n+'_partes.png')); json.dump(tl.nomes,open(os.path.join(pasta,n+'_partes.json'),'w')); print(n,im.size)
    sl=((94,196,82,10),(232,190,44,5)); poe(Image.open(os.path.join(P,'margot_p5','lado.png')).convert('RGBA'),22,20,*[(a-4,b,d,e) for a,b,d,e in sl]); poe(p['lado'],396,20,*sl); V.gente(c,358,222)
    poe(p['dormindo'],102,336,(105,98,92,11)); poe(p['sentada'],450,276,(108,192,72,11),(50,204,38,5))
    h,z=84,6; f=Image.new('RGB',(W*Z,H*Z+h*z+54),(30,30,36)); f.paste(c.convert('RGB').resize((W*Z,H*Z),0),(0,0)); d=ImageDraw.Draw(f)
    for t,x,y in (('de lado, prova 5',40,16),('de lado, agora',1180,16),('dormindo (igual)',40,860),('sentada',1180,860)): d.text((x,y),t,fill=(250,248,238),font=ft(32),stroke_width=3,stroke_fill=(30,30,36))
    seu=Image.open(os.path.join(P,'margot_rosto_frente.png')).convert('RGB').crop((80,4,700,722)); seu=seu.resize((round(seu.width*z/9.15),round(seu.height*z/9.15)),Image.LANCZOS); x=9
    for t,im,(a,b,w) in [('seu desenho',seu,(0,0,0)),('de frente, no jogo',p['sentada'],(70,-3,75)),('de lado',p['lado'],(8,28,96)),('dormindo',p['dormindo'],(4,-3,96))]:
        if w: g=Image.new('RGBA',(w,h),(118,144,94,255)); g.paste(im,(-a,-b),im); im=g.convert('RGB').resize((w*z,h*z),0)
        f.paste(im,(x,H*Z+44)); d.text((x+3,H*Z+8),t,fill=(236,232,220),font=ft(24)); x+=im.width+24
    f.save(saida); print(f.size)
