# GPT-4o／GPU 新世代圖片修訂清單

版本 0.3.1。下列路徑以 ai-faction-card-agent 資料夾為起點。

GPT-4o 保留原本的頭型、三個青綠感測模組與胸甲識別，改用完整站姿及暖色背景；GPU 新世代保留機器人操作機櫃的場景與姿勢，改成暖琥珀／奶油色日光。其他 30 張正面與兩種卡背逐檔比對皆未變。

| 檔案 | 類型 | 修改內容 |
|---|---|---|
| scratch/batch-09/art/illustrations-atlas.png | 圖片原稿 | 兩張修訂插畫；左 GPT-4o，右 GPU 新世代。 |
| scratch/batch-09/R001-front.png | 卡面 PNG | GPT-4o 改為完整站姿與暖色背景。 |
| scratch/batch-09/E003-front.png | 卡面 PNG | GPU 新世代保留操作機櫃姿勢，背景改為暖色日光。 |
| scratch/batch-09/R001-front-bleed.png、E003-front-bleed.png | 出血 PNG | 同步修訂卡面，四邊預留 3 mm 出血。 |
| data/cards.json | 卡片來源 | 只更新 R001、E003 的 art 插畫構想；效果、條件與數值不變。 |
| data/production.json | 圖片來源對應 | 將 R001、E003 的 front_path 指向 batch-09 新卡面。 |
| AGENTS.md | 繪圖規範 | 補上暖色背景、角色景別、保留辨識特徵的規範。 |
| notes/05-visual-and-print.md | 美術規格 | 同步色調與人物構圖標準。 |
| data/project.json、notes/checks.json | 版本與審閱 | 更新 0.3.1；此兩張新圖仍待審，不更動其他卡片的審閱意見。 |
| scripts/build-batch.py | 排版程式 | 兩張卡的總覽採短版版面；修正批次試印檔名說明。 |
| scripts/build-deck-print.py | 試印程式 | 版本資訊改讀專案設定；依目前圖片對應重建試印。 |
| html/index.html | 離線審閱頁 | 重新嵌入修正版卡面。 |
| scratch/complete-deck/deck-print-a4.pdf | 80 張牌試印 | 18 頁正背交錯，包含修正版 R001／E003。 |
| scratch/complete-deck/unique-designs-a4.pdf | 32 種卡面核對 | 4 頁核對稿，包含修正版。 |
| README.md、notes/06-review.md、notes/CHANGELOG.md | 紀錄 | 記錄版本、修改原因及實際圖片位置。 |

AGENTS.md 與美術規格用來約束後續製作；真正顯示的圖片是 PNG 原稿與卡面，並由 data/production.json 決定載入哪一張。舊 sample-layout-v3 保留作歷史對照，主 HTML 與完整牌庫 PDF 已改用 batch-09。

## 檢查

- R001、E003 卡面確實換成新像素，不只是修改說明文字。
- 其他 30 張正面與兩種卡背的 PNG 與 0.3.0 逐位元組一致。
- 卡片效果、技能條件、售價與牌數不變。
- 修訂卡面通過尺寸、3 mm 文字安全距、文字無重疊及完整畫面等比例置入檢查。
- 新圖待審；未宣稱完成真人試玩或實體印表機對位。
