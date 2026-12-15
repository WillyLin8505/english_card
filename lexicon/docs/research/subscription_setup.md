# 月訂閱上架：方格子＋Patreon（NT$60／月）與牌組發布流程

看板卡 #1644 · 2026-12-08 · Claude · 訂閱制牌組研究
主人 12/8 決定：「方格子跟Patreon 都先幫我用好，用月訂閱，60就好」（問題回報 #1949、#1951 已記錄）。
相關：`deck_subscription.md`（平台比較）、`deck_licensing.md`（授權計畫）。

---

## 0. 現況：還不能馬上開賣

- 中文版牌組（DELF A1–A2，法文→中文）**還沒有內容**：資料庫只有 120 字有中文，GIF 每張 3 MB 還沒壓縮，發布流程也還沒做。
- 建議：**兩個平台的頁面先建好，但先不開放付費**，等第一版（A1 前 100 字＋GIF）做好、主人在 iPad 看過再開。不然第一位訂閱者付了錢卻拿不到東西。
- 下面第 1 節是只有主人能做的事（註冊、身分驗證、銀行帳戶、稅務表單）。這些涉及密碼和個人資料，AI 不能代填。

---

## 1. 主人要自己做的事（約 1 小時）

### 1.1 方格子（約 20 分鐘）
1. 登入或註冊 vocus.cc。
2. 建立沙龍：名稱可用「倉鼠法語卡｜DELF A1–A2 中文單字」（暫定，可改）。簡介貼下面 2.1 的文字。
3. 沙龍後台 → 上傳「個人資料」與「收款方式」驗證。帳戶若不是台北富邦，每次匯款扣 NT$30。
4. 建付費方案：**月訂閱 NT$60**，方案說明貼 2.2。**如果後台顯示 NT$60 低於最低價，告訴我**，我再算替代方案。
5. 先存草稿或設成不公開，等第一版好了再開。

稅：單次匯款達 NT$20,010 時方格子代扣 10%；月收入不到這個數就不會扣。

### 1.2 Patreon（約 30 分鐘）
1. patreon.com 註冊創作者帳號，頁面名稱同上。
2. 建一個會員方案（tier）：**US$2／月**（約 NT$60；Patreon 以美元定價，讀者看到的會換成當地幣別）。說明貼 2.3。
3. Payout 選 PayPal（出金 1%，最低 US$10），PayPal 再提領到台灣的銀行帳戶。
4. 填稅務表單 W-8BEN（非美國個人；台美之間沒有租稅協定，Patreon 只對美國來源的部分預扣，照表單引導填）。
5. 頁面先不要公開（Launch 先不要按）。

費用：US$3 以下的方案適用「小額付款」費率，每筆約 5%＋US$0.10；加上 10% 平台費，每位大約拿到 US$1.5（約 75%）。

### 1.3 Cloudflare R2（放牌組檔案，約 10 分鐘）
1. Cloudflare 後台 → R2 → 啟用（會要求綁卡，前 10 GB 免費、下載不收費）。
2. 建一個 bucket，例如 `decks`。
3. bucket 設定 → Custom Domains → 接一個網域，例如 `decks.willylinai.com`。訂閱者用這個網址下載。
4. 建一組 R2 API 權杖（只給這個 bucket 讀寫），**自己貼進 `lexicon/.env`**：`R2_ACCOUNT_ID`、`R2_ACCESS_KEY_ID`、`R2_SECRET_ACCESS_KEY`、`R2_BUCKET=decks`、`R2_PUBLIC_BASE=https://decks.willylinai.com`。不要在對話裡貼出來。
5. 執行 `python lexicon/tools/deck/release.py check-r2`。三行都打勾，就表示設定好了。

做完任何一項，在看板卡 #1644 或對話裡說一聲就好。

---

## 2. 文案（已寫好，可直接貼）

### 2.1 方格子沙龍簡介
> 給台灣人的法語單字卡，搭配 Anki 使用。
> 每個字都有：中文意思、陰陽性和冠詞、IPA 音標、法語發音（唸兩次）、5 句例句和中文翻譯、動詞變位，常用動作和名詞還有倉鼠 GIF 動畫，一看就記得。
> 範圍依 DELF A1–A2 程度與主題整理，每月更新：新增單字、修正錯誤。更新後重新匯入，**學習進度不會不見**。
> 中文說明、部分翻譯和動畫由 AI 產生並經人工抽查，卡上標有「AI」。
> 本產品為自製備考教材，與 France Éducation international 無關，非官方教材。
> 釋義與詞源取自 Wiktionary／Wiktionnaire 貢獻者，牌組文字內容以 CC BY-SA 4.0 授權釋出。

### 2.2 方格子付費方案說明（NT$60／月）
> 每月一份最新版 Anki 牌組（.apkg）下載連結，含所有已完成的單字、發音和 GIF。
> 每月新增約 100 字，並修正讀者回報的錯誤。
> 第一次使用附匯入教學（電腦版、iPhone／iPad、Android）。
> 隨時可取消；已下載的牌組可繼續使用，只是不會再收到更新。

### 2.3 Patreon 方案（US$2／月，中英雙語）
> **Monthly deck · 每月牌組**
> French vocabulary cards for Anki, explained in Traditional Chinese — IPA, native audio, example sentences, conjugation and animated hamster GIFs. New words every month; re-import keeps your progress.
> 給台灣人的法語 Anki 單字卡，每月更新，重新匯入不會洗掉學習進度。
> AI-assisted (marked "AI" on cards). Not affiliated with France Éducation international.

### 2.4 每月更新貼文範本（之後由發布流程自動填數字）
> 🐹 2027 年 1 月版（v2027.01）
> 本月新增 100 字（主題：飲食、交通），修正 12 處。目前共 300 字、220 個 GIF。
> 下載：（訂閱者限定連結，有效到下個月底）
> 匯入方式：Anki →「匯入」→ 選檔案 →「更新筆記」選「較新時」，**不要勾「匯入學習進度」**。

---

## 3. 牌組發布流程（要，而且要和 App 一樣走看板）

主人問「卡牌上傳是不是也需要一個流程機制」：**需要**。每月發布一次，每一關沒過就停下來，不會把壞掉的版本發給訂閱者。

```
[1 選字]   DELF A1–A2 字表 → 下一批 100 字（依主題）
   ↓
[2 產內容] Qwen：中文短詞義、用法說明、例句中譯（標 AI）
           Tatoeba 例句（標作者）、Piper／Azure 合成語音
           ComfyUI GIF（只做具體動作與名詞）
   ↓
[3 自動品管] 欄位齊全、AI 標記、授權過濾（不明授權的檔排除）
           GIF ≤ 500 KB、judge.py 分數過門檻、中文為台灣用語
   ↓
[4 抽查]   Claude 抽 5%；做一頁預覽（10 張卡＋10 個 GIF）放測試頁
   ↓
[5 打包]   固定 GUID（語言+字+詞性+義項）、固定筆記類型、credits.html、CHANGELOG
   ↓
[6 更新測試] 測試用 Anki：匯入上一版 → 模擬複習 → 匯入新版
           → 檢查排程沒變、新卡有加、媒體都在
   ↓
[7 主人看]  主人在 iPad 匯入預覽版看 10 張（前兩個月必做，之後品管全過就可跳過）
   ↓
[8 上傳]   R2：decks/delf/v2027.01/…apkg、latest.json；產生兩個平台的貼文草稿
   ↓
[9 發文]   主人把草稿貼到方格子和 Patreon（各約 5 分鐘；兩邊都沒有發文 API）
   ↓
[10 記錄]  看板記：版本、字數、GIF 數、檔案大小、測試結果；舊版保留，可退回
```

在看板上的形式：一張**常態卡「每月牌組發布」**（每月 1 日跑，走 1→8，停在「等主人發文」），加上下面第 4 節的一次性開發卡（12/8 已開 #1646–#1649；常態卡等 A–D 做完再開）。

下載權限先用最簡單的做法：訂閱者限定貼文裡放連結，連結每月換新、月底失效。轉傳的人頂多拿到當月版本。之後訂閱者多了，再用 Patreon webhook 寄個人連結。

---

## 4. 要開的開發卡（第 3 節流程的實作）

| 卡 | 內容 | 完成標準 |
|---|---|---|
| A 打包器（#1646） | 把 Anki side session 的打包程式搬進 repo（`lexicon/tools/deck/`），改成中文版筆記類型、穩定 GUID、Credit 欄、credits.html；只收授權明確的素材 | 產出 A1 前 100 字的 .apkg；欄位 100% 有值或標「—」；0 個授權不明檔 |
| B GIF 壓縮與模型（#1647） | GIF 壓到 ≤ 500 KB（320 px、12 fps、64 色），檔名帶雜湊；確認 DreamShaper 8、AnimateDiff-Lightning 授權，不行就換 Wan 2.2；寫 `MODEL_LICENSES.md` | 100 個 GIF 平均 ≤ 500 KB，抽看 10 張畫質可接受 |
| C 更新測試與上傳（#1648，等 A） | 自動「舊版→複習→新版」測試；R2 上傳、latest.json、貼文草稿產生器 | 測試能抓到 GUID 改變；R2 憑證一到就能上傳（沒有憑證先輸出到本機資料夾） |
| D 中文內容（#1649） | Qwen 產中文短詞義（≤ 12 字）、用法說明、例句中譯，台灣用語、標 AI；先 100 字 | 100 字齊全，Claude 抽查 5% 錯誤率 < 5% |

主人 12/8 決定 #1950 乙案：「付費版要放 Wiktionary」。打包器 A 放法文 Wiktionnaire 釋義與詞源，整副文字以 CC BY-SA 4.0 釋出並在牌組說明、Credit 欄標示；D 的中文詞義可參考 Wiktionary 英文釋義翻譯。

---

## 5. 損益（NT$60／月）

| 平台 | 每位每月實拿 | 
|---|---:|
| 方格子 | 約 NT$45（扣金流約 3%、×80%） |
| Patreon（US$2） | 約 NT$46（約 US$1.5） |

固定成本接近 0（R2 免費額度、本機電費每月約 NT$20–50），**第一位訂閱者就打平**。

---

## 6. 一鍵發布（看板卡 #1655，12/8 做好）

主人原話：「上傳的過程也幫我保持順暢沒問題，我卡片要直接push 上去就可以了」

**每月只做一個動作：** 雙擊 `lexicon/tools/deck/發布牌組.bat`，或執行 `python lexicon/tools/deck/release.py --open`。

它會依序做 8 步。哪一步沒過就停下來，說是第幾步、為什麼，並且在問題回報開一張。修好後執行 `release.py --resume`，從失敗的那一步接著做，前面做完的步驟不會重跑。

| 步驟 | 做什麼 | 現況 |
|---|---|---|
| 1 取得牌組檔 | 拿 `lexicon/exports/deck_build/` 最新的 .apkg（打包器是卡 #1646） | 可用：先跑 `python lexicon/tools/deck/build_deck.py --level A1 --limit 100 --sample 50`（見下） |
| 2 檢查牌組 | 數筆記、媒體、GIF。上一版有的 GUID 如果不見了就停：重新匯入後，那些卡的進度會斷掉 | 可用 |
| 3 更新測試 | 舊版→複習→新版，確認進度保留（卡 #1648） | 測試程式還沒寫，先略過並記錄 |
| 4 上傳 R2 | 最多試 3 次，上傳後再核對檔案大小 | 沒有金鑰時，先模擬上傳到本機資料夾 |
| 5 下載連結 | 網址裡有隨機碼，每月換新 | 可用 |
| 6 貼文草稿 | 方格子和 Patreon 各一篇，數字自動填（範本在 `lexicon/tools/deck/templates/`） | 可用 |
| 7 發文 | 開啟兩邊的編輯器，貼文內容已經放在剪貼簿；主人貼上後執行 `release.py posted` | **兩個平台都沒有發文 API，這步要主人按「貼上」和「發布」，約 2 分鐘** |
| 8 下架舊連結 | 保留本月和上月，更早的連結刪掉 | 可用 |

- 紀錄：`lexicon/state/deck_releases/<版本>/`（state.json、release.log、兩篇草稿），總表是 `releases.jsonl`。執行 `release.py status` 可以看最近幾次。
- 先試跑：`release.py --dry-run`。不會上傳也不會發文，紀錄另外放在 `dryrun/`。
- 12/8 拿 v6 牌組試跑（1,000 字、8,718 個媒體檔、160 MB），8 步都過了。**發現：160 MB 超過 AnkiWeb 同步上限 100 MB**，訂閱者只能用電腦匯入。GIF 壓縮是卡 #1647，必要時再把牌組拆成兩個檔。
- 金鑰只從 `lexicon/.env` 讀，畫面和紀錄都不會印出來。
- 為什麼不用 git push 觸發：Mac 同步每隔幾分鐘就會自動 commit 和 push 整個 repo，用 push 觸發會在沒人注意時發出去；160 MB 的牌組也不該放進 git。

### 主人註冊、放好金鑰之後，只要再做 2 步
1. 執行 `python lexicon/tools/deck/release.py check-r2`，確認三行都打勾（R2 設定見第 1.3 節）。
2. 把方格子沙龍和 Patreon 頁的網址告訴我，或自己填進 `lexicon/docs/promo/links.json` 的 `targets`。宣傳落地頁的按鈕就會開始導到這兩頁。

之後每月：雙擊 `發布牌組.bat` → 貼兩篇文 → 執行 `release.py posted`。

## 7. 打包器（看板卡 #1646，12/8 做好）

`python lexicon/tools/deck/build_deck.py [--level A1,A2] [--limit 100] [--sample 50] [--version v2027.01]`
直接讀詞庫 DB（fr/en 與 fr/zh-TW）、法文 Wiktionnaire 網頁（快取在 `lexicon/raw-data/frwiktionnaire_html/`，經 wikimedia_gate 限速）、
卡 #1649 的中文內容 `deck_build/card1649_zh_content.json`（有就優先用，沒有就用 DB 的中文）。輸出到 `lexicon/exports/deck_build/`：
`french_zh.apkg`、`CHANGELOG.md`、`credits.html`（也放進牌組，媒體名 `_credits.html`）、`report.json`（欄位填充率）、`manifest.json`，
`--sample N` 另寫 `sample/french_zh_sampleN.apkg`（同筆記類型、同 GUID）。
- **manifest.json 不要刪**：記每張筆記的內容雜湊、修改時間、note id；內容沒變的筆記下次維持舊修改時間，CHANGELOG 也靠它算新增／修正。
- GUID = sha1("fr", 字, 詞性, 義項序)[:20]（目前每個字＋詞性一張，義項序 1）；筆記類型 id 1796342401646、牌組 id 1796342401647，固定不變。
- 詞性：取 Lexique 3.83 依詞性分開的頻率最高者（pas→副詞、devoir→動詞），Lexique 有誤的寫在 `POS_FIX`。
- 授權：單字與例句發音只收授權欄清楚的檔（CC0／CC BY／CC BY-SA／公有領域／Azure 合成），CC BY 類要有作者或檔案頁；
  例句只收 Tatoeba（有句子編號）；打包最後再核對一次，有授權不明的檔就停（exit 2）。模板在 `lexicon/tools/deck/notetype_zh/`。
