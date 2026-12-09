"""Build the exact 80-card trial deck with matching mirrored card backs."""
from pathlib import Path
from collections import Counter
import io,json,math,subprocess,shutil
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor
from pypdf import PdfReader

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'scratch/complete-deck'; TMP=OUT/'_working'; TMP.mkdir(parents=True,exist_ok=True)
cards=json.loads((ROOT/'data/cards.json').read_text(encoding='utf-8'))
production=json.loads((ROOT/'data/production.json').read_text(encoding='utf-8'))
paths={p['id']:ROOT/p['front_path'] for p in production['items']}
byid={c['id']:c for c in cards}; MM=72/25.4
pdfmetrics.registerFont(TTFont('JH','C:/Windows/Fonts/msjh.ttc',subfontIndex=0))
pdfmetrics.registerFont(TTFont('JHB','C:/Windows/Fonts/msjhbd.ttc',subfontIndex=0))
def reader(path):
    buf=io.BytesIO(); Image.open(path).convert('RGB').save(buf,format='JPEG',quality=97,subsampling=0,optimize=True); buf.seek(0)
    return ImageReader(buf)
fronts={code:reader(p) for code,p in paths.items()}
backs={key:reader(ROOT/f'scratch/sample-layout-v3/{key}-back.png') for key in ['role','shared']}
positions=[(8+65.5*(i%3),14+90.5*(i//3)) for i in range(9)]

def line(c,x,y,xx,yy): c.line(x*MM,(297-y)*MM,xx*MM,(297-yy)*MM)
def crop(c,x,y):
    c.setStrokeColor(HexColor('#596663')); c.setLineWidth(.12*MM)
    for xx,yy in [(x,y),(x+63,y),(x,y+88),(x+63,y+88)]:
        dx=-1 if xx==x else 1; dy=-1 if yy==y else 1
        line(c,xx+dx*.4,yy,xx+dx*1.4,yy); line(c,xx,yy+dy*.4,xx,yy+dy*1.4)
def label(c,value):
    c.setFont('JH',8); c.setFillColor(HexColor('#152125')); c.drawString(8*MM,(297-7)*MM,value)
    c.setStrokeColor(HexColor('#152125')); c.setLineWidth(.2*MM); line(c,8,292,58,292)
    c.setFont('JH',7); c.drawString(61*MM,(297-293)*MM,'50 mm｜100%／實際大小・長邊翻轉')
def sheet(c,ids,back=False):
    slots=[]
    for i,code in enumerate(ids):
        target=(i//3)*3+2-i%3 if back else i
        x,y=positions[target]; kind='role' if byid[code]['type']=='role' else 'shared'
        c.drawImage(backs[kind] if back else fronts[code],x*MM,(297-y-88)*MM,63*MM,88*MM)
        crop(c,x,y); slots.append({'front_slot':i,'slot':target,'id':code,'back':kind,'xy_mm':[x,y]})
    return slots

shared=[c['id'] for c in cards if c['type']!='role' for _ in range(c['copies'])]
roles=[c['id'] for c in cards if c['type']=='role' for _ in range(c['copies'])]
assert len(shared)==72 and len(roles)==8
groups=[('共用牌',shared),('角色牌',roles)]
manifest=[]; path=OUT/'deck-print-a4.pdf'
c=canvas.Canvas(str(path),pagesize=(210*MM,297*MM),pageCompression=1)
c.setTitle('AI 商戰｜完整 80 張牌雙面試印'); c.setAuthor('AI 商戰卡片工作室')
page=0
for title,ids in groups:
    chunks=[ids[i:i+9] for i in range(0,len(ids),9)]
    for number,chunk in enumerate(chunks,1):
        pair={'group':title,'sheet':number,'ids':chunk}
        for back in [False,True]:
            page+=1; label(c,f'{title} {number}/{len(chunks)}｜'+('背面（已左右對調）' if back else '正面')+f'｜第 {page}/18 頁')
            pair['backs' if back else 'fronts']=sheet(c,chunk,back); c.showPage()
        assert all(row['back']==('role' if byid[row['id']]['type']=='role' else 'shared') for row in pair['backs'])
        assert all(row['slot']==(row['front_slot']//3)*3+2-row['front_slot']%3 for row in pair['backs'])
        manifest.append(pair)
c.save()

order=sorted(cards,key=lambda x:({'role':0,'event':1,'attack':2,'defense':3}[x['type']],x['id']))
proof=OUT/'unique-designs-a4.pdf'; c=canvas.Canvas(str(proof),pagesize=(210*MM,297*MM),pageCompression=1)
c.setTitle('AI 商戰｜32 種卡面核對稿')
for i in range(0,32,9):
    label(c,f'32 種不同正面核對｜第 {i//9+1}/4 頁（此檔不按實際張數重複）')
    sheet(c,[x['id'] for x in order[i:i+9]]); c.showPage()
c.save()

assert Counter(shared+roles)=={card['id']:card['copies'] for card in cards}
assert len(manifest)==9
pdf=PdfReader(str(path)); assert len(pdf.pages)==18
assert len(PdfReader(str(proof)).pages)==4
assert all(abs(float(p.mediabox.width)/MM-210)<.001 and abs(float(p.mediabox.height)/MM-297)<.001 for p in pdf.pages)
report={'version':json.loads((ROOT/'data/project.json').read_text(encoding='utf-8'))['version'],'designs':32,'physical_cards':80,'shared_cards':72,'roles':8,'pages':18,'proof_pages':4,'trim_mm':[63,88],'print_scale':'100% actual size','duplex':'long edge','sheets':manifest,'checks':['Exact copy count for all 32 designs','72 shared + 8 role fronts and matching backs','Back slots mirrored horizontally, including final blank slot','18 A4 pages, front/back interleaved','Every image placed at exactly 63 x 88 mm'],'pending':['Physical print alignment','Human playtest','Review of new illustrations']}
(OUT/'print-manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(OUT/'README.md').write_text('# 完整牌庫試印\n\n- deck-print-a4.pdf：80 張實體牌，18 頁正背交錯；共用牌 72 張、角色 8 張，兩種卡背已正確配對。\n- unique-designs-a4.pdf：32 種不同正面的 4 頁核對稿，不依實體牌張數重複。\n\nA4 直向、100%／實際大小、雙面長邊翻轉，關閉符合頁面。先試印一張並對光檢查；用尺確認 50 mm 校正線與 63 × 88 mm 卡面。PDF 是試印稿，不含商業出血與廠商色彩設定。各批資料夾另有含 3 mm 出血的 PNG。\n',encoding='utf-8')
poppler=shutil.which('pdftoppm'); assert poppler
for number in [1,3,17,18]:
    subprocess.run([poppler,'-png','-f',str(number),'-l',str(number),'-singlefile','-scale-to','1400',str(path),str(TMP/f'deck-page-{number}')],capture_output=True,check=True)
print(json.dumps({'print':str(path),'pages':18,'proof':str(proof),'checks':report['checks']},ensure_ascii=False))
