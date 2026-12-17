"""Gera um cartão GIF por repositório FIXADO no perfil (assets/projetos/pin_N.gif)
e reescreve o bloco entre <!-- projetos:inicio --> e <!-- projetos:fim --> do README.

Uso: python scripts/projetos.py <usuario> <README.md> <pasta_assets> [perfil.html]
- lê os fixados do perfil público (ordem igual à do perfil);
- tecnologias vêm do package.json do repo (raw.githubusercontent.com);
- imagem: scripts/projetos.json "imagens" (url por repo) > avatar da org dona do repo > ícone da linguagem;
- descrição: a do repo; se estiver vazia, "descricoes" do projetos.json."""
import sys, os, io, re, json, html, random, urllib.request
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from papelao import *
USER,README,ASSETS=sys.argv[1],sys.argv[2],sys.argv[3]
CFG=json.load(open(os.path.join(HERE,'projetos.json'),encoding='utf-8'))
def get(url):
    req=urllib.request.Request(url,headers={'User-Agent':'readme-projetos'})
    with urllib.request.urlopen(req,timeout=30) as r: return r.read()

# ------------------------------------------------------------------ dados
page=open(sys.argv[4],encoding='utf-8').read() if len(sys.argv)>4 else get(f'https://github.com/{USER}').decode('utf-8')
repos=[]
OCT={'stargazers':'star','forks':'repo-forked'}
for li in re.findall(r'<li\b[^>]*>(?:(?!</li>).)*?pinned-item-list-item.*?</li>',page,re.S):   # a classe pode estar no <li> ou numa <div> dentro dele
    m=re.search(r'href="(?:https://github\.com)?/([\w.-]+/[\w.-]+)"[^>]*>\s*<span class="owner',li) or re.search(r'href="(?:https://github\.com)?/([\w.-]+/[\w.-]+)"',li)
    full=m.group(1) if m else None
    if not full:   # repo do próprio usuário aparece sem o "dono/"
        m=re.search(r'<span class="repo">([^<]+)</span>',li); full=f'{USER}/{m.group(1)}' if m else None
    if not full: continue
    desc=re.search(r'pinned-item-desc[^>]*>(.*?)</p>',li,re.S); desc=html.unescape(re.sub('<[^>]+>','',desc.group(1))).strip() if desc else ''
    lang=re.search(r'itemprop="programmingLanguage">([^<]+)<',li)
    num=lambda k: int((re.search(rf'/{k}"[^>]*>.*?</svg>\s*([\d,.k]+)',li,re.S) or re.search(rf'octicon-{OCT[k]}".*?</svg>\s*([\d,.k]+)',li,re.S) or [None,'0'])[1].replace(',','').replace('.','').replace('k','000'))
    repos.append(dict(full=full,desc=desc or CFG.get('descricoes',{}).get(full,''),lang=lang.group(1) if lang else '',
                      stars=num('stargazers'),forks=num('forks')))
repos=repos[:CFG.get('max',6)]
if not repos: sys.exit('nenhum repositório fixado encontrado no perfil (o HTML do GitHub mudou?)')
DEPS={'react':'react','next':'next','vue':'vue','svelte':'svelte','express':'express','@nestjs/core':'nest','@prisma/client':'prisma',
      'prisma':'prisma','pg':'pg','mongoose':'mongo','tailwindcss':'tailwind','vite':'vite','zod':'zod','jsonwebtoken':'jwt',
      'socket.io':'socket.io','recharts':'recharts','vitest':'vitest','jest':'jest','electron':'electron','fastify':'fastify'}
SHORT={'TypeScript':'ts','JavaScript':'js','Python':'py','HTML':'html','CSS':'css'}
for r in repos:
    tags=[SHORT.get(r['lang'],r['lang'].lower())] if r['lang'] else []
    try:
        pk=json.loads(get(f"https://raw.githubusercontent.com/{r['full']}/HEAD/package.json"))
        for d in list(pk.get('dependencies',{}))+list(pk.get('devDependencies',{})):
            t=DEPS.get(d)
            if t and t not in tags: tags.append(t)
    except Exception: pass
    r['tags']=tags[:8]

def picture(r):
    owner=r['full'].split('/')[0]; url=CFG.get('imagens',{}).get(r['full'])
    if not url and owner.lower()!=USER.lower(): url=f'https://avatars.githubusercontent.com/{owner}'
    if url:
        try: return Image.open(io.BytesIO(get(url))).convert('RGBA')
        except Exception: pass
    try:   # ícone da linguagem
        import cairosvg
        from simpleicons.all import icons
        ic=icons.get(r['lang'].lower().replace(' ',''))
        svg=(ic.raw_svg if hasattr(ic,'raw_svg') else ic.svg).replace('<svg ','<svg fill="#000" ',1)
        a=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=150,output_height=150))).split()[3]
        im=Image.new('RGBA',(190,190),(255,255,255,255)); im.paste((0,0,0,255),(20,20),a); return im
    except Exception:
        return Image.open(io.BytesIO(get(f'https://avatars.githubusercontent.com/{USER}'))).convert('RGBA')
def gray(im,S):
    bg=Image.new('RGBA',im.size,(255,255,255,255)); bg.alpha_composite(im); g=bg.convert('L')
    w,h=g.size; s=min(w,h); g=g.crop(((w-s)//2,(h-s)//2,(w-s)//2+s,(h-s)//2+s)).resize((S,S),Image.LANCZOS)
    return ImageOps.autocontrast(g,cutoff=2)

# ------------------------------------------------------------------ cartão
NF=8; CW=600; IMG=150; FT=VT(30); LHT=30
def wrap(text,F,maxw,maxl):
    out=[]; cur=''
    for w in text.split():
        c=(cur+' '+w).strip()
        if cur and F.getlength(c)>maxw: out.append(cur); cur=w
        else: cur=c
    if cur: out.append(cur)
    if len(out)>maxl: out=out[:maxl]; out[-1]=out[-1].rstrip('.,;')+'…'
    return out
def split_name(name,F,maxw):
    if F.getlength(name)<=maxw: return [name]
    k=name.rfind('-',0,len(name)//2+6)
    return [name[:k+1],name[k+1:]] if k>0 else [name]
def tag_lines(tags):
    out=['']; maxw=CW-48
    for t_ in tags:
        c=(out[-1]+'  '+t_).strip()
        if out[-1] and FT.getlength(c)>maxw: out.append(t_)
        else: out[-1]=c
    return out
def card(i,n,r,G,f):
    M=8; t=BASE[i].copy(); td=ImageDraw.Draw(t)
    td.rectangle((M+12,M+12,M+CW-12,M+32),outline=PAPER+(255,),width=1)
    est=f"{r['stars']} estrela{'s' if r['stars']!=1 else ''}"; fk=f"{r['forks']} fork{'s' if r['forks']!=1 else ''}"
    td.text((M+17,M+11),f'PIN {i+1:02d}/{n:02d}  ·  {est}  ·  {fk}',font=VT(22),fill=PAPER); barcode(td,M+CW-17,M+16,M+28,CW*0.4,700+i)
    x,y=M+28,M+48
    dots_paste(t,G,x,y,seed=f*17+i,cell=3,k=0.7,gamma=0.9)              # foto em retícula fervendo
    td.rectangle((x-4,y-4,x+IMG+4,y+IMG+4),outline=OFF+(255,),width=1)
    sy=y+int((IMG+8)*((f+0.5)/NF))-4                                         # scanner descendo
    td.line((x-4,sy,x+IMG+4,sy),fill=ACC,width=2)
    owner,name=r['full'].split('/')
    tx=x+IMG+24; tw=M+CW-24-tx; FN,FS=VT(36),VT(24)
    td.text((tx,y-6),owner+'/',font=FS,fill=MUTED); yy=y+18
    for ln in split_name(name,FN,tw):
        dx=random.Random(f*7+i).randint(-6,6) if f==NF//2 else 0
        if dx: td.text((tx+dx+3,yy),ln,font=FN,fill=OFF)
        td.text((tx+dx,yy),ln,font=FN,fill=PAPER); yy+=32
    yy+=6
    for ln in wrap(r['desc'],FS,tw,3): td.text((tx,yy),ln,font=FS,fill=PAPER); yy+=22
    by=y+IMG+16                                              # stack do repo: largura toda do cartão, quebra linha se precisar
    for xx in range(int(x),int(M+CW-24),7): td.ellipse((xx-1.2,by-1.2,xx+1.2,by+1.2),fill=MUTED)
    for k,ln in enumerate(tag_lines(r['tags'])): td.text((x,by+10+k*LHT),ln,font=FT,fill=PAPER if k==0 else PAPER)

    return t

# celular: cartão em pé (os dois ficam lado a lado mesmo na tela estreita)
PW=330; IMGM=170; FNm,FDm,FTm,FSm=VT(40),VT(29),VT(30),VT(25)
def lines_fit(words,F,maxw):
    out=['']
    for w_ in words:
        c=(out[-1]+'  '+w_).strip()
        if out[-1] and F.getlength(c)>maxw: out.append(w_)
        else: out[-1]=c
    return out
def body_m(t,td,i,n,r,G,f,M=8):
    x=M+24; w=PW-48
    if G is not None:
        gx=int(M+(PW-IMGM)/2); gy=M+48
        dots_paste(t,G,gx,gy,seed=f*17+i,cell=3,k=0.7,gamma=0.9)
        td.rectangle((gx-4,gy-4,gx+IMGM+4,gy+IMGM+4),outline=OFF+(255,),width=1)
        sy=gy+int((IMGM+8)*((f+0.5)/NF))-4; td.line((gx-4,sy,gx+IMGM+4,sy),fill=ACC,width=2)
    y=M+48+IMGM+16
    owner,name=r['full'].split('/')
    td.text((x,y),owner+'/',font=FSm,fill=MUTED); y+=28
    for ln in split_name(name,FNm,w):
        dx=random.Random(f*7+i).randint(-5,5) if f==NF//2 else 0
        if dx: td.text((x+dx+3,y),ln,font=FNm,fill=OFF)
        td.text((x+dx,y),ln,font=FNm,fill=PAPER); y+=36
    y+=6
    for ln in wrap(r['desc'],FDm,w,4): td.text((x,y),ln,font=FDm,fill=PAPER); y+=27
    y+=12
    for xx in range(int(x),int(x+w),7): td.ellipse((xx-1.2,y-1.2,xx+1.2,y+1.2),fill=MUTED)
    y+=10
    for ln in lines_fit(r['tags'],FTm,w): td.text((x,y),ln,font=FTm,fill=PAPER); y+=30
    y+=8
    est=f"{r['stars']} estrela{'s' if r['stars']!=1 else ''}"; fk=f"{r['forks']} fork{'s' if r['forks']!=1 else ''}"
    td.text((x,y),f'{est} · {fk}',font=FSm,fill=MUTED); y+=26
    return y
def card_m(i,n,r,G,f):
    M=8; t=BASE_M[i].copy(); td=ImageDraw.Draw(t)
    td.rectangle((M+12,M+12,M+PW-12,M+32),outline=PAPER+(255,),width=1)
    td.text((M+17,M+11),f'PIN {i+1:02d}/{n:02d}',font=VT(22),fill=PAPER); barcode(td,M+PW-17,M+16,M+28,PW*0.5,700+i)
    body_m(t,td,i,n,r,G,f); return t
scratch=Image.new('RGBA',(PW+16,2000)); PH=max(body_m(scratch,ImageDraw.Draw(scratch),i,len(repos),r,None,0) for i,r in enumerate(repos))+26   # mesma altura pra todos

os.makedirs(os.path.join(ASSETS,'projetos'),exist_ok=True)
CH=48+IMG+16+10+LHT*max(len(tag_lines(r['tags'])) for r in repos)+44   # altura cresce com a stack
BASE=[piece(CW+16,CH+16,900+i,margin=2,amp=8,band=(3,8),fibres=70,bite_dep=(3,9),bites=9) for i in range(len(repos))]
BASE_M=[piece(PW+16,PH+16,950+i,margin=2,amp=8,band=(3,8),fibres=60,bite_dep=(3,8),bites=8) for i in range(len(repos))]
names=[]
for i,r in enumerate(repos):
    G=gray(picture(r),IMG); GM=gray(picture(r),IMGM); fr=[]; frm=[]
    for f in range(NF):
        im=Image.new('RGBA',(CW+40,CH+40),(0,0,0,0)); put(im,card(i,len(repos),r,G,f),(CW+40)/2,(CH+40)/2,(-0.7,0.7)[i%2]); fr.append(im)
        im=Image.new('RGBA',(PW+40,PH+40),(0,0,0,0)); put(im,card_m(i,len(repos),r,GM,f),(PW+40)/2,(PH+40)/2,(-0.8,0.8)[i%2]); frm.append(im)
    nm=f'pin_{i+1}.gif'; save_gif(fr,os.path.join(ASSETS,'projetos',nm),dur=170,colors=24); names.append(nm)
    save_gif(frm,os.path.join(ASSETS,'projetos',f'pin_{i+1}_m.gif'),dur=170,colors=24); names.append(f'pin_{i+1}_m.gif')
for old in os.listdir(os.path.join(ASSETS,'projetos')):
    if old.startswith('pin_') and old not in names: os.remove(os.path.join(ASSETS,'projetos',old))

# ------------------------------------------------------------------ README
# lado a lado sempre (48% cada); no celular entra o cartão em pé
cells=[f'<a href="https://github.com/{r["full"]}"><picture><source media="(max-width: 600px)" srcset="./assets/projetos/pin_{i+1}_m.gif">'
       f'<img src="./assets/projetos/pin_{i+1}.gif" width="48%" alt="{html.escape(r["full"])}: {html.escape(r["desc"])}"></picture></a>'
       for i,r in enumerate(repos)]
block='<!-- projetos:inicio -->\n<p align="center">\n'+'\n'.join(cells)+'\n</p>\n<!-- projetos:fim -->'
src=open(README,encoding='utf-8').read()
src=re.sub(r'<!-- projetos:inicio -->.*?<!-- projetos:fim -->',lambda m:block,src,flags=re.S)
open(README,'w',encoding='utf-8').write(src)
print([(r['full'],r['tags'],r['stars'],r['forks']) for r in repos])
