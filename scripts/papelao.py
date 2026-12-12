"""Peças compartilhadas: papelão rasgado, retícula, salvar GIF com fundo transparente."""
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageOps
HERE=os.path.dirname(os.path.abspath(__file__))
INK=(12,12,12); PAPER=(236,233,224); MUTED=(128,125,117); ACC=(212,255,58); DOT=(30,30,30); OFF=(70,68,63)
VTF=os.environ.get('VT_FONT',os.path.join(HERE,'VT323.ttf'))
VT=lambda s: ImageFont.truetype(VTF,s)
def dots_paste(t,gray,x,y,seed,cell=4,k=0.62,gamma=1.0):
    d=ImageOps.invert(halftone(gray,cell=cell,seed=seed,gamma=gamma,k=k))
    t.paste(Image.new('RGBA',d.size,(60,58,54,255)),(x+2,y+2),d); t.paste(Image.new('RGBA',d.size,PAPER+(255,)),(x,y),d)
def put(im,c,cx,cy,rot):
    c=c.rotate(rot,expand=True,resample=Image.BICUBIC); im.paste(c,(int(cx-c.width/2),int(cy-c.height/2)),c)
def barcode(td,x_right,y0,y1,w,seed):
    r=random.Random(seed); bx=x_right
    for _ in range(int(w/9)):
        bw=r.choice([1,1,2,3]); td.rectangle((bx-bw,y0,bx,y1),fill=PAPER); bx-=bw+r.choice([1,2])

def mpd(a,b,amp,depth,r):
    if depth==0: return [a]
    mx,my=(a[0]+b[0])/2,(a[1]+b[1])/2; dx,dy=b[0]-a[0],b[1]-a[1]; L=math.hypot(dx,dy) or 1; nx,ny=-dy/L,dx/L
    o=r.uniform(-amp,amp); m=(mx+nx*o,my+ny*o); return mpd(a,m,amp*0.55,depth-1,r)+mpd(m,b,amp*0.55,depth-1,r)
def brutal(x0,y0,x1,y1,r,amp=13,bites=9,depth=7,bite_dep=(6,15)):
    corners=[(x0+r.uniform(-6,8),y0+r.uniform(-6,8)),(x1+r.uniform(-8,6),y0+r.uniform(-6,8)),(x1+r.uniform(-8,6),y1+r.uniform(-8,6)),(x0+r.uniform(-6,8),y1+r.uniform(-8,6))]
    pts=[]
    for i in range(4):
        seg=mpd(corners[i],corners[(i+1)%4],amp,depth,r)
        for _ in range(r.randint(1,bites//2+1)):
            k=r.randrange(len(seg)); w=r.randint(3,max(4,len(seg)//10)); dep=r.uniform(*bite_dep)
            for j in range(max(0,k-w),min(len(seg),k+w)):
                t=1-abs(j-k)/w; x,y=seg[j]
                if i in (0,2): seg[j]=(x+r.uniform(-1.5,1.5),y+(dep*t if i==0 else -dep*t))
                else: seg[j]=(x+(-dep*t if i==1 else dep*t),y+r.uniform(-1.5,1.5))
        pts+=seg
    return pts
def inset(pts,r,lo,hi,cx,cy):
    out=[]; off=r.uniform(lo,hi)
    for x,y in pts:
        off=max(lo,min(hi,off+r.uniform(-1.2,1.2))); vx,vy=cx-x,cy-y; L=math.hypot(vx,vy) or 1; out.append((x+vx/L*off,y+vy/L*off))
    return out
def fit(pts,W,H,pad=8):
    cx,cy=W/2,H/2; xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    sx=min(1,(cx-pad)/max(1e-6,cx-min(xs)),(W-pad-cx)/max(1e-6,max(xs)-cx)); sy=min(1,(cy-pad)/max(1e-6,cy-min(ys)),(H-pad-cy)/max(1e-6,max(ys)-cy))
    return [(cx+(x-cx)*sx,cy+(y-cy)*sy) for x,y in pts]
def piece(W,H,seed,margin=6,amp=13,band=(4,15),fibres=60,bite_dep=(6,15),bites=9):
    r=random.Random(seed); outer=fit(brutal(margin,margin,W-margin,H-margin,r,amp=amp,bites=bites,bite_dep=bite_dep),W,H)
    inner=inset(outer,r,band[0],band[1],W/2,H/2)
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    om=Image.new('L',(W,H),0); ImageDraw.Draw(om).polygon(outer,fill=255)
    fl=Image.new('RGBA',(W,H),(196,192,182,255)); fd=ImageDraw.Draw(fl)
    for x in range(-H,W,5): fd.line((x,0,x+H*0.35,H),fill=(122,118,110,255),width=2)
    im.paste(fl,(0,0),om)
    for _ in range(fibres):
        x,y=outer[r.randrange(len(outer))]; vx,vy=x-W/2,y-H/2; L=math.hypot(vx,vy) or 1
        ln=r.uniform(2,7); a=r.uniform(-.6,.6); ca,sa=math.cos(a),math.sin(a); ux,uy=(vx*ca-vy*sa)/L,(vx*sa+vy*ca)/L
        d.line((x,y,x+ux*ln,y+uy*ln),fill=(225,222,213,255),width=1)
    mk=Image.new('L',(W,H),0); ImageDraw.Draw(mk).polygon(inner,fill=255)
    board=Image.new('RGBA',(W,H),INK+(255,)); bd=ImageDraw.Draw(board)
    for y in range(-6,H+6,6):
        for x in range(-6,W+6,6):
            xx=x+(3 if (y//6)%2 else 0); bd.ellipse((xx-1,y-1,xx+1,y+1),fill=DOT+(255,))
    for _ in range(max(2,W//150)):
        x0=r.uniform(0,W); bd.line((x0,0,x0+r.uniform(-40,40),H),fill=(28,28,27,255),width=1)
    im.paste(board,(0,0),mk); return im
def halftone(gray,cell=5,angle=45,seed=0,gamma=1.1,k=0.78):
    rnd=random.Random(seed); S=gray.size; big=gray.rotate(angle,expand=True,fillcolor=255); Wb,Hb=big.size
    out=Image.new('L',(Wb,Hb),255); d=ImageDraw.Draw(out); px=big.load(); ox,oy=rnd.uniform(0,cell),rnd.uniform(0,cell)
    for y in range(int(oy)-cell,Hb,cell):
        for x in range(int(ox)-cell,Wb,cell):
            cx,cy=x+cell/2,y+cell/2
            if not(0<=cx<Wb and 0<=cy<Hb): continue
            r=(1-px[int(cx),int(cy)]/255)**gamma*cell*k*rnd.uniform(0.85,1.12)
            if r>0.35: d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=0)
    out=out.rotate(-angle,expand=True,fillcolor=255); w,h=out.size
    return out.crop(((w-S[0])//2,(h-S[1])//2,(w-S[0])//2+S[0],(h-S[1])//2+S[1]))

def save_gif(frames,path,dur=150,colors=24,boil_edges=True,hold=1,loop=0):
    if boil_edges: frames=boil(frames,hold=hold)
    KEY=(255,0,255); flats=[]
    for f in frames:
        b=Image.new('RGB',f.size,KEY); b.paste(f.convert('RGB'),(0,0),f.split()[3].point(lambda v:255 if v>128 else 0)); flats.append(b)
    W,H=flats[0].size; strip=Image.new('RGB',(W,H*len(flats)))
    for i,f in enumerate(flats): strip.paste(f,(0,i*H))
    pq=strip.quantize(colors=colors+1,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
    pal=pq.getpalette()[:(colors+1)*3]; nc=len(pal)//3
    ti=min(range(nc),key=lambda i:abs(pal[3*i]-255)+pal[3*i+1]+abs(pal[3*i+2]-255)); pal[3*ti:3*ti+3]=list(KEY)
    pi=Image.new('P',(1,1)); pi.putpalette(pal+[0]*(768-len(pal)))
    q=[f.quantize(palette=pi,dither=Image.Dither.NONE) for f in flats]
    kw=dict(save_all=True,append_images=q[1:],duration=dur,optimize=False,disposal=2,transparency=ti)
    if loop is not None: kw['loop']=loop          # loop=None: toca uma vez e para no último quadro
    q[0].save(path,**kw)

# ------------------------------------------------------------------ borda "fervendo"
# animação de leve do rasgado: a faixa da borda (de fora até ~14px pra dentro) é entortada por um campo de
# deslocamento suave que muda a cada quadro, em ciclo de 3 desenhos (o "line boil" de animação feita à mão).
# O miolo do cartão não mexe, então texto e números ficam parados.
def boil(frames,amp=1.5,inner=10,outer=4,cycle=3,grid=22,seed=7,hold=1):
    import numpy as np
    from PIL import ImageFilter
    out=[]; cache={}
    for k,f in enumerate(frames):
        f=f.convert('RGBA'); W,H=f.size; a=f.split()[3].point(lambda v:255 if v>=128 else 0)
        er=a.filter(ImageFilter.MinFilter(2*inner+1)); di=a.filter(ImageFilter.MaxFilter(2*outer+1))
        band=(np.asarray(di)>0)&~(np.asarray(er)>0)
        band[:3,:]=band[-3:,:]=False; band[:,:3]=band[:,-3:]=False      # nunca encosta na beira do GIF
        v=(k//hold)%cycle
        if (W,H,v) not in cache:
            r=random.Random(seed*100+v); gw,gh=W//grid+3,H//grid+3
            fx=Image.new('F',(gw,gh)); fy=Image.new('F',(gw,gh))
            for yy in range(gh):
                for xx in range(gw): fx.putpixel((xx,yy),r.uniform(-amp,amp)); fy.putpixel((xx,yy),r.uniform(-amp,amp))
            dx=np.asarray(fx.resize((W,H),Image.BICUBIC)); dy=np.asarray(fy.resize((W,H),Image.BICUBIC))
            ys,xs=np.mgrid[0:H,0:W]
            cache[(W,H,v)]=(np.clip(np.rint(ys+dy),0,H-1).astype(int),np.clip(np.rint(xs+dx),0,W-1).astype(int))
        sy,sx=cache[(W,H,v)]
        src=np.asarray(f); warped=src[sy,sx]
        res=src.copy(); res[band]=warped[band]
        out.append(Image.fromarray(res,'RGBA'))
    return out
