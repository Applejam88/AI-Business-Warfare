"""Build print-ready playtest tools and audit documents from authored records."""
from pathlib import Path
import json, html
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

ROOT=Path(__file__).resolve().parents[1]
audit=json.loads((ROOT/'data/rules-audit.json').read_text(encoding='utf-8'))
VERSION=audit['version']
def write(f,s): (ROOT/f).write_text(s,encoding='utf-8')

setup=[['4','1／1／1／1','全員 100'],['5','2／1／1／1','雙人每人 100；單人 120'],['6','2／2／1／1','雙人每人 100；單人 120'],['7','2／2／2／1','雙人每人 100；單人 120'],['8','2／2／2／2','全員 100']]
turn=[['1｜刷新','刷新自己的技能紀錄。暫停仍刷新，但不解除暫停。'],['2｜檢查暫停','有標記：跳過主要行動及主動技能，直接處理回合末。'],['3｜技能前置','未暫停時，可先用一次主動技能，也可留到主要行動後。'],['4｜主要行動四選一','抽 1 張／免費前進 1 格／出牌行動／嘗試併購。只選一項。'],['5｜技能後置','主動技能尚未用、回合與遊戲仍未結束時才可使用。'],['6｜回合末','超過 10 張，必須賣超額部分並拿售價，留 10 張。暫停標記在此後移除。']]
defenses=[['D001 資金保險','自己','卡片資金損失結算前','擋一筆資金損失；不擋其他效果或成本。可擋 E005。'],['D002 安全防火牆','自己','攻擊結算前','擋該攻擊卡的全部效果；不擋事件／技能／併購。'],['D003 否決併購','自己','併購宣告後、扣款前','併購方不付款、不轉移資產，但主要行動用掉。'],['D004 團隊防線','自己或在場隊友','攻擊結算前','付銀行 5，付款後至少留 1；擋該攻擊全部效果。']]
faqs=[
 ('出牌能連續幾張？','同一次出牌行動可連續不限張，逐張宣告、結算。不能在未結算完的牌中插入主動技能；時間到只完成當下結算。'),
 ('抽到的牌會自己生效嗎？','不會。出牌行動中抽到、交換或挖角取得的合法牌，本次可續用；若主要行動已選抽牌或前進，不能再改為出牌。'),
 ('防禦能疊兩張嗎？','每個目標對同一張牌最多結算一張防禦，目標先決定自保，再問隊友。D001 擋住 A004 的錢，仍須棄牌，不能再補 D002／D004。'),
 ('R004 在防禦前減傷嗎？','先防禦，仍有卡片資金損失才減 5。損失已取消時不消耗減傷；不減少主動支付成本。'),
 ('暫停回合還做什麼？','技能紀錄照樣刷新；主要行動及主動技能跳過。回合末仍賣超額牌，之後移除暫停。仍可依指定窗口防禦，不能私下付錢解除。'),
 ('有錢但完全無牌可抽，能用抽牌卡嗎？','不能。E004／E009／E011 與 R003／R005／R006／R008 至少須有 1 張可抽或查看的牌。可重洗棄牌堆算可用；手牌、處理區或查看中的牌不算。'),
 ('牌不夠指定張數怎麼辦？','有至少 1 張即可宣告；抽／看現有張數，再完成必要選牌、棄牌或放回。R003 仍只選 1 張入手；E011／R006 仍完成棄 1／放回 1。'),
 ('Grok 3 一定再抽 1 張嗎？','不是。公開攻擊卡就直接入手、不再抽；公開非攻擊卡才放到底後抽 1。若可用牌只有一張非攻擊卡，會抽回同一張。'),
 ('合作沒談成，可以改選主要行動嗎？','不能。E006／E007 先出牌進處理區再協商，無論成敗都棄置；失敗不重選行動。只持尚未取得同意的合作／交易牌，仍可選出牌。'),
 ('時間到時還在協商怎麼辦？','允許完成當張 E006／E007 的協商，直到雙方決定；成交才轉移，不成交則不轉移，最後棄置。之後不開新牌、技能或額外售牌。記錄實際超時秒數。'),
 ('降價後可以立刻併購嗎？','不能同回合接著併購。出牌與併購是不同主要行動。宣告併購前，自己資金須足以付目標價格並留下 1，不能先算將取得的目標資金。'),
 ('被併購或破產後還能贏嗎？','只能觀戰，仍依所屬陣營共享結果。被併購者隨直接或間接併購者多層轉隊；破產者固定破產當下陣營，不跟隨轉隊。'),
 ('資金變成 0，可以先售牌自救嗎？','不能。該次效果完成後立即破產，手牌棄置不給錢。售牌只在自己的回合末處理超過 10 張的部分。'),
 ('E005 同時讓多人破產怎麼算？','所有人先決定防禦，再同時計算損失與破產，最後判勝。全數在場玩家同時破產則平手；不能按座位先判某一陣營獲勝。'),
 ('時間到怎麼排名？','只比較仍有在場玩家的陣營：最高單一跑道位置 → 在場玩家資金總和 → 再同則共同獲勝。不是把同陣營的位置相加。到 10 或只剩一陣營優先立即結束。')
]
quick={'version':VERSION,'setup':setup,'turn':turn,'defenses':defenses,'faqs':[{'question':q,'answer':a} for q,a in faqs]}
write('data/quick-reference.json',json.dumps(quick,ensure_ascii=False,indent=2)+'\n')
def mdtable(headers,rows): return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])
doc='# 回合速查與常見問題\n\n版本 '+VERSION+'；供流程試玩使用。卡面摘要配合完整規則閱讀；數值平衡仍待真人試玩。\n\n## 開局\n\n'+mdtable(['人數','陣營名額','起始資金'],setup)+'\n\n每人發 5 張，跑道 0、併購價 150。選角與準備完才啟動 15 分鐘計時；觀戰者跳過。另備資金、0～10 跑道、棋子、價格／暫停標記。\n\n## 每個自己的回合\n\n'+mdtable(['步驟','處理'],turn)+'\n\n## 一張牌的順序\n\n合法性與成本確認 → 進處理區 → 支付成本 → 防禦 → 效果與被動 → 出局及勝負 → 棄牌。合作／交易先進處理區，再協商、合法成交才轉移；無論成敗棄置。\n\n## 防禦速查\n\n'+mdtable(['防禦牌','保護誰','時機','範圍／成本'],defenses)+'\n\n## 常見問題\n\n'
for i,(q,a) in enumerate(faqs,1):doc+=f'### {i}. {q}\n\n{a}\n\n'
write('notes/14-quick-reference.md',doc)

report=f'# 整副牌規則核對報告\n\n版本 {VERSION}；2026-12-08。\n\n已逐卡對照 32 種卡片摘要、完整效果與規則，並依文字逐步推演 {len(audit["cases"])} 個案例。新增的三項邊界裁定已獲使用者確認並同步來源資料與 HTML。目前沒有留待決定的新增規則問題；數值、公平性與遊戲時長仍須真人試玩。\n\n## 方法與範圍\n\n這是文件一致性檢查及人工規則推演，沒有執行完整遊戲引擎、隨機對戰或真人試玩。腳本僅驗證卡片覆蓋、來源雜湊、嵌入資料與文件是否一致，不把預期結果當成實玩成績。卡片 72＋8 的配置與全部卡面圖片不變。\n\n## 本次已確認的三項裁定\n\n'
report+=mdtable(['編號','已確認處理'],[[x['id'],x['decision']] for x in audit['confirmed_decisions']])+'\n\n## 32 種卡面摘要對照\n\n以下逐卡檢查未見與完整效果相反的文字。摘要未列出的通用裁定由完整規則及 FAQ 補充；新增無牌門檻與超時協商屬完整規則澄清，本次不改卡面圖檔。\n\n'
report+=mdtable(['編號／卡名','對照結果'],[[x['id']+' '+x['name'],x['note']] for x in audit['card_reviews']])+'\n\n## 結算案例\n\n'
for c in audit['cases']:
 report+=f'### {c["id"]}｜{c["title"]}\n\n情境：{c["setup"]}\n\n順序：'+ ' → '.join(c['steps'])+f'\n\n預期結果：{c["expected"]}\n\n依據：{c["source"]}。相關卡片：'+ '、'.join(c['cards'])+'。\n\n'
report+='## 還需要實玩回答的問題\n\n- 免費前進是否壓過抽牌、出牌與併購；記錄四種主要行動次數。\n- 100／120 起始資金與 150 併購價，是否讓併購太少；記錄首次併購時間與成功／失敗次數。\n- 5～7 人的單人 +20 補償是否適合；分開比較開局陣營規模與後續轉隊，不能用一局斷言平衡。\n- 不限張出牌、重洗與協商是否造成等待；分別記最長出牌行動、金融風暴及超時協商秒數。\n- R002 持牌門檻、R004 減傷、R007 前進獎勵與 D004 成本是否合適；記錄觸發／使用／售出率。\n- 實體印刷尺寸與正背對位仍需一般紙試印。\n\n## 修改來源與核准範圍\n\n主要修改 data/cards.json 的結算詳情、notes/01-rules.md 與本次新增文件；scripts/build.py 和 html/app.template.html 加入規則核對及回合速查入口。AGENTS.md 記錄後續維護流程。使用者接受的 12 種攻擊／防禦摘要與排版，另記於 data/project.json；不推定全部角色及數值平衡已核准。\n'
write('notes/13-rules-audit.md',report)

play='# 試玩紀錄與平衡觀察\n\n版本 '+VERSION+'。尚未真人試玩，以下是空白工具，沒有生成或代填遊戲結果。\n\n## 建議試玩順序\n\n1. 先以 4 人走完完整流程，重點是能否依速查表自行處理防禦、暫停、併購與結束。\n2. 分別測 5／6／7／8 人，輪換角色及先手；每局保留版本與陣營名額。初次流程試玩可查表，熟悉後才觀察節奏。\n3. 每一組相同設定安排多局。先記錄再提調整，每次只改一項主要數值，使用者確認後才納入正式規則。\n\n## 如何使用\n\n桌邊閱讀 notes/14-quick-reference.md；列印 output/pdf/ai-faction-playtest-kit.pdf。可用 data/playtest-templates/ 的 CSV，Excel 直接開啟。每局另存一組、同局號關聯；空欄維持空白，不填推測值。\n\n計時開始、15 分鐘到點、實際結束分開記錄。當張合作／交易可在到點後繼續協商至雙方決定，不自行增設協商秒數上限。\n\n## 整局\n\n'+mdtable(['局號／版本／日期','人數及名額','先手','計時開始／到點／實際結束','勝方／結束原因'],[['','','','','']])+'\n\n結束原因使用：終點／僅剩一陣營／時間排名／全滅平手；另記實際秒數及超時協商秒數。\n\n## 每位玩家\n\n'+mdtable(['座位／角色／開局陣營','初始資金','完成回合','最終資金／位置','離場原因／時間／直接併購者','最終或固定陣營／技能次數'],[['','','','','',''] for _ in range(8)])+'\n\n另外累計四種主要行動次數與超額售牌收入。被併購者記直接併購者；破產者固定陣營並註記破產，不能混為同一種觀戰狀態。\n\n## 牌與關鍵事件\n\n'+mdtable(['時間／回合','行動／卡片／目標','防禦與成本','資金／手牌／位置變化','結果與規則依據'],[['','','','',''] for _ in range(4)])+'\n\n每卡分別記使用／售出次數；角色列記技能觸發。記首次併購時間、成功／失敗次數、最長出牌行動、金融風暴耗時、查規則次數與爭議編號。\n\n## 爭議與回饋\n\n'+mdtable(['編號／牌','宣告前狀態與實際步驟','分歧說法','當局暫記處理','後續建議／是否核准'],[['','','','',''] for _ in range(3)])+'\n\n- 等待最久發生在哪個環節？是否因協商、混洗、連續出牌或暫停？\n- 玩家是否理解四選一主要行動與額外技能的區別？\n- 哪些卡總被出售，原因是難懂、無目標、太貴或效果不合適？\n- 是否曾出現規則無法回答的情境？保留前置狀態與步驟再交回核對。\n\n## 優先觀察與調整紀錄\n\n免費前進的誘因、150 併購是否可達、單人 +20 補償、長回合與重洗、R002／R004／R007、D004 成本、金融風暴與售牌收入，均先記錄再判斷。不能把單局勝負當成角色強弱證明。\n\n'+mdtable(['版本','調整項目','真實觀察依據','預期影響','是否核准'],[['0.4.0','三項規則邊界澄清','本次使用者明確裁定，尚非試玩數據','降低流程歧義','三項文字裁定已確認'],['','','','','']])+'\n'
write('notes/07-playtest.md',play)

pdfmetrics.registerFont(TTFont('JH','C:/Windows/Fonts/msjh.ttc',subfontIndex=0))
pdfmetrics.registerFont(TTFont('JHB','C:/Windows/Fonts/msjhbd.ttc',subfontIndex=0))
ink=HexColor('#17312f'); accent=HexColor('#2f7266'); muted=HexColor('#586661'); line=HexColor('#c4cfca')
styles={
 'body':ParagraphStyle('body',fontName='JH',fontSize=10.2,leading=15.3,wordWrap='CJK',spaceAfter=6,textColor=ink),
 'small':ParagraphStyle('small',fontName='JH',fontSize=8.8,leading=12.8,wordWrap='CJK',spaceAfter=3,textColor=ink),
 'title':ParagraphStyle('title',fontName='JHB',fontSize=22,leading=29,spaceAfter=11,textColor=ink),
 'h2':ParagraphStyle('h2',fontName='JHB',fontSize=13,leading=18,spaceBefore=9,spaceAfter=6,textColor=accent,keepWithNext=True),
 'q':ParagraphStyle('q',fontName='JHB',fontSize=10.7,leading=15.5,spaceBefore=5,spaceAfter=3,textColor=accent,keepWithNext=True),
}
def para(s,style='body'):return Paragraph(html.escape(str(s)),styles[style])
story=[]
def title(t,sub):story.extend([para(t,'title'),para(sub,'small'),Spacer(1,4*mm)])
def heading(t):story.append(para(t,'h2'))
def body(t):story.append(para(t))
def table(headers,rows,widths,heights=None):
 data=[[para(v,'small') for v in headers]]+[[para(v,'small') for v in r] for r in rows]
 t=Table(data,colWidths=[x*mm for x in widths],rowHeights=heights,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),HexColor('#e7efea')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.7,accent),('GRID',(0,1),(-1,-1),.35,line),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
 story.extend([t,Spacer(1,3*mm)])
def page():story.append(PageBreak())
title('桌邊回合流程','AI 商戰｜試玩工具 '+VERSION+'｜2026-12-08｜01／06')
body('準備：72 張共用牌、8 張角色；每人發 5 張，跑道 0、併購價 150。另備資金、跑道棋子、價格及暫停標記。解說與選角完成後才計時。')
table(['人數','陣營名額','起始資金'],setup,[18,47,109])
heading('每個自己的回合')
table(['步驟','處理'],turn,[38,136])
heading('一張牌，逐步結算')
body('確認合法目標、時機與成本 → 進處理區 → 付款 → 防禦 → 效果與被動 → 出局／勝負 → 棄牌。處理中的牌不混洗、不交換，也不能先洗回抽牌。')
body('到第 10 格或僅剩一陣營立即結束。全員同時破產則平手。時間到只完成當下的一張牌／技能／行動，不開新牌、不補技能、不額外售牌；當張合作／交易仍可協商至雙方決定。')
page()
title('防禦與桌邊問答','先決定防禦，再套用剩餘損失及被動減傷｜02／06')
table(['防禦牌','對象／時機','效果範圍'],[[a,b+'；'+c,d] for a,b,c,d in defenses],[36,48,90])
body('每目標對同一牌最多結算一張防禦；目標先自保，再問隊友。防禦不能被另一張防禦反制。')
for q,a in faqs[:5]:story.extend([para(q,'q'),para(a)])
page()
title('抽牌、協商與勝負','三項邊界已依本次對話確認｜03／06')
for q,a in faqs[5:]:story.extend([para(q,'q'),para(a)])
page()
title('每局與玩家紀錄','空白表｜不預填試玩結果｜04／06')
table(['局號／日期','版本','人數／名額','先手座位'],[['',VERSION,'','']],[54,28,64,28],[24,35])
table(['計時開始','15 分鐘到點','實際結束','實際秒數／超時秒數'],[['','','','']],[42,42,42,48],[24,35])
table(['結束原因','勝方陣營／共同勝方','首次併購時間','查規則次數'],[['','','','']],[48,54,42,30],[24,35])
body('結束原因：終點／僅剩一陣營／時間排名／全滅平手。多層轉隊與破產固定陣營分開記。')
table(['座位／角色／開局陣營','起始資金','完成回合／技能次數','最終資金／位置','離場時間／原因／最終陣營'],[[str(i),'','','',''] for i in range(1,9)],[45,21,31,27,50],[36]+[39]*8)
heading('主要行動另累計')
body('每位玩家：抽牌、免費前進、出牌及併購各幾次；另記超額售牌收入。需更多欄位可用隨附 CSV；未知數值留白，不填推測。')
page()
title('關鍵事件與牌的使用','先記真實過程，再討論調整｜05／06')
table(['局號／版本','成功／失敗併購次數','最長出牌行動秒數','金融風暴秒數'],[['','','','']],[42,49,45,38],[30,37])
heading('關鍵事件')
table(['時間／回合','行動／目標','防禦／成本','資金、手牌與位置變化／結果'],[['','','',''] for _ in range(5)],[29,43,38,64],[28]+[49]*5)
heading('卡片／技能累計')
table(['卡片或角色編號','使用／技能次數','售出次數','未用原因或備註'],[['','','',''] for _ in range(4)],[38,38,28,70],[27]+[29]*4)
body('完整 32 種編號已列於 card-usage.csv。防禦牌另記成功防禦次數；角色列記技能觸發，不計入共用牌出牌張數。')
page()
title('爭議紀錄與試玩回饋','保留前置狀態與順序，才能重現問題｜06／06')
table(['局號／爭議編號','時間／座位／相關牌'],[['','']],[70,104],[24,32])
for label in ['宣告前狀態與實際處理步驟','分歧說法與當局暫記處理','後續建議及是否經使用者核准']:
 heading(label);table(['紀錄'],[['']],[174],[20,63])
heading('每位玩家回饋')
for s in ['等待最久在哪個環節？協商／混洗／連續出牌／暫停？','最常查哪條規則？哪一張卡難懂或總想賣掉？','是否理解四選一主要行動與額外技能？','這局是否有明顯無法參與的時段？請記原因與時間。']:body(s+' ____________________')
heading('下一輪安排')
body('先 4 人確認流程，再測 5／6／7／8 人，輪換先手與角色。單局不直接推論公平性；每次只提一項主要參數調整，確認後再實施。')

out=ROOT/'output/pdf';out.mkdir(parents=True,exist_ok=True)
def footer(c,doc):
 c.setStrokeColor(line);c.line(18*mm,14*mm,192*mm,14*mm)
 c.setFont('JH',8);c.setFillColor(muted);c.drawString(18*mm,9*mm,'AI 商戰｜'+VERSION+'｜試玩記錄留白，尚非平衡驗證')
 c.drawRightString(192*mm,9*mm,str(doc.page))
pdf=SimpleDocTemplate(str(out/'ai-faction-playtest-kit.pdf'),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=19*mm,title='AI 商戰｜回合速查與試玩紀錄 '+VERSION,author='AI 商戰卡片工作室')
pdf.build(story,onFirstPage=footer,onLaterPages=footer)
print('Built audit, quick reference, playtest records and printable PDF.')
