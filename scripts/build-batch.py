"""Render the first authorized production batch and generate the full work list."""
from pathlib import Path
import base64
import hashlib
import json
import subprocess
import shutil
import io
import html
import argparse

from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(); parser.add_argument('--batch',required=True); parser.add_argument('--cards',nargs='+'); args=parser.parse_args()
BATCH=args.batch
OUT=ROOT/'scratch'/BATCH
TMP=OUT/'_working'
TMP.mkdir(parents=True,exist_ok=True)
CARDS={c['id']:c for c in json.loads((ROOT/'data/cards.json').read_text(encoding='utf-8'))}
PROJECT=json.loads((ROOT/'data/project.json').read_text(encoding='utf-8'))
PLAN=json.loads((ROOT/'data/production.json').read_text(encoding='utf-8'))
IDS=next(b['cards'] for b in PLAN['batches'] if b['id']==BATCH)
RENDER_IDS=set(args.cards or IDS)
assert RENDER_IDS.issubset(IDS), 'Selected cards must belong to this batch'
SOURCE=OUT/'art/illustrations-atlas.png'
if not SOURCE.exists(): SOURCE=OUT/'art/roles-atlas.png'
source_buffer=io.BytesIO(); Image.open(SOURCE).convert('RGB').save(source_buffer,format='JPEG',quality=96,subsampling=0); source_buffer.seek(0)
ART=ImageReader(source_buffer)
AW,AH=Image.open(SOURCE).size
ROWS=2 if len(IDS)>2 else 1
BOXES={code:((i%2)*AW/2,(i//2)*AH/ROWS,(i%2+1)*AW/2,(i//2+1)*AH/ROWS) for i,code in enumerate(IDS)}
MM=72/25.4
pdfmetrics.registerFont(TTFont('JH','C:/Windows/Fonts/msjh.ttc',subfontIndex=0))
pdfmetrics.registerFont(TTFont('JHB','C:/Windows/Fonts/msjhbd.ttc',subfontIndex=0))
TEXT='#f5f3ec'; MUTED='#b4c4c2'; INK='#152125'
BOUNDS=[]; LAYOUTS={}

def width(value,size,font='JH'): return pdfmetrics.stringWidth(value,font,size)/MM

def wrap(value,limit=53.8,size=8.5):
    out=[]
    for paragraph in value.splitlines():
        line=''
        for char in paragraph:
            if line and width(line+char,size)>limit:
                out.append(line.rstrip()); line=char.lstrip()
            else: line+=char
        if line: out.append(line.rstrip())
    return out

class CardSurface:
    def __init__(self,c,code): self.c,self.code=c,code
    def rect(self,x,y,w,h,color):
        self.c.setFillColor(HexColor(color)); self.c.rect(x*MM,(88-y-h)*MM,w*MM,h*MM,fill=1,stroke=0)
    def line(self,x,y,xx,yy,color,lw=.2):
        self.c.setStrokeColor(HexColor(color)); self.c.setLineWidth(lw*MM); self.c.line(x*MM,(88-y)*MM,xx*MM,(88-yy)*MM)
    def text(self,x,y,value,size=8.5,color=TEXT,bold=False,right=False):
        font='JHB' if bold else 'JH'; self.c.setFont(font,size); self.c.setFillColor(HexColor(color))
        fn=self.c.drawRightString if right else self.c.drawString
        fn(x*MM,(88-y)*MM,value)
        left=x-width(value,size,font) if right else x
        BOUNDS.append({'card':self.code,'text':value,'font':font,'size_pt':size,'left_mm':left,'right_mm':left+width(value,size,font),'top_mm':y-pdfmetrics.getAscent(font,size)/MM,'bottom_mm':y-pdfmetrics.getDescent(font,size)/MM,'baseline_mm':y})
    def art(self,art_h):
        sx,sy,ex,ey=BOXES[self.code]
        scale=min(59.8/(ex-sx),art_h/(ey-sy))
        w,h=(ex-sx)*scale,(ey-sy)*scale
        x,y=1.6+(59.8-w)/2,10.2+(art_h-h)/2
        self.c.saveState(); p=self.c.beginPath(); p.rect(x*MM,(88-y-h)*MM,w*MM,h*MM); self.c.clipPath(p,stroke=0,fill=0)
        self.c.drawImage(ART,(x-sx*scale)*MM,(88-y+sy*scale-AH*scale)*MM,AW*scale*MM,AH*scale*MM,mask='auto')
        self.c.restoreState()
        return {'source_box':BOXES[self.code],'fit':'contain, uniform scale, full panel retained','art_mm':[x,y,w,h]}

def card(c,code,x=0,y=0,page_h=88):
    item=CARDS[code]; is_role=item['type']=='role'
    accent=PROJECT['palette'][item['faction']] if is_role else {'event':'#d5b77e','attack':'#ed9996','defense':'#91b8f7'}[item['type']]
    labels={'role':'角色卡','event':'事件卡','attack':'攻擊卡','defense':'防禦卡'}
    has_body=bool(item.get('card_body'))
    assert has_body, (code, 'Every card must show its effect summary')
    lines=wrap(item['card_body']) if has_body else []
    extra=max(0,len(lines)-2)*3.2
    art_h=58.4-extra if has_body else 61.0
    footer=68.6-extra if has_body else 71.2
    assert len(lines)<=4 and art_h>=51.9,(code,lines)
    c.saveState(); c.translate(x*MM,(page_h-y-88)*MM)
    s=CardSurface(c,code)
    s.rect(0,0,63,88,'#0e1518'); s.rect(1.6,1.6,59.8,8.6,'#172428')
    art=s.art(art_h); s.rect(1.6,footer,59.8,86.4-footer,'#152125')
    for yy in [1.6,10.2,footer,86.4]: s.line(1.6,yy,61.4,yy,accent,.23)
    for xx in [1.6,61.4]: s.line(xx,1.6,xx,86.4,'#62716c',.17)
    s.rect(4.2,4,1,3.3,accent); s.text(6.8,7.3,labels[item['type']],8.5,accent,True); s.text(58.2,7.3,code,8.5,MUTED,right=True)
    if has_body:
        title_size=13
        secondary=item['faction'] if is_role else '售價 '+str(item['sale'])
        while width(item['name'],title_size,'JHB')+width(secondary,8)+3>53.8: title_size-=.25
        assert title_size>=10
        s.text(4.4,73.4-extra,item['name'],title_size,TEXT,True)
        s.text(58.2,73.4-extra,secondary,8,accent,right=True)
        label=('主動' if item['skill_type']=='active' else '被動')+'｜'+item['skill_name'] if is_role else ('回應效果' if item['type']=='defense' else '出牌效果')
        limit=item['card_limit'] if is_role else ''; limit_size=7
        while width(label,7.8,'JHB')+width(limit,limit_size)+1>53.8: limit_size-=.2
        assert limit_size>=6.6
        s.text(4.4,77.5-extra,label,7.8,accent,True)
        if limit: s.text(58.2,77.5-extra,limit,limit_size,MUTED,right=True)
        for i,line in enumerate(lines): s.text(4.4,81.0-extra+i*3.2,line,8.5)
    else:
        title_size=14
        while width(item['name'],title_size,'JHB')>53.8: title_size-=.25
        s.text(4.4,78.5,item['name'],title_size,TEXT,True)
        s.text(4.4,83.3,'售價',8.5,MUTED)
        s.text(58.2,83.3,str(item['sale']),12,accent,True,right=True)
        limit_size=None
    c.restoreState()
    LAYOUTS[code]={'name_size_pt':title_size,'body_size_pt':8.5 if has_body else None,'limit_size_pt':limit_size,'body_lines':lines,**art}

def text(c,x,y,value,size=10,bold=False,color=INK,page_h=297):
    c.setFillColor(HexColor(color)); c.setFont('JHB' if bold else 'JH',size); c.drawString(x*MM,(page_h-y)*MM,value)

def save_pdf(path,w,h,draw):
    c=canvas.Canvas(str(path),pagesize=(w*MM,h*MM),pageCompression=1)
    c.setTitle('AI 商戰｜卡片批次預覽'); c.setAuthor('AI 商戰卡片工作室'); draw(c); c.save()

def crop(c,x,y,page_h=297):
    c.setStrokeColor(HexColor('#586464')); c.setLineWidth(.15*MM)
    for xx,yy in [(x,y),(x+63,y),(x,y+88),(x+63,y+88)]:
        dx=-1 if xx==x else 1; dy=-1 if yy==y else 1
        c.line((xx+dx*.7)*MM,(page_h-yy)*MM,(xx+dx*2.6)*MM,(page_h-yy)*MM)
        c.line(xx*MM,(page_h-yy-dy*.7)*MM,xx*MM,(page_h-yy-dy*2.6)*MM)

POSITIONS=[(34.5,38),(112.5,38),(34.5,143),(112.5,143)]
BACKS={key:ImageReader(str(ROOT/f'scratch/sample-layout-v3/{key}-back.png')) for key in ['role','shared']}
def print_sheet(c):
    for side in [0,1]:
        text(c,28,19,'卡片批次預覽｜原尺寸試印',17,True)
        text(c,28,27,'A4 直向・100%／實際大小・長邊翻轉',9,color='#536765')
        for slot,(x,y) in enumerate(POSITIONS[:len(IDS)]):
            code=IDS[slot if side==0 else slot^1]
            text(c,x,y-3,(code+' '+CARDS[code]['name']) if side==0 else ('角色統一卡背' if CARDS[code]['type']=='role' else '共用牌統一卡背'),8)
            if side==0: card(c,code,x,y,297)
            else: c.drawImage(BACKS['role' if CARDS[code]['type']=='role' else 'shared'],x*MM,(297-y-88)*MM,63*MM,88*MM)
            crop(c,x,y)
        text(c,28,247,'裁切 63 × 88 mm；先以一般紙試印並檢查正反面對位。',9)
        text(c,28,254,'新插畫與摘要待審；保留已確認的樣卡版型。',9,color='#536765')
        c.setStrokeColor(HexColor(INK)); c.setLineWidth(.25*MM); c.line(28*MM,(297-270)*MM,78*MM,(297-270)*MM)
        text(c,28,277,'50 mm 校正線',8); text(c,175,282,f'{side+1} / 2',8)
        c.showPage()

save_pdf(OUT/f'{BATCH}-print-a4.pdf',210,297,print_sheet)
OVERVIEW_H=130 if len(IDS)<=2 else 232
def overview(c):
    c.setFillColor(HexColor('#eae8e1')); c.rect(0,0,164*MM,OVERVIEW_H*MM,fill=1,stroke=0)
    text(c,12,14,'卡片批次預覽｜沿用 v3 版型',14,True,page_h=OVERVIEW_H)
    text(c,12,22,'完整人物構圖・卡面效果摘要',9,color='#536765',page_h=OVERVIEW_H)
    for code,(x,y) in zip(IDS,[(12,30),(89,30),(12,132),(89,132)]):
        card(c,code,x,y,OVERVIEW_H); text(c,x,y+94,code+' '+CARDS[code]['name'],8,page_h=OVERVIEW_H)
save_pdf(TMP/'overview.pdf',164,OVERVIEW_H,overview)

poppler=shutil.which('pdftoppm'); assert poppler
def render(src,dst,w,h):
    subprocess.run([poppler,'-png','-singlefile','-scale-to-x',str(w),'-scale-to-y',str(h),str(src),str(dst.with_suffix(''))],capture_output=True,check=True)
    im=Image.open(dst); im.save(dst,dpi=(300,300))
for code in IDS:
    save_pdf(TMP/f'{code}.pdf',63,88,lambda c,code=code:card(c,code))
    if code in RENDER_IDS: render(TMP/f'{code}.pdf',OUT/f'{code}-front.png',744,1039)
    def bleed(c,code=code):
        c.setFillColor(HexColor('#0e1518')); c.rect(0,0,69*MM,94*MM,fill=1,stroke=0)
        card(c,code,3,3,94)
    path=TMP/f'{code}-bleed.pdf'; save_pdf(path,69,94,bleed)
    reader=PdfReader(str(path)); writer=PdfWriter(); writer.add_page(reader.pages[0]); writer.pages[0].trimbox=RectangleObject([3*MM,3*MM,66*MM,91*MM]); writer.pages[0].bleedbox=writer.pages[0].mediabox
    buf=io.BytesIO(); writer.write(buf); path.write_bytes(buf.getvalue())
    if code in RENDER_IDS: render(path,OUT/f'{code}-front-bleed.png',815,1110)
render(TMP/'overview.pdf',OUT/f'{BATCH}-preview.png',1312,1040 if len(IDS)<=2 else 1856)
subprocess.run([poppler,'-png','-f','1','-l','1','-singlefile','-scale-to','1400',str(OUT/f'{BATCH}-print-a4.pdf'),str(TMP/'print-page-1')],capture_output=True,check=True)

def uri(p):
    b=io.BytesIO(); Image.open(p).convert('RGB').save(b,format='JPEG',quality=94,subsampling=0)
    return 'data:image/jpeg;base64,'+base64.b64encode(b.getvalue()).decode('ascii')
sections=[]
for code in IDS:
    item=CARDS[code]
    fields=([('技能',item['skill_name']+'（'+('主動' if item['skill_type']=='active' else '被動')+'）')] if item['type']=='role' else [('類別',{'event':'事件卡','attack':'攻擊卡','defense':'防禦卡'}[item['type']])])+[('效果',item['effect']),('時機',item['timing']),('成本',str(item['cost'])+' 點資金；付款後至少留 1 點' if item['cost'] else '無'),('結算',item['resolution'])]
    sections.append('<section><img alt="'+html.escape(item['name']+'卡片')+'" src="'+uri(OUT/f'{code}-front.png')+'"><article><small>'+code+' · '+(item['faction'] or '共用牌')+'</small><h2>'+html.escape(item['name'])+'</h2>'+''.join('<h3>'+k+'</h3><p>'+html.escape(v)+'</p>' for k,v in fields)+'</article></section>')
doc='''<!doctype html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>卡片批次預覽</title><style>*{box-sizing:border-box}body{margin:0;background:#f4f2ec;color:#152125;font:16px/1.7 "Microsoft JhengHei",sans-serif}main{max-width:1050px;margin:auto;padding:36px}h1{font-size:30px}small{color:#536765}section{display:grid;grid-template-columns:310px 1fr;gap:40px;padding:32px 0;border-top:1px solid #ccd3cc}section>img{width:100%;height:auto;box-shadow:0 10px 25px #14212220}h2{margin:8px 0 20px}h3{font-size:13px;margin:15px 0 4px;color:#36796d}p{margin:0}a{color:#36796d}@media(max-width:700px){main{padding:24px}section{grid-template-columns:1fr}section>img{max-width:350px;margin:auto}}@media print{section{break-inside:avoid;page-break-after:always}section>img{width:63mm;box-shadow:none}article{display:none}}</style><main><h1>卡片批次預覽</h1><p>沿用已確認的版型，保留完整新插畫並加入效果摘要。新插畫與摘要待審；完整說明在卡片旁。</p>'''+''.join(sections)+'''<p>實際尺寸試印請使用同資料夾的 batch-01-print-a4.pdf，選 100%／實際大小。</p></main></html>'''
doc=doc.replace('batch-01-print-a4.pdf',BATCH+'-print-a4.pdf')
(OUT/f'{BATCH}-review.html').write_text(doc,encoding='utf-8')

# Validate actual PDF content and measured text extents, including descenders.
for code in IDS:
    page=PdfReader(str(TMP/f'{code}.pdf')).pages[0]
    assert abs(float(page.mediabox.width)/MM-63)<.001 and abs(float(page.mediabox.height)/MM-88)<.001
    txt=page.extract_text(); item=CARDS[code]
    assert item['name'] in txt
    if item['type']=='role': assert item['skill_name'] in txt and item['card_limit'] in txt
    else: assert str(item['sale']) in txt
    assert all(line in txt for line in LAYOUTS[code]['body_lines'])
    assert Image.open(OUT/f'{code}-front.png').size==(744,1039)
    assert Image.open(OUT/f'{code}-front-bleed.png').size==(815,1110)
for row in BOUNDS:
    assert row['left_mm']>=3 and row['right_mm']<=60,row
    assert row['top_mm']>=3 and row['bottom_mm']<=85,row
    # Check separate strings sharing a row never collide.
for code in IDS:
    for baseline in {r['baseline_mm'] for r in BOUNDS if r['card']==code}:
        candidates=[r for r in BOUNDS if r['card']==code and abs(r['baseline_mm']-baseline)<.001]
        rows=list({(r['text'],r['left_mm'],r['right_mm']):r for r in candidates}.values())
        rows.sort(key=lambda r:r['left_mm'])
        for a,b in zip(rows,rows[1:]): assert a['right_mm']+.5<b['left_mm'],[a,b]
assert len(PdfReader(str(OUT/f'{BATCH}-print-a4.pdf')).pages)==2
manifest={'version':PROJECT['version'],'batch':BATCH,'cards':IDS,'status':'art_and_summary_review_pending','trim_mm':[63,88],'bleed_mm':3,'safe_mm':3,'source':{'file':'art/'+SOURCE.name,'pixels':[AW,AH],'sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'prompt':'art/prompt.txt','tool':'image_gen.imagegen'},'layouts':LAYOUTS,'checks':['Fronts and bleed PNG sizes correct','Exact 63 x 88 mm PDF pages','Complete source panel fitted without cropping or distortion','All PDF text including descenders within 3 mm safe area','Card name, secondary label, skill and limit do not overlap','Two-page A4 front/back trial print'],'pending':['User review of new illustrations and summaries','Human playtest','Physical printer alignment']}
(OUT/'layout-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(OUT/'validation.json').write_text(json.dumps({'checks':manifest['checks'],'text_bounds':BOUNDS},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(OUT/'README.md').write_text(('# 卡片批次預覽\n\n包含此批次清單中的卡片。直接開啟 batch-01-review.html；原尺寸試印使用 batch-01-print-a4.pdf。裁切 63 × 88 mm；PNG 裁切 744 × 1039、含出血 815 × 1110 px。完整新插畫等比例置入，沒有追加裁切。新圖及摘要待審。\n\nart/ 保存原始插畫與生成提示詞；layout-manifest.json 記錄來源雜湊、完整來源範圍與實際排版字級；validation.json 為尺寸及文字安全區檢查。PNG 重採樣輸出不等於新增原生美術細節。\n').replace('batch-01',BATCH),encoding='utf-8')

print(json.dumps({'batch':BATCH,'cards':IDS,'checks':manifest['checks'],'out':str(OUT)},ensure_ascii=False))
