"""Typeset an exact Traditional Chinese teaching graphic; generated art is decorative only."""
from pathlib import Path
import json,hashlib,subprocess,shutil
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from pypdf import PdfReader
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'data/intro-card.json').read_text(encoding='utf-8'))
OUT=ROOT/'output/intro-card-v1';OUT.mkdir(parents=True,exist_ok=True)
ART=ROOT/DATA['art_source'];MM=72/25.4
pdfmetrics.registerFont(TTFont('JH','C:/Windows/Fonts/msjh.ttc',subfontIndex=0))
pdfmetrics.registerFont(TTFont('JHB','C:/Windows/Fonts/msjhbd.ttc',subfontIndex=0))
INK='#183A32';MUTED='#5B6D65';PAPER='#F5F1E8';LINE='#DDDCD1';GREEN='#1F5144'
PDF=OUT/'ai-faction-intro-card-a4.pdf'
PNG=OUT/'ai-faction-intro-card-a4.png'
c=canvas.Canvas(str(PDF),pagesize=(210*MM,297*MM),pageCompression=1)
c.setTitle('AI 商戰｜新玩家教學圖卡｜規則 v'+DATA['rules_version']);c.setAuthor('AI 商戰卡片工作室')
BOUNDS=[];BLOCKS=[]
def fill(col):c.setFillColor(HexColor(col))
def rect(x,y,w,h,col,r=0,stroke=None):
 fill(col);c.setStrokeColor(HexColor(stroke or col));c.setLineWidth(.25*MM)
 if r:c.roundRect(x*MM,(297-y-h)*MM,w*MM,h*MM,r*MM,fill=1,stroke=bool(stroke))
 else:c.rect(x*MM,(297-y-h)*MM,w*MM,h*MM,fill=1,stroke=bool(stroke))
def width(s,size,font='JH'):return pdfmetrics.stringWidth(s,font,size)/MM
def text(x,y,s,size=10,color=INK,bold=False,right=False,limit=None):
 font='JHB' if bold else 'JH';w=width(s,size,font)
 assert limit is None or w<=limit,(s,w,limit)
 fill(color);c.setFont(font,size)
 if right:c.drawRightString(x*MM,(297-y)*MM,s)
 else:c.drawString(x*MM,(297-y)*MM,s)
 left=x-w if right else x
 row={'text':s,'left':left,'right':left+w,'top':y-pdfmetrics.getAscent(font,size)/MM,'bottom':y-pdfmetrics.getDescent(font,size)/MM,'size':size}
 assert row['left']>=9.5 and row['right']<=200.5,row
 assert row['top']>=5 and row['bottom']<=295,row
 BOUNDS.append(row)
def wrap(s,size,maxwidth,font='JH'):
 lines=[]
 for p in s.splitlines():
  line=''
  for ch in p:
   if line and width(line+ch,size,font)>maxwidth:lines.append(line);line=ch
   else:line+=ch
  if line:lines.append(line)
 return lines
def paragraph(x,y,s,size,maxwidth,leading=4.8,color=INK,bold=False,bottom=None):
 lines=wrap(s,size,maxwidth,'JHB' if bold else 'JH')
 for i,line in enumerate(lines):text(x,y+i*leading,line,size,color,bold,limit=maxwidth)
 if bottom is not None:assert BOUNDS[-1]['bottom']<=bottom,(s,BOUNDS[-1],bottom)
 BLOCKS.append({'text':s,'lines':lines,'baseline':y,'size':size})
 return len(lines)
def line(x,y,xx,yy,col=LINE,lw=.35):
 c.setStrokeColor(HexColor(col));c.setLineWidth(lw*MM);c.line(x*MM,(297-y)*MM,xx*MM,(297-yy)*MM)
def section(x,y,n,label):
 rect(x,y-4.3,7.2,5.3,GREEN,1.2);text(x+1.3,y-.45,n,7.8,'#FFFFFF',True)
 text(x+10,y,label,13,INK,True)
def circle(x,y,r,col,stroke=False):
 c.setStrokeColor(HexColor(col));fill(col);c.circle(x*MM,(297-y)*MM,r*MM,stroke=stroke,fill=not stroke)
def icon(key,x,y,col):
 c.saveState();c.setStrokeColor(HexColor(col));c.setLineWidth(.5*MM)
 if key in ['draw','play']:
  for dx,dy in ([(0,0),(1.5,-1.5)] if key=='draw' else [(0,0),(1.2,-1.2),(2.4,-2.4)]):
   c.roundRect((x+dx)*MM,(297-y-dy-7)*MM,5*MM,7*MM,.65*MM,fill=0,stroke=1)
  line(x+1.2,y+4,x+3.6,y+4,col,.4)
 elif key=='advance':
  line(x-1,y+5,x+7,y+5,col,.65);line(x+4,y+2,x+7,y+5,col,.65);line(x+4,y+8,x+7,y+5,col,.65)
  circle(x-1,y+5,.9,col)
 else:
  for dx,dy in [(0,2),(5,0)]:
   c.rect((x+dx)*MM,(297-y-dy-7)*MM,3.7*MM,7*MM,fill=0,stroke=1)
   for wy in [2,4]:line(x+dx+1,y+dy+wy,x+dx+2.7,y+dy+wy,col,.35)
 c.restoreState()

rect(0,0,210,297,PAPER)
# Hero image is uniformly placed as a complete panel: no crop, no distortion.
im=Image.open(ART);iw,ih=im.size;scale=min(99/iw,66/ih);aw,ah=iw*scale,ih*scale
c.drawImage(ImageReader(im),111*MM,(297-ah)*MM,aw*MM,ah*MM)
text(11,9,'QUICK START  /  TEAM STRATEGY',7.2,MUTED,True,limit=97)
text(11,25,DATA['title'],31,INK,True,limit=98)
text(11,35,DATA['subtitle'],14.5,INK,True,limit=98)
text(11,43,'4～8 人｜15 分鐘｜同陣營共享勝利',9.3,MUTED,limit=98)
paragraph(11,50,DATA['tagline'],8.8,96,4.5,bottom=55)
fx=11
for label,col in zip(DATA['factions'],['#3D8A79','#B96F54','#8271A2','#AA833C']):
 w=width(label,8.1,'JHB')+5
 rect(fx,56,w,5.4,'#FFFFFF',2.2);circle(fx+2.2,58.7,.65,col);text(fx+3.7,59.85,label,8.1,col,True);fx+=w+2

rect(11,67,188,27,GREEN,3.2)
text(16,73,'01｜勝利目標',8.5,'#B5D5C4',True)
text(16,82,'任一在場成員先到第 10 格，全陣營獲勝。',15.3,'#FFFFFF',True,limit=178)
text(16,89,'只剩一個在場陣營也獲勝；在場玩家全數同時破產則平手。',9.4,'#DCE8DE',limit=178)

section(11,103,'02','開局：選角色，分陣營')
metrics=[('5 張手牌','每人 1 名角色，順時針行動'),('0 格起跑','併購價起始 150'),('100 起始資金','5～7 人局：單人陣營 120')]
for i,(a,b) in enumerate(metrics):
 x=11+i*64;rect(x,108,60,18,'#FFFFFF',2)
 text(x+4,115.8,a,13,INK,True,limit=52);text(x+4,122.4,b,8.6,MUTED,limit=52)
text(11,135,'陣營名額',8.5,MUTED,True)
for i,(n,counts) in enumerate([(4,'1／1／1／1'),(5,'2／1／1／1'),(6,'2／2／1／1'),(7,'2／2／2／1'),(8,'2／2／2／2')]):
 x=42+i*31.4;text(x,132.7,str(n)+' 人',7.9,MUTED,True);text(x,139,counts,9.3,INK,True)
text(11,147,'隨機決定加員陣營、選角順序與先手；全員準備好才開始計時。',9,MUTED,limit=188)

section(11,158,'03','每回合，主要行動四選一')
for i,action in enumerate(DATA['actions']):
 x=11+(i%2)*97;y=164+(i//2)*34
 rect(x,y,91,30,'#FFFFFF',2.8,LINE);rect(x+1.2,y+4,1.2,21,action['color'],.5)
 icon(action['key'],x+7,y+5,action['color'])
 text(x+21,y+10.3,action['title'],14.3,action['color'],True)
 paragraph(x+6,y+18.5,action['body'],9.8,79,4.7,bottom=y+28.5)

rect(11,232,188,18,GREEN,2.3)
text(15,238,'回合開始先刷新技能；主動技能可在主要行動前或後用，至多 1 次。',9.5,'#FFFFFF',limit=180)
text(15,245,'回合末超過 10 張，只賣超額牌並領售價；10 張以下不能主動賣。',9.5,'#FFFFFF',limit=180)

section(11,258,'04','防禦、付款與暫停')
paragraph(11,265,'防禦按指定時機回應，不耗主要行動。\n同一目標對同一牌最多 1 張，目標先自保。\n主動付款至少留 1；效果後資金 0 或以下即破產。',8.8,91,4.6,bottom=275.6)
paragraph(108,265,'暫停：照常刷新，跳過主要行動與主動技能。\n仍可防禦；回合末賣超額牌後移除暫停。\n回合／遊戲結束後，不可補用技能。',8.8,91,4.6,bottom=275.6)
line(11,278,199,278)
text(11,283,'時間到：完成當下結算；合作／交易可繼續協商至雙方決定。',8.6,INK,True,limit=188)
text(11,288,'再比陣營最高位置 → 在場總資金；再同則共同獲勝。不另開新牌／技能或售牌。',8.6,INK,limit=188)
text(11,294,'試玩版 v'+DATA['rules_version']+'｜入門摘要；完整效果及特殊裁定請查規則／卡圖鑑。',7.2,MUTED,limit=188)
c.save()

reader=PdfReader(PDF);assert len(reader.pages)==1
actual=reader.pages[0].extract_text()
for row in BOUNDS:assert row['text'] in actual,row['text']
for token in ['抽牌','前進','出牌','併購','120','150','超額','協商至雙方決定']:
 assert token in actual,token
poppler=shutil.which('pdftoppm');assert poppler
subprocess.run([poppler,'-png','-singlefile','-scale-to-x','2480','-scale-to-y','3508',str(PDF),str(PNG.with_suffix(''))],check=True,capture_output=True)
with Image.open(PNG) as out:out.save(PNG,dpi=(300,300))
with Image.open(PNG) as out:assert out.size==(2480,3508)
manifest={'graphic_version':DATA['graphic_version'],'rules_version':DATA['rules_version'],'date':DATA['date'],'status':'review_pending','page_mm':[210,297],'pixels':[2480,3508],'dpi':300,'art':{'file':DATA['art_source'],'tool':'image_gen.imagegen','sha256':hashlib.sha256(ART.read_bytes()).hexdigest(),'fit':'contain: complete source panel, uniform scale'},'source_hashes':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in DATA['source_files'] if (ROOT/f).exists()},'text_bounds':BOUNDS,'blocks':BLOCKS,'checks':['One A4 page','All teaching text typeset with embedded Chinese TrueType fonts','PDF text extraction exactly matches each placed line','Text stays inside page safety margins','Complete hero panel retained without cropping','2480 x 3508 PNG with 300 dpi metadata'],'limits':['Introduction summary, not a replacement for full rules','User review pending','No claim of game balance or physical printer verification']}
(OUT/'layout-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'pdf':str(PDF),'png':str(PNG),'text_lines':len(BOUNDS),'checks':manifest['checks']},ensure_ascii=False))
