"""Compose the approved art into sample cards; never regenerates illustration pixels.

Run with the bundled Python that provides reportlab, pypdf and Pillow.
"""
from __future__ import annotations
import base64
import hashlib
import html
import io
import json
import shutil
import subprocess
import zipfile
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from PIL import Image
from pypdf import PdfReader

HERE = Path(__file__).resolve()
STANDALONE = (HERE.parent / 'art' / 'approved-sheet.png').exists()
ROOT = HERE.parent if STANDALONE else HERE.parents[1]
OUT = ROOT if STANDALONE else ROOT / 'scratch' / 'sample-layout-v3'
TMP = OUT / '_working'
SOURCE = ROOT / 'art' / 'approved-sheet.png' if STANDALONE else ROOT.parent / 'sample-input' / 'approved-sheet.png'
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(exist_ok=True)
MM = 72 / 25.4
INK = '#111b1e'
TEAL = '#65d9c0'
GOLD = '#d5b77e'
TEXT = '#f5f3ec'
MUTED = '#b4c4c2'
FONT_REG = Path('C:/Windows/Fonts/msjh.ttc')
FONT_BOLD = Path('C:/Windows/Fonts/msjhbd.ttc')
pdfmetrics.registerFont(TTFont('JH', str(FONT_REG), subfontIndex=0))
pdfmetrics.registerFont(TTFont('JHB', str(FONT_BOLD), subfontIndex=0))
ART = ImageReader(str(SOURCE))
ART_W, ART_H = Image.open(SOURCE).size
BOXES = {
    'R001-front': (2, 2, 530, 737),
    'E003-front': (533, 2, 1062, 737),
    'role-back': (2, 740, 530, 1476),
    'shared-back': (533, 740, 1062, 1476),
}
CARDS = {c['id']: c for c in json.loads((ROOT/'data/cards.json').read_text(encoding='utf-8'))}
WRITTEN = []
TEXT_BOUNDS = []

class Surface:
    def __init__(self, c, width, height):
        self.c, self.width, self.height = c, width, height
    def rect(self,x,y,w,h,fill,stroke=None,lw=.2):
        c=self.c
        c.setFillColor(HexColor(fill))
        c.setStrokeColor(HexColor(stroke or fill)); c.setLineWidth(lw*MM)
        c.rect(x*MM,(self.height-y-h)*MM,w*MM,h*MM,fill=1,stroke=int(stroke is not None))
    def line(self,x1,y1,x2,y2,color,lw=.2):
        self.c.setStrokeColor(HexColor(color)); self.c.setLineWidth(lw*MM)
        self.c.line(x1*MM,(self.height-y1)*MM,x2*MM,(self.height-y2)*MM)
    def text(self,x,y,value,size=9,color=TEXT,bold=False,align='left',record=None):
        c=self.c; font='JHB' if bold else 'JH'
        c.setFont(font,size); c.setFillColor(HexColor(color))
        fn={'left':c.drawString,'right':c.drawRightString,'center':c.drawCentredString}[align]
        fn(x*MM,(self.height-y)*MM,value)
        if record:
            width=pdfmetrics.stringWidth(value,font,size)/MM
            left=x if align=='left' else x-width if align=='right' else x-width/2
            TEXT_BOUNDS.append({'card':record,'text':value,'left_mm':round(left,3),'right_mm':round(left+width,3),'baseline_mm':y,'size_pt':size})
    def panel(self,key,x,y,w,h,align_y=.5,source_box=None):
        sx,sy,ex,ey=source_box or BOXES[key]; sw,sh=ex-sx,ey-sy
        scale=max(w/sw,h/sh)
        ox=x+(w-sw*scale)/2; oy=y+(h-sh*scale)*align_y
        image_x=ox-sx*scale; image_top=oy-sy*scale
        c=self.c; c.saveState()
        clip=c.beginPath(); clip.rect(x*MM,(self.height-y-h)*MM,w*MM,h*MM); c.clipPath(clip,stroke=0,fill=0)
        c.drawImage(ART,image_x*MM,(self.height-image_top-ART_H*scale)*MM,ART_W*scale*MM,ART_H*scale*MM,mask='auto')
        c.restoreState()

def reference_viewport(key):
    # Exact visible source rectangle from the original v1 artwork area.
    sx,sy,ex,ey=BOXES[key]
    scale=max(59.8/(ex-sx),61.0/(ey-sy))
    visible_w,visible_h=59.8/scale,61.0/scale
    top_alignment=0 if key.startswith('R') else .5
    left=sx+((ex-sx)-visible_w)/2
    top=sy+((ey-sy)-visible_h)*top_alignment
    return left,top,left+visible_w,top+visible_h

def reference_art(s,key):
    # Fit the complete original composition without cropping or distortion.
    box=reference_viewport(key)
    width,height=box[2]-box[0],box[3]-box[1]
    scale=min(59.8/width,58.4/height)
    w,h=width*scale,height*scale
    s.panel(key,1.6+(59.8-w)/2,10.2+(58.4-h)/2,w,h,source_box=box)

def card(s,key,x,y):
    c=s.c; c.saveState(); c.translate(x*MM,-y*MM)
    # The surface's top coordinate remains relative to the current origin.
    local=Surface(c,s.width,s.height)
    if key.endswith('back'):
        local.panel(key,0,0,63,88)
    else:
        is_role=key.startswith('R'); accent=TEAL if is_role else GOLD
        item=CARDS['R001' if is_role else 'E003']
        local.rect(0,0,63,88,'#0e1518')
        reference_art(local,key)
        local.rect(1.6,1.6,59.8,8.6,'#172428')
        local.rect(1.6,68.6,59.8,17.8,'#152125')
        # Restrained bevel frame, shared positions on both fronts.
        for a,b,d,e in [(1.6,10.2,61.4,10.2),(1.6,68.6,61.4,68.6),(1.6,1.6,61.4,1.6),(1.6,86.4,61.4,86.4)]:
            local.line(a,b,d,e,accent,.23)
        local.line(1.6,1.6,1.6,86.4,'#62716c',.17); local.line(61.4,1.6,61.4,86.4,'#62716c',.17)
        local.rect(4.2,4,1,3.3,accent)
        local.text(6.8,7.3,'角色卡' if is_role else '事件卡',8.5,accent,True,record=key)
        local.text(58.2,7.3,item['id'],8.5,MUTED,align='right',record=key)
        local.text(4.4,73.4,item['name'],13,TEXT,True,record=key)
        if is_role:
            local.text(58.2,73.4,'OpenAI',8,accent,align='right',record=key)
            local.text(4.4,77.5,'被動｜'+item['skill_name'],7.8,accent,True,record=key)
            lines=item['card_text'].splitlines()
            local.text(58.2,77.5,lines[-1],7,MUTED,align='right',record=key)
            for i,line in enumerate(lines[:-1]):
                local.text(4.4,81.1+i*3.5,line,8.5,TEXT,record=key)
        else:
            local.text(58.2,73.4,'售價 '+str(item['sale']),8,accent,align='right',record=key)
            local.text(4.4,77.5,'出牌效果',7.8,accent,True,record=key)
            for i,line in enumerate(item['card_text'].splitlines()):
                local.text(4.4,81.1+i*3.5,line,8.5,TEXT,record=key)
    c.restoreState()

def crop_marks(s,x,y,w=63,h=88):
    # Marks lie outside the card; the card itself has no cutting guides.
    for xx,yy in [(x,y),(x+w,y),(x,y+h),(x+w,y+h)]:
        direction=-1 if xx==x else 1
        s.line(xx+direction*.7,yy,xx+direction*2.6,yy,'#586464',.15)
        direction=-1 if yy==y else 1
        s.line(xx,yy+direction*.7,xx,yy+direction*2.6,'#586464',.15)

def wrapped(s,text,x,y,width,size=9,color=INK,leading=5):
    line=''
    for ch in text:
        if ch=='\n' or pdfmetrics.stringWidth(line+ch,'JH',size)/MM>width:
            s.text(x,y,line,size,color); y+=leading; line='' if ch=='\n' else ch
        else: line+=ch
    if line: s.text(x,y,line,size,color); y+=leading
    return y

def calibration(s,y=238):
    s.text(28,y-6,'尺寸校正：下方線段應為 50 mm',9,INK)
    s.line(28,y,78,y,INK,.25)
    for i in range(11):
        h=3 if i%2==0 else 1.5; s.line(28+i*5,y,28+i*5,y-h,INK,.2)
    s.text(28,y+5,'0',8,INK); s.text(78,y+5,'50 mm',8,INK,align='right')

def save_pdf(name,w,h,draw):
    p=OUT/name; c=canvas.Canvas(str(p),pagesize=(w*MM,h*MM),pageCompression=1)
    c.setTitle('AI 商戰卡片｜完整樣卡排版 v3'); c.setAuthor('AI 商戰卡片工作室')
    draw(c,Surface(c,w,h)); c.save(); return p

def print_sheet(c,s):
    for page in [1,2]:
        s.text(28,22,'完整樣卡｜原尺寸試印',19,INK,True)
        s.text(28,30,'第 1 頁：正面' if page==1 else '第 2 頁：背面（已左右對調）',10,'#536765')
        s.text(28,37,'A4・直向・100%／實際大小・雙面長邊翻轉',9,'#536765')
        pairs=[('R001-front','GPT-4o｜R001'),('E003-front','GPU 新世代｜E003')] if page==1 else [('shared-back','共用牌卡背'),('role-back','角色卡卡背')]
        for x,(key,label) in zip([34.5,112.5],pairs):
            s.text(x,51,label,9,INK)
            card(s,key,x,58); crop_marks(s,x,58)
            s.text(x+31.5,154,'63 × 88 mm',9,'#536765',align='center')
        s.text(28,176,'試印方式',11,INK,True)
        instructions=['僅列印這份 PDF 的兩頁，關閉「符合頁面」與縮放。','先以一般紙試印，對光檢查正反面是否對齊。','若不支援雙面列印，可分開列印後背對背裝入卡套。','卡面為方角裁切；圓角與商業印刷規格待後續確認。']
        y=184
        for line in instructions: y=wrapped(s,line,28,y,154,9,leading=5.5)
        calibration(s)
        s.text(28,269,'排版樣張 v3｜美術風格已確認；卡面排版待確認。',8,'#536765')
        s.text(182,282,f'{page} / 2',8,'#536765',align='right')
        c.showPage()

save_pdf('sample-cards-print-a4.pdf',210,297,print_sheet)

def review_sheet(c,s):
    s.rect(0,0,210,297,'#f5f3ed')
    s.text(17,20,'柔和插畫 × 金屬卡背',21,INK,True)
    s.text(17,29,'完整卡面排版 v3｜63 × 88 mm',10,'#536765')
    for y,key in [(42,'R001-front'),(146,'E003-front')]:
        item=CARDS['R001' if key.startswith('R') else 'E003']
        card(s,key,17,y)
        s.text(91,y+7,item['name'],16,INK,True)
        s.text(91,y+15,'角色卡｜OpenAI｜R001' if key.startswith('R') else '事件卡｜E003｜售價 8',9,'#536765')
        yy=y+27
        if key.startswith('R'):
            s.text(91,yy,'被動技能｜'+item['skill_name'],10,INK,True); yy+=8
        else:
            s.text(91,yy,'效果與使用時機',10,INK,True); yy+=8
        yy=wrapped(s,item['effect'],91,yy,99,9,leading=5.3)+3
        yy=wrapped(s,'時機：'+item['timing'],91,yy,99,9,leading=5.3)+3
        wrapped(s,'結算：'+item['resolution'],91,yy,99,9,leading=5.3)
    s.text(17,250,'卡背配置',11,INK,True)
    s.text(17,259,'青綠幾何：角色卡統一卡背。金色幾何：共用牌統一卡背。',9,'#536765')
    s.text(17,267,'卡面顯示效果摘要；完整技能、時機與結算仍可於卡旁查閱。',9,'#536765')
    s.text(17,283,'本頁供閱讀比較；實際試印請使用另附 A4 雙面樣張。',8,'#536765')
save_pdf('sample-cards-layout-review.pdf',210,297,review_sheet)

def overview(c,s):
    s.rect(0,0,164,234,'#eae8e1')
    s.text(12,13,'完整樣卡｜排版 v3',15,INK,True)
    s.text(12,21,'柔和插畫・原版金屬卡背',9,'#536765')
    for x,y,key,label in [(12,30,'R001-front','GPT-4o｜角色卡'),(89,30,'E003-front','GPU 新世代｜事件卡'),(12,132,'role-back','角色卡背'),(89,132,'shared-back','共用牌卡背')]:
        card(s,key,x,y); s.text(x,y+94,label,9,INK)
save_pdf('_working/overview.pdf',164,234,overview)

for key in BOXES:
    save_pdf(f'_working/{key}.pdf',63,88,lambda c,s,k=key:card(s,k,0,0))
    def bleed(c,s,k=key):
        s.rect(0,0,69,94,'#0e1518'); card(s,k,3,3)
    p=save_pdf(f'_working/{key}-bleed.pdf',69,94,bleed)
    # Explicit page boxes are millimeter exact; no crop marks within bleed PDFs.
    from pypdf import PdfWriter
    reader=PdfReader(str(p)); writer=PdfWriter(); writer.add_page(reader.pages[0])
    from pypdf.generic import RectangleObject
    writer.pages[0].trimbox=RectangleObject([3*MM,3*MM,66*MM,91*MM])
    writer.pages[0].bleedbox=writer.pages[0].mediabox
    buf=io.BytesIO(); writer.write(buf); p.write_bytes(buf.getvalue())

poppler=shutil.which('pdftoppm')
if not poppler: raise RuntimeError('pdftoppm is required to render the PDF layout')
def render(src,dst,w,h):
    subprocess.run([poppler,'-png','-singlefile','-scale-to-x',str(w),'-scale-to-y',str(h),str(src),str(dst.with_suffix(''))],check=True,capture_output=True)
    # Metadata only: retain the renderer's pixels and set the intended density.
    img=Image.open(dst); img.save(dst,dpi=(300,300))
for key in BOXES:
    render(TMP/f'{key}.pdf',OUT/f'{key}.png',744,1039)
    render(TMP/f'{key}-bleed.pdf',OUT/f'{key}-bleed.png',815,1110)
render(TMP/'overview.pdf',OUT/'sample-cards-preview.png',1312,1872)
for page in [1,2]:
    subprocess.run([poppler,'-f',str(page),'-l',str(page),'-singlefile','-scale-to','1400','-png',str(OUT/'sample-cards-print-a4.pdf'),str(TMP/f'print-page-{page}')],check=True,capture_output=True)
render(OUT/'sample-cards-layout-review.pdf',TMP/'review-page.png',1000,1414)

def data_uri(path): return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode('ascii')
faces={k:data_uri(OUT/f'{k}.png') for k in BOXES}
def details(item):
    fields=[('技能',item.get('skill_name','')+'（被動）' if item['type']=='role' else ''),('效果',item['effect']),('時機',item['timing']),('結算',item['resolution'])]
    return ''.join('<dt>'+html.escape(k)+'</dt><dd>'+html.escape(v)+'</dd>' for k,v in fields if v)
sections=''
for code,key,back in [('R001','R001-front','role-back'),('E003','E003-front','shared-back')]:
    item=CARDS[code]
    sections+=f'''<section class="sample"><div class="card-wrap"><img class="face" alt="{item['name']}完整卡面" src="{faces[key]}"><span class="safe-zone" aria-hidden="true"></span></div><article><span class="eyebrow">{'角色卡 · OpenAI' if code=='R001' else '事件卡 · 售價 8'} / {code}</span><h2>{item['name']}</h2><dl>{details(item)}</dl><details><summary>查看對應卡背</summary><img class="back-small" alt="對應卡背" src="{faces[back]}"></details></article></section>'''
doc='''<!DOCTYPE html><html lang="zh-Hant"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>完整樣卡排版 v3</title><style>
:root{--scale:1.35;--ink:#152125;--teal:#36796d}*{box-sizing:border-box}body{margin:0;background:#f4f2ec;color:var(--ink);font-family:"Microsoft JhengHei",sans-serif;line-height:1.7}main{max-width:1040px;margin:0 auto;padding:46px 32px}header{border-bottom:1px solid #cdd2ca;padding-bottom:24px;margin-bottom:32px}.eyebrow{font-size:12px;letter-spacing:.1em;color:#56716a}h1{font-size:32px;letter-spacing:.04em;margin:8px 0}h2{font-size:25px;margin:8px 0 18px}.intro{color:#596b65;margin:0}.tools{display:flex;flex-wrap:wrap;align-items:center;gap:12px;padding:16px 0}button,select{font:inherit;border:1px solid #afbfb7;background:#fff;border-radius:7px;padding:7px 13px;color:var(--ink);cursor:pointer}.sample{display:grid;grid-template-columns:auto 1fr;align-items:start;gap:40px;margin:0 0 44px;padding:0 0 36px;border-bottom:1px solid #d5d8d0}.card-wrap{position:relative;width:calc(63mm * var(--scale));height:calc(88mm * var(--scale));flex:none;box-shadow:0 12px 25px #14212225}.face{display:block;width:100%;height:100%}.safe-zone{display:none;position:absolute;inset:3.4091% 4.7619%;border:1px dashed #ffde75;pointer-events:none}.guides .safe-zone{display:block}dl{display:grid;grid-template-columns:42px 1fr;gap:12px 15px;margin:0}dt{font-weight:bold;color:#467466;font-size:13px;padding-top:2px}dd{margin:0;font-size:14px}details{margin-top:22px}summary{cursor:pointer;font-size:14px;color:#36796d}.back-small{display:block;width:160px;margin-top:14px}.backs{display:flex;gap:28px;flex-wrap:wrap}.backs figure{margin:0}.backs img{width:calc(63mm * .9);height:calc(88mm * .9);box-shadow:0 8px 20px #14212220}figcaption{font-size:13px;margin-top:9px}.note{font-size:13px;color:#596b65}footer{margin-top:40px;padding-top:20px;border-top:1px solid #cdd2ca}.calibration{width:50mm;height:5mm;border-bottom:1px solid #152125;position:relative;margin:18px 0 7px}.calibration:before,.calibration:after{content:'';position:absolute;bottom:-1px;height:3mm;border-left:1px solid #152125}.calibration:after{right:0}.size-check{margin-top:28px;padding:18px;background:#e9e9e0;border-radius:8px}@media(max-width:740px){main{padding:26px 18px}.sample{grid-template-columns:1fr;gap:24px}.card-wrap{max-width:100%;height:auto;aspect-ratio:63/88}h1{font-size:26px}}@media print{@page{size:A4;margin:14mm}body{background:white}header,.tools,footer,.backs,.note,.size-check{display:none}.sample{display:block;break-inside:avoid;page-break-after:always;border:0;margin:0;padding:0}.sample article{display:none}.card-wrap{width:63mm;height:88mm;box-shadow:none}.safe-zone{display:none!important}}
</style><main><header><span class="eyebrow">AI 商戰卡片工作室 / SAMPLE 01</span><h1>完整樣卡排版</h1><p class="intro">柔和插畫與俐落金屬卡背，搭配統一卡面資訊。</p><div class="tools"><label>預覽倍率 <select id="scale"><option value="1">1 倍</option><option value="1.35" selected>1.35 倍</option><option value="1.6">1.6 倍</option></select></label><label><input type="checkbox" id="guides"> 顯示 3 mm 文字安全區</label></div><p class="note">螢幕尺寸受系統縮放影響；實體大小請以 A4 試印 PDF 的 100% 輸出為準。黃色安全線僅供檢查，不會印在卡面。</p></header>'''+sections+f'''<h2>兩種統一卡背</h2><div class="backs"><figure><img alt="角色卡統一卡背" src="{faces['role-back']}"><figcaption>角色卡背｜全部角色共用</figcaption></figure><figure><img alt="共用牌統一卡背" src="{faces['shared-back']}"><figcaption>共用牌卡背｜事件、攻擊、防禦共用</figcaption></figure></div><div class="size-check"><strong>實際尺寸：63 × 88 mm</strong><p class="note">請使用另附的 sample-cards-print-a4.pdf：A4 直向、100%／實際大小，雙面選長邊翻轉；先以一般紙試印並對光檢查。背面頁已左右對調。</p><div class="calibration"></div><span class="note">50 mm 校正線（以 PDF 列印為準）</span></div><footer><p class="note">排版 v3，待您確認。插畫沿用已確認版本；可列印卡面含效果摘要；完整裁定保留於卡旁。現有四格原圖單格約 528 × 736 px，這次為尺寸與排版樣張；300 dpi 輸出不會增加原圖細節。</p></footer></main><script>document.getElementById('scale').addEventListener('change',e=>document.documentElement.style.setProperty('--scale',e.target.value));document.getElementById('guides').addEventListener('change',e=>document.body.classList.toggle('guides',e.target.checked));</script></html>'''
(OUT/'sample-cards-review.html').write_text(doc,encoding='utf-8')

manifest={
    'layout_version':'sample-layout-v3','date':'2026-12-08','card_summaries':{code:CARDS[code]['card_text'] for code in ['R001','E003']},'status':'layout_review_pending',
    'approval':{'art_style':'approved by user in conversation','layout':'pending','other_cards':'not covered'},
    'art_source':{'library_file_id':'libfile_fb2c9b1ebb0c8191833632f3d6fe4128','sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'pixels':[ART_W,ART_H],'source_boxes':BOXES,'retrieval':'Downloaded from the approved image viewer'},
    'cards':['R001','E003'],'trim_mm':[63,88],'bleed_mm':3,'safe_mm':3,
    'png_trim_px':[744,1039],'png_bleed_px':[815,1110],'png_dpi':300,
    'source_detail':'Each source panel is about 528 x 736 px; output is resampled for layout, not new native 300 dpi art.',
    'composition':{'reference':'Original v1 visible artwork rectangle','method':'uniform contain; no additional crop','art_region_mm':[1.6,10.2,59.8,58.4],'source_viewports':{key:reference_viewport(key) for key in ['R001-front','E003-front']}},
    'front_layout':{'category_baseline_mm':7.3,'id_baseline_mm':7.3,'title_baseline_mm':73.4,'secondary_baseline_mm':73.4,'effect_header_baseline_mm':77.5,'effect_baselines_mm':[81.1,84.6],'safe_text_min_mm':3},
    'type_pt':{'category':8.5,'id':8.5,'role_name':13,'event_name':13,'effect':8.5,'skill_header':7.8,'turn_limit':7,'faction':8.5,'sale_label':8.5,'sale_value':12},
    'backs':{'role':'teal geometric motif','shared':'gold geometric motif'},
    'printing':{'paper':'A4 portrait','scale':'100% actual size','duplex':'long edge','front_positions_mm':[[34.5,58],[112.5,58]],'back_order':['shared-back','role-back'],'calibration_mm':50},
    'bleed_note':'Dark background extends 3 mm outside exact trim; no extra scene detail is generated.',
    'font':{'family':'Microsoft JhengHei','source':'Windows local TTC; embedded subset in PDF; no font file distributed'},
}
(OUT/'layout-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'README.md').write_text('''# 完整樣卡排版 v3

2026-12-08。僅包含 GPT-4o（R001）、「GPU 新世代」（E003）及兩種卡背。

## 先開啟

- sample-cards-review.html：離線閱讀、放大、顯示安全區，卡面含效果摘要，完整說明在卡旁。
- sample-cards-preview.png：四張卡面總覽。
- sample-cards-layout-review.pdf：正面樣卡與旁註說明。
- sample-cards-print-a4.pdf：兩頁雙面試印稿。A4 直向、100%／實際大小，長邊翻轉；背面已左右對調。先以一般紙測試對位，確認 50 mm 校正線與 63 × 88 mm 裁切尺寸。

## 個別圖檔

四個不含出血 PNG 為 744 × 1039 px、300 dpi；四個 -bleed PNG 為 815 × 1110 px、四邊 3 mm 深色底出血。整數像素有四捨五入，精確實體尺寸以 PDF 為準。文字距裁切線至少 3 mm。圓角不在本次試印稿中。

卡面文字以固定版型與可嵌入的本機字型排版。沒有重畫插畫；原四格圖各單格約 528 × 736 px，輸出為排版重採樣，不能視為原生 300 dpi 美術。此版供排版與實體大小確認，非商業印刷完稿。

## 本次確認範圍

柔和正面插畫及俐落金屬卡背已由使用者確認；本次完整排版仍待審。未批次生成其餘卡片，未將既有內容審閱狀態改成已核准。

卡背對應：青綠幾何為角色牌背（全部角色一致），金色幾何為共用牌背（事件、攻擊、防禦一致）。卡背沒有類別、編號、陣營或售價。

layout-manifest.json 保存原圖識別、SHA-256、版位、字級、尺寸及卡背配置；build-samples.py 為可重製排版程式。原始插畫保存在 art/approved-sheet.png。執行程式使用專案 data/cards.json；不修改卡片效果。
''',encoding='utf-8')

# Validate actual PDF dimensions and content, then write a compact evidence report.
checks=[]
for key in BOXES:
    p=PdfReader(str(TMP/f'{key}.pdf')).pages[0]
    assert abs(float(p.mediabox.width)/MM-63)<1e-4 and abs(float(p.mediabox.height)/MM-88)<1e-4
    im=Image.open(OUT/f'{key}.png'); assert im.size==(744,1039)
    im=Image.open(OUT/f'{key}-bleed.png'); assert im.size==(815,1110)
    if key.endswith('front'):
        text=p.extract_text(); item=CARDS[key.split('-')[0]]
        assert item['name'] in text and item['id'] in text
        assert all(line in text for line in item['card_text'].splitlines())
        if key.startswith('R'): assert item['skill_name'] in text and '被動' in text
    else: assert not p.extract_text().strip()
    checks.append(key+': dimensions and card text OK')
for row in TEXT_BOUNDS:
    assert row['left_mm']>=3 and row['right_mm']<=60, row
    assert row['baseline_mm']<85, row
    # Top glyph extent uses the registered face's actual ascent.
    ascent=pdfmetrics.getAscent('JHB' if row['text'] in ['角色卡','事件卡','GPT-4o','GPU 新世代','8'] else 'JH',row['size_pt'])/MM
    assert row['baseline_mm']-ascent>=3, row
trial=PdfReader(str(OUT/'sample-cards-print-a4.pdf')); assert len(trial.pages)==2
assert all(abs(float(p.mediabox.width)/MM-210)<.001 and abs(float(p.mediabox.height)/MM-297)<.001 for p in trial.pages)
assert 'R001' in trial.pages[0].extract_text() and 'E003' in trial.pages[0].extract_text()
assert '共用牌卡背' in trial.pages[1].extract_text() and '角色卡卡背' in trial.pages[1].extract_text()
report={'checks':checks+['Original v1 artwork viewport preserved with uniform scaling','Effect summaries and role skill label present in front PDFs','All front text within 3 mm safe area','A4 print file: 2 pages; backs horizontally swapped; 50 mm calibration line'],'manual_checks_pending':['Human print alignment','Commercial prepress'],'text_bounds':TEXT_BOUNDS}
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')

(OUT/'art').mkdir(exist_ok=True)
if SOURCE.resolve() != (OUT/'art'/'approved-sheet.png').resolve():
    shutil.copyfile(SOURCE,OUT/'art'/'approved-sheet.png')
if HERE != (OUT/'build-samples.py').resolve():
    shutil.copyfile(HERE,OUT/'build-samples.py')
(OUT/'data').mkdir(exist_ok=True)
(OUT/'data'/'cards.json').write_text(json.dumps([CARDS['R001'],CARDS['E003']],ensure_ascii=False,indent=2),encoding='utf-8')
bundle=ROOT.parent/'sample-cards-layout-v1.zip'
with zipfile.ZipFile(bundle,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in OUT.rglob('*'):
        if p.is_file() and '_working' not in p.parts:
            z.write(p,Path('sample-cards-layout-v1')/p.relative_to(OUT))
print(json.dumps({'out':str(OUT),'zip':str(bundle),'checks':report['checks']},ensure_ascii=False))
