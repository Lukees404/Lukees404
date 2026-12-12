"""Gera assets/whoami.gif (desktop) e assets/whoami_m.gif (celular): crachá de papelão rasgado
com o carimbo e os campos do whoami, tudo dentro do GIF.

Uso: python scripts/whoami.py <pasta_assets>
Pra editar, mexa só em scripts/whoami.json:
- "campos": linhas [chave, valor] na ordem em que aparecem (valor longo quebra sozinho)
- "carimbo": as 3 linhas do carimbo (grande, média, pequena)
- "cracha": texto da faixa de cima"""
import sys, os, json, math, random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from papelao import *
OUTDIR=sys.argv[1]
CFG=json.load(open(os.path.join(HERE,'whoami.json'),encoding='utf-8'))
NF=10

# ------------------------------------------------------------------ carimbo (tinta falhada, muda a cada quadro)
def stamp(lines,SW,SH,seed,rot=-9):
    r=random.Random(seed); m=Image.new('L',(SW,SH),0); sd=ImageDraw.Draw(m)
    sd.rectangle((2,2,SW-3,SH-3),outline=255,width=4); sd.rectangle((10,10,SW-11,SH-11),outline=255,width=2)
    sizes=[SH*0.45,SH*0.2,SH*0.155]; ys=[SH*0.11,SH*0.56,SH*0.75]
    for t,s,y in zip(lines,sizes,ys):
        f=VT(int(s))
        while f.getlength(t)>SW-28 and f.size>10: f=VT(f.size-1)
        sd.text(((SW-f.getlength(t))/2,y),t,font=f,fill=255)
    p=m.load()
    for _ in range(SW*SH//10):
        x,y=r.randrange(SW),r.randrange(SH)
        if p[x,y]: p[x,y]=0
    for _ in range(5):
        yy=r.randrange(SH); ImageDraw.Draw(m).line((0,yy,SW,yy+r.randint(-4,4)),fill=0,width=1)
    st=Image.new('RGBA',(SW,SH),(0,0,0,0)); st.paste(PAPER+(255,),(0,0),m)
    return st.rotate(rot,expand=True,resample=Image.BICUBIC)

# ------------------------------------------------------------------ campos
def wrap(v,F,maxw):
    if F.getlength(v)<=maxw: return [v]
    out=[]
    for seg in v.split(' · '):                 # quebra preferindo o " · "
        cur=''
        for w in seg.split(' '):
            cand=(cur+' '+w).strip()
            if cur and F.getlength(cand)>maxw: out.append(cur); cur=w
            else: cur=cand
        out.append(cur)
    return out
def fields(td,x,y,maxw,F,lh,f,seed):
    keyw=max(len(k) for k,_ in CFG['campos'])+2; cw=F.getlength('M'); vx=x+cw*keyw
    r=random.Random(seed*31+f); gl=r.randrange(len(CFG['campos'])) if f==GLF else -1
    for i,(k,v) in enumerate(CFG['campos']):
        td.text((x,y),k,font=F,fill=MUTED)
        for j in range(len(k)+1,keyw-1):                       # pontinhos guiando até o valor
            cx=x+cw*j+cw/2; td.ellipse((cx-1.3,y+lh*0.55-1.3,cx+1.3,y+lh*0.55+1.3),fill=OFF)
        for n,line in enumerate(wrap(v,F,maxw-(vx-x))):
            dx=r.randint(-8,8) if i==gl else 0
            if dx: td.text((vx+dx+3,y),line,font=F,fill=ACC)   # glitch rápido num quadro
            td.text((vx+dx,y),line,font=F,fill=PAPER); y+=lh
        y+=lh*0.25
    return y,x
def cursor(td,x,y,F,f):
    td.text((x,y),'~$',font=F,fill=MUTED)
    if (f//2)%2==0: cx=x+F.getlength('~$ '); td.rectangle((cx,y+F.size*0.18,cx+F.size*0.42,y+F.size*0.92),fill=ACC)

# ------------------------------------------------------------------ crachá
def badge(w,h,seed,f,layout):
    M=8; t=BASE[(w,h,seed)].copy(); td=ImageDraw.Draw(t); r=random.Random(seed)
    td.rectangle((M+12,M+12,M+w-12,M+32),outline=PAPER+(255,),width=1)
    td.text((M+17,M+11),CFG.get('cracha',''),font=VT(22),fill=PAPER)
    bx=M+w-17
    for _ in range(int(w/9)):
        bw=r.choice([1,1,2,3]); td.rectangle((bx-bw,M+16,bx,M+28),fill=PAPER); bx-=bw+r.choice([1,2])
    layout(t,td,M+26,M+50,w-52,h-50-26,f)
    return t
BASE={}
def base(w,h,seed):
    BASE[(w,h,seed)]=piece(w+16,h+16,seed,margin=2,amp=8,band=(3,8),fibres=70,bite_dep=(3,9),bites=9)

# ------------------------------------------------------------------ carimbada
# quadros: crachá limpo -> carimbo descendo (borrado) -> impacto (tranco + respingos) -> carimbado, tinta e cursor vivos
SEQ=['vazio','descendo','impacto']+['carimbado']*8
DUR=[700,70,90]+[320]*7+[1400]
GLF=7
def ink(stamps,f,kind):
    s=stamps[f%5]
    if kind=='descendo':                                     # maior e falhado, ainda no ar
        b=s.resize((int(s.width*1.28),int(s.height*1.28)),Image.BICUBIC); a=b.split()[3]; r=random.Random(f)
        px=a.load()
        for _ in range(b.width*b.height//2):
            x,y=r.randrange(b.width),r.randrange(b.height); px[x,y]=0
        b.putalpha(a); return b,-(b.width-s.width)//2,-(b.height-s.height)//2
    return s,0,0
def slam(t,stamps,cx,cy,f,kind):
    if kind=='vazio': return
    s,ox,oy=ink(stamps,f,kind); jx,jy=(3,2) if kind=='impacto' else (0,0)
    t.alpha_composite(s,(int(cx-stamps[0].width/2+ox+jx),int(cy-stamps[0].height/2+oy+jy)))
    if kind=='impacto':                                      # respingos de tinta
        r=random.Random(77); td=ImageDraw.Draw(t)
        for _ in range(26):
            a=r.uniform(0,6.283); d=r.uniform(0.55,0.8)*stamps[0].width; x=cx+math.cos(a)*d*0.95; y=cy+math.sin(a)*d*0.5; rr=r.uniform(1,3)
            td.ellipse((x-rr,y-rr,x+rr,y+rr),fill=PAPER)

# desktop: campos à esquerda em largura cheia, carimbo batido à direita
STD=[stamp(CFG['carimbo'],270,146,i,rot=-12) for i in range(5)]
FD=VT(34); LHD=36
def lay_d(t,td,x,y,w,h,f):
    yy,_=fields(td,x+8,y+4,w*0.62,FD,LHD,f,1); cursor(td,x+8,yy+2,FD,f)
    slam(t,STD,x+w-STD[0].width/2+6,y+h/2-6,f,SEQ[f])
CWd=840; keyw=FD.getlength('M')*(max(len(k) for k,_ in CFG['campos'])+2)
n=sum(len(wrap(v,FD,(CWd-52)*0.62-keyw)) for _,v in CFG['campos'])
CHd=max(250,50+26+8+n*LHD+len(CFG['campos'])*9+48)
base(CWd,CHd,801)
W=880; H=CHd+40; fr=[]
for f in range(len(SEQ)):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); put(im,badge(CWd,CHd,801,f,lay_d),W/2,H/2,-0.6); fr.append(im)
save_gif(fr,os.path.join(OUTDIR,'whoami.gif'),dur=DUR,colors=20)

# celular: carimbo batido em cima, campos embaixo, letra maior
STM=[stamp(CFG['carimbo'],300,163,i,rot=-7) for i in range(5)]
FM=VT(36); LHM=38
def lay_m(t,td,x,y,w,h,f):
    slam(t,STM,x+w/2,y+STM[0].height/2,f,SEQ[f])
    sy=y+STM[0].height+14
    for xx in range(int(x),int(x+w),7): td.ellipse((xx-1.3,sy-1.3,xx+1.3,sy+1.3),fill=MUTED)
    yy,_=fields(td,x,sy+18,w,FM,LHM,f,2); cursor(td,x,yy+2,FM,f)
CWm=560; keyw=FM.getlength('M')*(max(len(k) for k,_ in CFG['campos'])+2)
n=sum(len(wrap(v,FM,CWm-52-keyw)) for _,v in CFG['campos'])
CHm=50+26+8+STM[0].height+32+n*LHM+len(CFG['campos'])*10+56
base(CWm,CHm,811)
W=600; H=CHm+40; fr=[]
for f in range(len(SEQ)):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); put(im,badge(CWm,CHm,811,f,lay_m),W/2,H/2,0.6); fr.append(im)
save_gif(fr,os.path.join(OUTDIR,'whoami_m.gif'),dur=DUR,colors=20)
print('ok',CHd,CHm)
