"""Gera o card de status (contribuições em retícula, dia de hoje pulsando).
Saídas: <saida.gif> (desktop) e <saida>_m.gif (celular).
Uso: python status.py <usuario> <saida.gif> [contrib.json]"""
import sys, json, re, datetime, urllib.request, os
from PIL import Image, ImageDraw, ImageFont
USER=sys.argv[1]; OUT=sys.argv[2]
INK=(12,12,12); PAPER=(236,233,224); MUTED=(128,125,117); ACC=(212,255,58); DOT=(30,30,30); OFF=(70,68,63)
FONT=os.environ.get('MONO_FONT','/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf')
def font(s): return ImageFont.truetype(FONT,s)
def fetch(url):
    req=urllib.request.Request(url,headers={'User-Agent':'profile-status-card'})
    return urllib.request.urlopen(req,timeout=30).read().decode()
if len(sys.argv)>3:
    days=json.load(open(sys.argv[3])); extra=json.loads(os.environ.get('EXTRA','{}'))
else:
    h=fetch(f'https://github.com/users/{USER}/contributions')
    cells=re.findall(r'data-date="(\d{4}-\d\d-\d\d)" id="([^"]+)"[^>]*data-level="(\d)"',h)
    tips=dict(re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)</tool-tip>',h))
    days=[]
    for date,cid,lvl in cells:
        m=re.match(r'(\d+) contribution',tips.get(cid,'')); days.append((date,int(lvl),int(m.group(1)) if m else 0))
    days.sort()
    u=json.loads(fetch(f'https://api.github.com/users/{USER}'))
    extra={'repos':u.get('public_repos',0),'followers':u.get('followers',0)}
days=[(datetime.date.fromisoformat(d),l,n) for d,l,n in days]
total=sum(n for _,_,n in days); active=sum(1 for _,_,n in days if n)
best=max(days,key=lambda x:x[2])
longest=cur=run=0
for _,_,n in days:
    run=run+1 if n else 0; longest=max(longest,run)
for _,_,n in reversed(days):
    if n: cur+=1
    else:
        if cur or _==days[-1][0]: 
            if cur: break
            continue
        break
MES=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez']
W,H=880,340
import random, math
# ---- borda de papelão rasgado ----
def mpd(a,b,amp,depth,r):
    if depth==0: return [a]
    mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2
    dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy) or 1; nx,ny=-dy/L,dx/L
    o=r.uniform(-amp,amp); m=(mx+nx*o,my+ny*o)
    return mpd(a,m,amp*0.55,depth-1,r)+mpd(m,b,amp*0.55,depth-1,r)
def brutal(x0,y0,x1,y1,r,amp=13,bites=9,depth=7,bite_dep=(6,15)):
    corners=[(x0+r.uniform(-6,8),y0+r.uniform(-6,8)),(x1+r.uniform(-8,6),y0+r.uniform(-6,8)),(x1+r.uniform(-8,6),y1+r.uniform(-8,6)),(x0+r.uniform(-6,8),y1+r.uniform(-8,6))]
    cx,cy=(x0+x1)/2,(y0+y1)/2; pts=[]
    for i in range(4):
        a,b=corners[i],corners[(i+1)%4]
        seg=mpd(a,b,amp,depth,r)
        for _ in range(r.randint(1,bites//2+1)):
            k=r.randrange(len(seg)); w=r.randint(3,max(4,len(seg)//10)); dep=r.uniform(*bite_dep)
            for j in range(max(0,k-w),min(len(seg),k+w)):
                t=1-abs(j-k)/w; x,y=seg[j]; vx,vy=cx-x,cy-y; L=math.hypot(vx,vy) or 1
                # push inward along the edge normal, not toward centre (keeps long strips flat)
                if i in (0,2): seg[j]=(x+r.uniform(-1.5,1.5),y+(dep*t if i==0 else -dep*t))
                else: seg[j]=(x+(-dep*t if i==1 else dep*t),y+r.uniform(-1.5,1.5))
        pts+=seg
    return pts
def inset(pts,r,lo,hi,cx,cy):
    out=[]; off=r.uniform(lo,hi)
    for x,y in pts:
        off=max(lo,min(hi,off+r.uniform(-1.2,1.2)))
        vx,vy=cx-x,cy-y; L=math.hypot(vx,vy) or 1; out.append((x+vx/L*off,y+vy/L*off))
    return out
def fit(pts,W,H,pad=8):
    cx,cy=W/2,H/2
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    sx=min(1,(cx-pad)/max(1e-6,cx-min(xs)),(W-pad-cx)/max(1e-6,max(xs)-cx))
    sy=min(1,(cy-pad)/max(1e-6,cy-min(ys)),(H-pad-cy)/max(1e-6,max(ys)-cy))
    return [(cx+(x-cx)*sx,cy+(y-cy)*sy) for x,y in pts]
def piece(W,H,seed,margin=6,amp=13,band=(4,15),fibres=60,bite_dep=(6,15),bites=9,flute=(122,118,110),bandc=(196,192,182),fibrec=(225,222,213)):
    r=random.Random(seed)
    outer=fit(brutal(margin,margin,W-margin,H-margin,r,amp=amp,bites=bites,bite_dep=bite_dep),W,H)
    inner=inset(outer,r,band[0],band[1],W/2,H/2)
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    om=Image.new('L',(W,H),0); ImageDraw.Draw(om).polygon(outer,fill=255)
    fl=Image.new('RGBA',(W,H),bandc+(255,)); fd=ImageDraw.Draw(fl)
    for x in range(-H,W,5): fd.line((x,0,x+H*0.35,H),fill=flute+(255,),width=2)
    im.paste(fl,(0,0),om)
    for _ in range(fibres):
        x,y=outer[r.randrange(len(outer))]; vx,vy=x-W/2,y-H/2; L=math.hypot(vx,vy) or 1
        ln=r.uniform(2,7); a=r.uniform(-.6,.6); ca,sa=math.cos(a),math.sin(a)
        ux,uy=(vx*ca-vy*sa)/L,(vx*sa+vy*ca)/L
        d.line((x,y,x+ux*ln,y+uy*ln),fill=fibrec+(255,),width=1)
    im_mask=Image.new('L',(W,H),0); ImageDraw.Draw(im_mask).polygon(inner,fill=255)
    board=Image.new('RGBA',(W,H),INK+(255,)); bd=ImageDraw.Draw(board)
    for y in range(-6,H+6,6):
        for x in range(-6,W+6,6):
            xx=x+(3 if (y//6)%2 else 0); bd.ellipse((xx-1,y-1,xx+1,y+1),fill=DOT+(255,))
    for _ in range(max(2,W//150)):
        x0=r.uniform(0,W); bd.line((x0,0,x0+r.uniform(-40,40),H),fill=(28,28,27,255),width=1)
    im.paste(board,(0,0),im_mask)
    return im,im_mask
def mix(a,b,t): return tuple(int(a[k]+(b[k]-a[k])*t) for k in range(3))
ROWS=[('contribuições',f'{total}'),('dias ativos',f'{active}'),('melhor dia',f'{best[2]} · {best[0].day:02d} {MES[best[0].month-1]}'),
      ('maior sequência',f'{longest}d'),('sequência atual',f'{cur}d'),('repos públicos',f"{extra.get('repos','-')}")]
def bg(W,H,M):
    card=Image.new('RGB',(W,H),INK); d=ImageDraw.Draw(card)
    for y in range(-10,H+10,6):
        for x in range(-10,W+10,6):
            xx=x+(3 if (y//6)%2 else 0); d.ellipse((xx-1,y-1,xx+1,y+1),fill=DOT)
    for (cx,cy,sx,sy) in [(14+M,14+M,1,1),(W-15-M,14+M,-1,1),(14+M,H-15-M,1,-1),(W-15-M,H-15-M,-1,-1)]:
        d.line((cx,cy,cx+12*sx,cy),fill=(90,88,82)); d.line((cx,cy,cx,cy+12*sy),fill=(90,88,82))
    return card,d
def grid(d,ds,GX,GY,C,FS,sc,maxn):
    off=(ds[0][0].weekday()+1)%7; nweeks=(len(ds)+off+6)//7; T=None
    for i,(dt,l,n) in enumerate(ds):
        idx=i+off; wk,wd=idx//7,idx%7
        cx=GX+wk*C+C/2; cy=GY+wd*C+C/2
        if dt.day==1 and wk<nweeks-1: d.text((GX+wk*C,GY-FS.size-6),MES[dt.month-1],font=FS,fill=MUTED)
        if i==len(ds)-1: T=(cx,cy); continue   # hoje: desenhado pulsando depois
        if n==0: r=1.6*sc; col=OFF
        else: r=(2.4+4.4*(min(n,maxn)/maxn)**0.6)*sc; col=PAPER
        d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=col)
    return T
def legend(d,x,y,FS,sc):
    d.ellipse((x,y+FS.size*.25,x+8*sc,y+FS.size*.25+8*sc),fill=ACC); x+=14*sc; d.text((x,y),'hoje',font=FS,fill=MUTED); x+=FS.getlength('hoje')+22*sc
    d.text((x,y),'menos',font=FS,fill=MUTED); x+=FS.getlength('menos')+14*sc
    for j,r in enumerate([1.6,2.6,4,5.5,6.8]):
        r*=sc; cx=x+7*sc; cy=y+FS.size*.55; d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=OFF if j==0 else PAPER); x+=17*sc
    d.text((x+4,y),'mais',font=FS,fill=MUTED)
def desktop():
    W,H,M=880,340,12; im,d=bg(W,H,M)
    F=font(15); FS=font(11); X0=40+M//2
    d.text((X0,32+M//2),'~/lukees404 ',font=F,fill=MUTED); d.text((X0+F.getlength('~/lukees404 '),32+M//2),'$ git log --stat --since=1y',font=F,fill=PAPER)
    cw=F.getlength('M')
    for i,(k,v) in enumerate(ROWS):
        col,row=i//3,i%3; x=X0+col*410; y=70+M//2+row*26
        lead=k+' '+'.'*(26-len(k)-len(v))+' '
        d.text((x,y),lead,font=F,fill=MUTED); d.text((x+cw*len(lead),y),v,font=F,fill=PAPER)
    T=grid(d,days,X0,176+M//2,15,FS,1,max(1,best[2]))
    ly=H-36-M//2
    d.text((X0,ly),f'{days[0][0].isoformat()} → {days[-1][0].isoformat()}',font=FS,fill=MUTED)
    legend(d,W-40-M//2-262,ly,FS,1)
    return im,T,1,348
def mobile():
    # celular: uma coluna, letras grandes, só os últimos 6 meses (26 semanas)
    W,M=600,12; F=font(26); FS=font(19); X0=40+M//2; C=19; sc=1.3
    rec=days[-(26*7-((days[-1][0].weekday()+1)%7)-1+7):]  # termina hoje, começa num domingo
    while (rec[0][0].weekday()+1)%7: rec=rec[1:]
    H=40+M//2+40+len(ROWS)*38+44+26+7*C+34+2*30+36
    im,d=bg(W,H,M)
    y=40+M//2
    d.text((X0,y),'$ git log --since=1y',font=F,fill=PAPER); y+=40+8
    cw=F.getlength('M')
    for k,v in ROWS:
        lead=k+' '+'.'*(28-len(k)-len(v))+' '
        d.text((X0,y),lead,font=F,fill=MUTED); d.text((X0+cw*len(lead),y),v,font=F,fill=PAPER); y+=38
    y+=44+FS.size
    T=grid(d,rec,X0,y,C,FS,sc,max(1,max(n for _,_,n in rec)))
    y+=7*C+34
    d.text((X0,y),f'{rec[0][0].isoformat()} → {rec[-1][0].isoformat()}',font=FS,fill=MUTED); y+=30
    legend(d,X0,y,FS,sc)
    return im,T,sc,349
def animate(im,T,sc,seed,out):
    W,H=im.size; TX,TY=T
    OX,OY=26,28; CW,CH=W+2*OX,H+2*OY
    board,mask=piece(CW,CH,seed,margin=8,amp=16,band=(5,15),fibres=140,bite_dep=(8,22),bites=10)
    frames=[]; N=12
    for k in range(N):
        t=k/N; fr=im.copy(); fd=ImageDraw.Draw(fr)
        for ph in (0,0.5):                      # dois anéis se expandindo
            u=(t+ph)%1; rr=(4+11*u)*sc
            fd.ellipse((TX-rr,TY-rr,TX+rr,TY+rr),outline=mix(ACC,INK,u),width=2)
        rc=(3.2+1.6*math.sin(2*math.pi*t))*sc
        fd.ellipse((TX-rc,TY-rc,TX+rc,TY+rc),fill=ACC)
        lay=Image.new('RGBA',(CW,CH),(0,0,0,0)); lay.paste(fr.convert('RGBA'),(OX,OY))
        o=board.copy(); o.paste(lay,(0,0),Image.composite(lay.split()[3],Image.new('L',(CW,CH),0),mask))
        frames.append(o)
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from papelao import boil; frames=boil(frames)   # borda fervendo
    # GIF com fundo transparente: paleta única, cor-chave magenta
    KEY=(255,0,255)
    def flat(f):
        b=Image.new('RGB',f.size,KEY); b.paste(f,(0,0),f.split()[3].point(lambda v:255 if v>=128 else 0)); return b
    flats=[flat(f) for f in frames]
    strip=Image.new('RGB',(CW*N,CH)); [strip.paste(f,(i*CW,0)) for i,f in enumerate(flats)]
    pal=strip.quantize(colors=48,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    pl=pal.getpalette()[:48*3]
    key=min(range(48),key=lambda i:sum((pl[i*3+c]-KEY[c])**2 for c in range(3)))
    outs=[f.quantize(palette=pal,dither=Image.Dither.NONE) for f in flats]
    outs[0].save(out,save_all=True,append_images=outs[1:],duration=110,loop=0,transparency=key,disposal=2,optimize=False)
animate(*desktop(),OUT)
base,ext=os.path.splitext(OUT)
animate(*mobile(),base+'_m'+ext)   # versão celular: assets/status_m.gif
print(total,active,best,longest,cur)
