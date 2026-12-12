"""Gera assets/stack.gif (desktop) e assets/stack_m.gif (celular):
adesivos das tecnologias detectadas nos repositórios + atividade do último ano + nota geral do perfil.

Uso: python scripts/stack.py <usuario> <pasta_assets> [dados.json]
- sem dados.json: lê o perfil público no GitHub (atividade, contribuições, seguidores) e a API REST
  (repos públicos do usuário e das orgs dele: linguagens, package.json, Dockerfile, estrelas).
- scripts/stack.json: "incluir" (sempre aparece, ex.: coisa de repo privado), "excluir", "max".
A nota usa a mesma fórmula do github-readme-stats (S, A+, A, A-, B+, B, B-, C+, C)."""
import sys, os, io, re, json, math, random, html, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps
USER=sys.argv[1]; OUTDIR=sys.argv[2]
HERE=os.path.dirname(os.path.abspath(__file__))
INK=(12,12,12); PAPER=(236,233,224); MUTED=(128,125,117); ACC=(212,255,58); DOT=(30,30,30); OFF=(70,68,63)
VTF=os.environ.get('VT_FONT',os.path.join(HERE,'VT323.ttf'))
VT=lambda s: ImageFont.truetype(VTF,s)

# ------------------------------------------------------------------ dados
def get(url,api=False):
    h={'User-Agent':'profile-stack-card'}
    if api and os.environ.get('GITHUB_TOKEN'): h['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
    return urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=30).read().decode()
def jget(url):
    try: return json.loads(get(url,True))
    except Exception: return None
# tecnologia -> (slug do simple-icons, rótulo)
TECH={'TypeScript':('typescript','typescript'),'JavaScript':('javascript','javascript'),'Python':('python','python'),
      'HTML':('html5','html'),'CSS':('css3','css'),'Java':('openjdk','java'),'C#':('dotnet','c#'),'PHP':('php','php'),
      'Go':('go','go'),'Rust':('rust','rust'),'Kotlin':('kotlin','kotlin'),'Dart':('dart','dart'),'C':('c','c'),'C++':('cplusplus','c++'),
      'react':('react','react'),'next':('nextdotjs','next.js'),'vue':('vuedotjs','vue'),'svelte':('svelte','svelte'),
      'node':('nodedotjs','node.js'),'express':('express','express'),'nestjs':('nestjs','nestjs'),'prisma':('prisma','prisma'),
      'postgres':('postgresql','postgres'),'mysql':('mysql','mysql'),'mongodb':('mongodb','mongodb'),'tailwind':('tailwindcss','tailwind'),
      'vite':('vite','vite'),'docker':('docker','docker'),'jest':('jest','jest'),'vitest':('vitest','vitest'),'supabase':('supabase','supabase')}
DEPS={'react':'react','next':'next','vue':'vue','svelte':'svelte','express':'express','@nestjs/core':'nestjs','prisma':'prisma',
      '@prisma/client':'prisma','pg':'postgres','postgres':'postgres','mysql2':'mysql','mongoose':'mongodb','mongodb':'mongodb',
      'tailwindcss':'tailwind','vite':'vite','jest':'jest','vitest':'vitest','@supabase/supabase-js':'supabase'}
def collect():
    prof=get(f'https://github.com/{USER}')
    m=re.search(r'data-percentages="([^"]+)"',prof); pct=json.loads(html.unescape(m.group(1))) if m else {}
    m=re.search(r'Contributed to(.*?)</div>',prof,re.S); contrib_to=0
    if m:
        t=re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',m.group(1)))
        contrib_to=len(re.findall(r'[\w.-]+/[\w.-]+',t)); k=re.search(r'and (\d+) other',t); contrib_to+=int(k.group(1)) if k else 0
    m=re.search(r'([\d.,k]+)</span>\s*followers',prof); followers=int(m.group(1).replace(',','')) if m and m.group(1).replace(',','').isdigit() else 0
    c=get(f'https://github.com/users/{USER}/contributions')
    m=re.search(r'([\d,]+)\s+contributions?\s+in the last year',c); total=int(m.group(1).replace(',','')) if m else 0
    repos=[r for r in (jget(f'https://api.github.com/users/{USER}/repos?per_page=100&type=owner') or []) if not r.get('fork')]
    stars=sum(r.get('stargazers_count',0) for r in repos)
    for o in jget(f'https://api.github.com/users/{USER}/orgs') or []:
        repos+=[r for r in (jget(f"https://api.github.com/orgs/{o['login']}/repos?per_page=100") or []) if not r.get('fork')]
    langs={}; found={}
    for r in repos:
        full=r['full_name']
        for k,v in (jget(f'https://api.github.com/repos/{full}/languages') or {}).items(): langs[k]=langs.get(k,0)+v
        names=[x['name'] for x in (jget(f'https://api.github.com/repos/{full}/contents') or []) if isinstance(x,dict)]
        if any(n.lower().startswith(('dockerfile','docker-compose','compose.y')) for n in names): found['docker']=found.get('docker',0)+1
        if 'prisma' in names: found['prisma']=found.get('prisma',0)+1
        if 'package.json' in names:
            try:
                pj=json.loads(get(f"https://raw.githubusercontent.com/{full}/{r.get('default_branch','main')}/package.json"))
                deps={**pj.get('dependencies',{}),**pj.get('devDependencies',{})}; found['node']=found.get('node',0)+1
                for d,t in DEPS.items():
                    if d in deps: found[t]=found.get(t,0)+1
            except Exception: pass
    return dict(pct=pct,total=total,contrib_to=contrib_to,followers=followers,stars=stars,langs=langs,found=found)
D=json.load(open(sys.argv[3])) if len(sys.argv)>3 else collect()
CFG=json.load(open(os.path.join(HERE,'stack.json'))) if os.path.exists(os.path.join(HERE,'stack.json')) else {}

# tecnologias: incluir (na ordem) + linguagens por bytes + libs por nº de repos
order=list(CFG.get('incluir',[]))
for k,_ in sorted(D['langs'].items(),key=lambda x:-x[1]):
    if k in TECH and k not in order: order.append(k)
for k,_ in sorted(D['found'].items(),key=lambda x:-x[1]):
    if k in TECH and k not in order: order.append(k)
order=[k for k in order if k not in CFG.get('excluir',[]) and k in TECH][:CFG.get('max',10)]
items=[TECH[k] for k in order]

# nota geral: fórmula do github-readme-stats (calculateRank)
pct=D['pct']; total=D['total']
commits=round(total*pct.get('Commits',0)/100); prs=round(total*pct.get('Pull requests',0)/100)
issues=round(total*pct.get('Issues',0)/100); reviews=round(total*pct.get('Code review',0)/100)
expc=lambda x:1-2**-x; logn=lambda x:x/(1+x)
W8=[(2,expc(commits/250)),(3,expc(prs/50)),(1,expc(issues/25)),(1,expc(reviews/2)),(4,logn(D['stars']/50)),(1,logn(D['followers']/10))]
rank=1-sum(w*v for w,v in W8)/sum(w for w,_ in W8)
LEVELS=['S','A+','A','A-','B+','B','B-','C+','C']; TH=[1,12.5,25,37.5,50,62.5,75,87.5,100]
level=LEVELS[next(i for i,t in enumerate(TH) if rank*100<=t)]
STATS=[('estrelas',f"{D['stars']}"),('commits (ano)',f'{commits}'),('pull requests',f'{prs}'),('issues',f'{issues}'),
       ('contribuiu em',f"{D['contrib_to']}"),('seguidores',f"{D['followers']}")]

# ------------------------------------------------------------------ papelão rasgado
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

# ------------------------------------------------------------------ adesivos das tecnologias
import cairosvg
from simpleicons.all import icons
IS=64
def icon_gray(slug):
    ic=icons.get(slug); g=Image.new('L',(IS+8,IS+8),255)
    if ic is None: return g
    svg=(ic.raw_svg if hasattr(ic,'raw_svg') else ic.svg).replace('<svg ','<svg fill="#000" ',1)
    a=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=IS,output_height=IS))).split()[3]
    g.paste(0,(4,4),a); return g
GR=[icon_gray(s) for s,_ in items]
BASE=[piece(166,180,500+i,margin=2,amp=6,band=(3,6),fibres=45,bite_dep=(2,5),bites=8) for i in range(len(items))]
ROT=[random.Random(9+i).choice([-2.5,-1.5,1,2,2.5]) for i in range(len(items))]
f_lab=VT(28); f_idx=VT(22); NTOT=len(items)+2
def tile(i,seed):
    T,TH,M=150,164,8; t=BASE[i].copy(); td=ImageDraw.Draw(t); r=random.Random(300+i)
    td.rectangle((M+12,M+12,M+T-12,M+32),outline=PAPER+(255,),width=1)
    td.text((M+17,M+11),f'{i+1:02d}/{NTOT:02d}',font=f_idx,fill=PAPER)
    bx=M+T-17
    for _ in range(14):
        w=r.choice([1,1,2,3]); td.rectangle((bx-w,M+16,bx,M+28),fill=PAPER); bx-=w+r.choice([1,2])
    dots=ImageOps.invert(halftone(GR[i],cell=4,seed=seed*31+i,gamma=1.0,k=0.62))
    ix=M+22; iy=M+44                                         # ícone com folga da borda rasgada
    t.paste(Image.new('RGBA',dots.size,(60,58,54,255)),(ix+2,iy+2),dots); t.paste(Image.new('RGBA',dots.size,PAPER+(255,)),(ix,iy),dots)
    rr_=random.Random(seed*97+i)
    for y in range(M+40,M+110,5):
        for x in range(M+T-46,M+T-20,5):
            v=((x-(M+T-46))+(y-(M+40)))/96; rr=v*2.2*rr_.uniform(.8,1.15)
            if rr>0.35: td.ellipse((x-rr,y-rr,x+rr,y+rr),fill=PAPER+(255,))
    lab=items[i][1].upper(); fl=f_lab
    while fl.getlength(lab)>T-46 and fl.size>16: fl=VT(fl.size-1)          # rótulo encolhe pra caber
    lw=fl.getlength(lab)
    td.text((M+20,M+TH-48+(28-fl.size)*0.8),lab,font=fl,fill=PAPER); td.rectangle((M+20,M+TH-18,M+20+min(lw,T-56),M+TH-15),fill=PAPER)
    return t
def tiles(im,seed,x0,y0,cols,cw,ch,sc):
    n=len(items); rows=(n+cols-1)//cols
    for i in range(n):
        t=tile(i,seed*10+i+1); t=t.resize((int(t.width*sc),int(t.height*sc)),Image.LANCZOS).rotate(ROT[i],expand=True,resample=Image.BICUBIC)
        row=i//cols; inrow=min(cols,n-row*cols); ox=x0+(cols-inrow)*cw/2   # última linha centralizada
        cx=ox+(i%cols)*cw+cw/2; cy=y0+row*ch+ch/2; im.paste(t,(int(cx-t.width/2),int(cy-t.height/2)),t)

# ------------------------------------------------------------------ cartões no mesmo molde dos adesivos
# cada cartão: papelão rasgado, faixa com índice + código de barras, conteúdo em retícula fervendo, rótulo sublinhado
CARDBASE={}
def card(w,h,seed,idx,label,body):
    M=8
    if (w,h,seed) not in CARDBASE: CARDBASE[(w,h,seed)]=piece(w+2*M,h+2*M,seed,margin=2,amp=8,band=(3,8),fibres=70,bite_dep=(3,9),bites=9)
    t=CARDBASE[(w,h,seed)].copy(); td=ImageDraw.Draw(t); r=random.Random(seed)
    td.rectangle((M+12,M+12,M+w-12,M+32),outline=PAPER+(255,),width=1)
    td.text((M+17,M+11),f'{idx:02d}/{NTOT:02d}',font=f_idx,fill=PAPER)
    bx=M+w-17
    for _ in range(int(w/9)):
        bw=r.choice([1,1,2,3]); td.rectangle((bx-bw,M+16,bx,M+28),fill=PAPER); bx-=bw+r.choice([1,2])
    body(t,td,M+26,M+46,w-52,h-46-60)     # área útil: x,y,largura,altura
    lw=f_lab.getlength(label); lx=M+(w-lw)/2; td.text((lx,M+h-50),label,font=f_lab,fill=PAPER)   # título centralizado
    td.rectangle((lx,M+h-20,lx+lw,M+h-17),fill=PAPER)
    return t
def dots_paste(t,gray,x,y,seed,cell=4,k=0.62,gamma=1.0):
    d=ImageOps.invert(halftone(gray,cell=cell,seed=seed,gamma=gamma,k=k))
    t.paste(Image.new('RGBA',d.size,(60,58,54,255)),(x+2,y+2),d); t.paste(Image.new('RGBA',d.size,PAPER+(255,)),(x,y),d)
def dotted(td,x0,y0,x1,y1,step=6,r=1.4,col=MUTED):
    n=int(math.hypot(x1-x0,y1-y0)/step)
    for k in range(n+1):
        x=x0+(x1-x0)*k/max(1,n); y=y0+(y1-y0)*k/max(1,n); td.ellipse((x-r,y-r,x+r,y+r),fill=col)
def body_activity(seed,F,FS,L,f=0):
    def b(t,td,x,y,w,h):
        cx,cy=x+w/2,y+h/2+4
        dotted(td,cx-L,cy,cx+L,cy); dotted(td,cx,cy-L,cx,cy+L)
        # radar: ponteiro girando com rastro pontilhado
        for k,fade in enumerate((1,.55,.3)):
            a=2*math.pi*(f-k*0.35)/NF-math.pi/2; col=tuple(int(MUTED[i]+(PAPER[i]-MUTED[i])*fade) if k==0 else int(DOT[i]+(MUTED[i]-DOT[i])*fade) for i in range(3))
            dotted(td,cx,cy,cx+L*math.cos(a),cy+L*math.sin(a),step=5,r=1.6 if k==0 else 1.2,col=col)
        ax=[('Code review',0,-1),('Issues',1,0),('Pull requests',0,1),('Commits',-1,0)]
        pts=[(cx+ux*L*max(.05,pct.get(n,0)/100),cy+uy*L*max(.05,pct.get(n,0)/100)) for n,ux,uy in ax]
        bx0,by0=int(min(p[0] for p in pts))-6,int(min(p[1] for p in pts))-6
        g=Image.new('L',(int(max(p[0] for p in pts))-bx0+7,int(max(p[1] for p in pts))-by0+7),255)
        ImageDraw.Draw(g).polygon([(px-bx0,py-by0) for px,py in pts],fill=0)
        dots_paste(t,g,bx0,by0,seed,cell=4,k=0.7)
        for (n,ux,uy),(px,py) in zip(ax,pts):
            if pct.get(n,0):
                u=(f/NF)%1; rr=5+9*u; c_=tuple(int(ACC[i]+(INK[i]-ACC[i])*u) for i in range(3))
                td.ellipse((px-rr,py-rr,px+rr,py+rr),outline=c_,width=2)
                td.ellipse((px-4,py-4,px+4,py+4),fill=ACC,outline=INK)
            txt=f"{pct.get(n,0)}%"; lab=n.lower(); gp=10
            if ux==0:
                seq=[(lab,FS,MUTED),(txt,F,PAPER)] if uy<0 else [(txt,F,PAPER),(lab,FS,MUTED)]
                yy=cy-L-gp-(F.size+FS.size) if uy<0 else cy+L+gp
                for s_,f_,c_ in seq: td.text((cx-f_.getlength(s_)/2,yy),s_,font=f_,fill=c_); yy+=f_.size
            else:
                wv=max(F.getlength(txt),FS.getlength(lab)); x_=cx+L+gp if ux>0 else cx-L-gp-wv
                td.text((x_+(0 if ux>0 else wv-F.getlength(txt)),cy-F.size),txt,font=F,fill=PAPER)
                td.text((x_+(0 if ux>0 else wv-FS.getlength(lab)),cy+2),lab,font=FS,fill=MUTED)
    return b
def body_stats(F,lh,f=0):
    def b(t,td,x,y,w,h):
        yy=y+(h-len(STATS)*lh)/2; sel=(f*len(STATS)//NF)%len(STATS)
        for j,(k,v) in enumerate(STATS):
            if j==sel:   # linha selecionada como num terminal: fundo papel, texto preto, cursor piscando
                td.rectangle((x-6,yy+2,x+w+6,yy+lh-2),fill=PAPER)
                td.text((x,yy),k,font=F,fill=INK); vx=x+w-F.getlength(v); td.text((vx,yy),v,font=F,fill=INK)
                if f%2==0: td.rectangle((x+F.getlength(k)+6,yy+6,x+F.getlength(k)+6+F.size*0.45,yy+lh-6),fill=INK)
                yy+=lh; continue
            td.text((x,yy),k,font=F,fill=PAPER); vx=x+w-F.getlength(v); xx=x+F.getlength(k)+6
            while xx<vx-10: td.text((xx,yy),'.',font=F,fill=MUTED); xx+=F.getlength('.')+3
            td.text((vx,yy),v,font=F,fill=PAPER); yy+=lh
    return b
def body_grade(seed,FS):
    def b(t,td,x,y,w,h):
        R=min(w,h-26)/2-6; cx,cy=x+w/2,y+R+6
        n=72
        for k in range(n):                       # trilha pontilhada
            a=2*math.pi*k/n; px,py=cx+R*math.sin(a),cy-R*math.cos(a); td.ellipse((px-2,py-2,px+2,py+2),fill=OFF)
        prog=max(0.02,1-rank); td.arc((cx-R-4,cy-R-4,cx+R+4,cy+R+4),-90,-90+360*prog,fill=PAPER,width=8)
        f=VT(int(R*1.25)); g=Image.new('L',(int(f.getlength(level))+12,int(f.size*0.9)),255)
        ImageDraw.Draw(g).text((6,-int(f.size*0.12)),level,font=f,fill=0)
        dots_paste(t,g,int(cx-g.width/2),int(cy-g.height/2),seed,cell=4,k=0.68,gamma=0.9)
        s_=f'top {round(rank*100)}%'; td.text((cx-FS.getlength(s_)/2,y+h-FS.size),s_,font=FS,fill=MUTED)
    return b
NUMS=[('estrelas',D['stars']),('commits',commits),('pull reqs',prs),('issues',issues),('repos',D['contrib_to']),('seguidores',D['followers'])]
def body_numbers(seed,f,NS,FS,cols=3):
    def b(t,td,x,y,w,h):
        rows=(len(NUMS)+cols-1)//cols; cw,ch=w/cols,h/rows; fN=VT(NS)
        g=Image.new('L',(int(w),int(h)),255); gd=ImageDraw.Draw(g); solid=Image.new('L',(int(w),int(h)),0); sd=ImageDraw.Draw(solid)
        for c in range(1,cols):                 # pontilhado separando as colunas
            for yy in range(int(y),int(y+h),7): td.ellipse((x+c*cw-4-1.3,yy-1.3,x+c*cw-4+1.3,yy+1.3),fill=MUTED)
        for r_ in range(1,rows):                # e as linhas
            sy=y+r_*ch-(ch-NS*0.86-FS.size)/2
            for xx in range(int(x),int(x+w),7): td.ellipse((xx-1.3,sy-1.3,xx+1.3,sy+1.3),fill=MUTED)
        for i,(lab,v) in enumerate(NUMS):
            cx=(i%cols)*cw+(10 if i%cols else 0); cy=(i//cols)*ch; v=str(v)
            gd.text((cx,cy),v,font=fN,fill=0); sd.text((cx,cy),v,font=fN,fill=255)
            td.text((x+cx,y+cy+NS*0.86),lab,font=FS,fill=MUTED)
        dots=ImageOps.invert(halftone(g,cell=3,seed=seed,gamma=0.6,k=0.8))
        lay=Image.new('RGBA',g.size,(0,0,0,0)); lay.paste(Image.new('RGBA',g.size,(60,58,54,255)),(2,2),dots); lay.paste(Image.new('RGBA',g.size,PAPER+(255,)),(0,0),dots)
        sx=int(-20+(w+40)*f/NF)                    # scanner varrendo da esquerda pra direita
        band=Image.new('L',g.size,0); ImageDraw.Draw(band).rectangle((max(0,sx-16),0,max(0,sx),h),fill=255)
        from PIL import ImageChops
        lay.paste(PAPER+(255,),(0,0),ImageChops.multiply(solid,band))
        if 0<=sx<w: ImageDraw.Draw(lay).line((sx,0,sx,h),fill=PAPER+(255,),width=2)
        if f in (NF//2,NF//2+1):                      # glitch: fatias deslocadas
            r=random.Random(seed*13+f); out=Image.new('RGBA',lay.size,(0,0,0,0)); yy=0
            while yy<lay.height:
                hh=r.randint(4,18); dx=r.choice([0,0,r.randint(-14,14)]); out.paste(lay.crop((0,yy,lay.width,yy+hh)),(dx,yy)); yy+=hh
            lay=out
        t.alpha_composite(lay,(int(x),int(y)))
    return b
def body_combo(seed,f,F,FS,L,NS,FN,vertical=False,split=0.42):
    act=body_activity(seed,F,FS,L,f); num=body_numbers(seed+3,f,NS,FN)
    def b(t,td,x,y,w,h):
        if vertical:
            ah=h*split; act(t,td,x,y,w,ah); td.text((x,y+ah+10),'~/perfil',font=FN,fill=MUTED); num(t,td,x,y+ah+44,w,h-ah-44)
        else:
            aw=w*split; act(t,td,x,y,aw,h)
            for yy in range(int(y),int(y+h),7): td.point((x+aw+12,yy),fill=MUTED)   # divisória pontilhada
            td.text((x+aw+32,y-2),'~/perfil',font=FN,fill=MUTED); num(t,td,x+aw+32,y+34,w-aw-32,h-34)
    return b
def body_profile(seed,f,NS,FN,FS,vertical=False,split=0.62):
    num=body_numbers(seed,f,NS,FN); gr=body_grade(seed+5,FS)
    def b(t,td,x,y,w,h):
        if vertical:
            nh=h*split; td.text((x,y-2),'~/perfil',font=FN,fill=MUTED); num(t,td,x,y+34,w,nh-34)
            for xx in range(int(x),int(x+w),7): td.point((xx,y+nh+8),fill=MUTED)
            gw=min(w,h-nh-30); gr(t,td,x+(w-gw)/2,y+nh+24,gw,h-nh-24)
        else:
            nw=w*split; td.text((x,y-2),'~/perfil',font=FN,fill=MUTED); num(t,td,x,y+34,nw,h-34)
            for yy in range(int(y),int(y+h),7): td.point((x+nw+14,yy),fill=MUTED)
            gr(t,td,x+nw+32,y,w-nw-32,h)
    return b
def put(im,c,cx,cy,rot):
    c=c.rotate(rot,expand=True,resample=Image.BICUBIC); im.paste(c,(int(cx-c.width/2),int(cy-c.height/2)),c)
# ------------------------------------------------------------------ montagem
def save_gif(frames,path,dur=150,colors=24):
    sys.path.insert(0,HERE); from papelao import boil; frames=boil(frames)   # borda rasgada fervendo de leve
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
    q[0].save(path,save_all=True,append_images=q[1:],duration=dur,loop=0,optimize=False,disposal=2,transparency=ti)
NF=12; cols=5; rows=(len(items)+cols-1)//cols; n=len(items)
# desktop: adesivos centralizados em cima; embaixo 3 cartões (atividade | perfil | nota)
W=880; CW,CH,SC=140,150,0.74; TY=6; PY=TY+rows*CH+8; CHh=318; H=PY+CHh+30
F,FS=VT(24),VT(19)
fr=[]
for s_ in range(NF):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); tiles(im,s_%6,(W-cols*CW)/2,TY,cols,CW,CH,SC)
    X=(W-(284+540+16))/2
    put(im,card(284,CHh,701,n+1,'ATIVIDADE',body_activity(s_*7+1,F,FS,52,s_)),X+142,PY+CHh/2+12,1.2)
    put(im,card(540,CHh,702,n+2,'PERFIL · NOTA',body_profile(s_*5+3,s_,60,VT(19),FS)),X+284+16+270,PY+CHh/2+12,-0.8)
    fr.append(im)
save_gif(fr,os.path.join(OUTDIR,'stack.gif'))
# celular: adesivos; atividade largura toda; perfil e nota lado a lado
W=600; CW,CH,SC=116,128,0.66; PY=TY+rows*CH+10; AH=440; BH=640; H=PY+AH+BH+44
F,FS=VT(32),VT(25)
fr=[]
for s_ in range(NF):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); tiles(im,s_%6,(W-cols*CW)/2,TY,cols,CW,CH,SC)
    put(im,card(548,AH,711,n+1,'ATIVIDADE',body_activity(s_*7+1,F,FS,78,s_)),W/2,PY+AH/2+12,0.8)
    put(im,card(548,BH,712,n+2,'PERFIL · NOTA',body_profile(s_*5+3,s_,84,VT(25),FS,vertical=True,split=0.52)),W/2,PY+AH+BH/2+28,-0.8)
    fr.append(im)
save_gif(fr,os.path.join(OUTDIR,'stack_m.gif'))
print(level,round(rank*100,1),commits,prs,issues,reviews,D['stars'],D['followers'],D['contrib_to'],[i[1] for i in items])
