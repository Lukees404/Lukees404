"""Gera um adesivo GIF por rede (assets/contato/<rede>.gif): logo em retícula no papelão de borda grossa
com o link escrito embaixo, e reescreve o bloco entre <!-- contato:inicio --> e <!-- contato:fim --> do README.

Uso: python scripts/contato.py <README.md> <pasta_assets>
Pra editar, mexa só em scripts/contato.json: cada rede tem "rede" (nome no simple-icons, ou "x"), "url" e "texto".
Os adesivos têm largura fixa, então no celular eles só descem pra linha de baixo, sem quebrar."""
import sys, os, io, re, json, html, random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from papelao import *
import cairosvg
from simpleicons.all import icons
README,ASSETS=sys.argv[1],sys.argv[2]
CFG=json.load(open(os.path.join(HERE,'contato.json'),encoding='utf-8'))
XSVG='<svg fill="#000" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M18.901 1.153h3.68l-8.04 9.19L24 22.846h-7.406l-5.8-7.584-6.638 7.584H.474l8.6-9.83L0 1.154h7.594l5.243 6.932ZM17.61 20.644h2.039L6.486 3.24H4.298Z"/></svg>'
IS=64; TW,TH=250,232; NF=6; SHOW="18%"  # os 5 numa linha só, no celular também
def logo(slug):
    if slug=='x': svg=XSVG
    else:
        ic=icons.get(slug); svg=(ic.raw_svg if hasattr(ic,'raw_svg') else ic.svg).replace('<svg ','<svg fill="#000" ',1)
    a=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=IS,output_height=IS))).split()[3]
    g=Image.new('L',(IS+8,IS+8),255); g.paste(0,(4,4),a); return g
def lines(text,F,maxw):
    if F.getlength(text)<=maxw: return [text]
    parts=re.split(r'(?<=[/\-_.])',text); out=['']          # quebra depois de / - _ .
    for p in parts:
        if out[-1] and F.getlength(out[-1]+p)>maxw: out.append(p)
        else: out[-1]+=p
    return out[:2]
F=VT(28)
os.makedirs(os.path.join(ASSETS,'contato'),exist_ok=True)
cells=[]
for i,c in enumerate(CFG['redes']):
    G=logo(c['rede']); base=piece(TW+16,TH+16,520+i,margin=2,amp=9,band=(12,20),fibres=90,bite_dep=(3,7),bites=7)
    rot=random.Random(40+i).choice([-2.5,-1.5,1,2,2.5]); fr=[]
    for f in range(NF):
        t=base.copy(); td=ImageDraw.Draw(t); M=8
        ls=lines(c['texto'],F,TW-80)
        blk=G.height+12+26*len(ls)+8; y0=M+(TH-blk)/2+2               # logo + link centralizados no papelão
        dots_paste(t,G,int(M+(TW-G.width)/2),int(y0),seed=f*10+i+1,cell=4,k=0.62)
        y=y0+G.height+12
        for ln in ls:
            w=F.getlength(ln); x=M+(TW-w)/2; td.text((x,y),ln,font=F,fill=PAPER); y+=26
        td.rectangle((M+(TW-F.getlength(max(ls,key=F.getlength)))/2,y+4,M+(TW+F.getlength(max(ls,key=F.getlength)))/2,y+6),fill=PAPER)  # sublinhado de link
        c2=t.rotate(rot,expand=True,resample=Image.BICUBIC); o=Image.new('RGBA',(c2.width+8,c2.height+8),(0,0,0,0)); o.paste(c2,(4,4),c2); fr.append(o)
    nm=f"{c['rede']}.gif"; save_gif(fr,os.path.join(ASSETS,'contato',nm),dur=150,colors=16)
    cells.append(f'<a href="{html.escape(c["url"])}"><img src="./assets/contato/{nm}" width="{SHOW}" alt="{html.escape(c["rede"])}: {html.escape(c["texto"])}"></a>')
block='<!-- contato:inicio -->\n<p align="center">\n'+'\n'.join(cells)+'\n</p>\n<!-- contato:fim -->'
src=open(README,encoding='utf-8').read()
src=re.sub(r'<!-- contato:inicio -->.*?<!-- contato:fim -->',lambda m:block,src,flags=re.S)
open(README,'w',encoding='utf-8').write(src)
print(len(cells),'redes')
