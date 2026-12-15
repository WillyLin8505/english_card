# 付費牌組授權方案：欄位來源盤點與甲／乙兩案

看板卡 #1640 · 2026-12-08 · Claude · 訂閱制牌組研究（商業／訂閱分類）
接續 `deck_subscription.md`（卡 #1635）。只做盤點和計畫，沒有改資料、沒有發布。
**這不是法律意見**；開賣前若營收變大，花一次律師諮詢（約 NT$3,000–6,000／小時）確認甲案的「事實資料」判斷。

---

## 先講結論

1. 現有法文牌組（「法語常用 1000 字」v5，fr→en）的文字裡，**約 60% 來自 Wiktionary（CC BY-SA）**、約 40% 是 Tatoeba 例句（CC BY，可商用、不必同樣授權）。
2. 真正會「傳染」CC BY-SA 的只有**有創作性的文字**：法文釋義、英文釋義、詞源說明（佔全部文字約 35%）。詞性、陰陽性、變位、音標、詞頻這些是**事實**，著作權不保護，CC 授權也綁不到。
3. 主人要賣的 DELF 中文版（fr→zh-TW）**現在資料庫裡只有 120 個字有中文**，反正要新做；新做時照甲案的規則做，成本主要是 Qwen 的本機運算時間，不花錢。
4. **（12/8 主人選了乙案，見第 5 節）** 原建議甲案：付費版不放 Wiktionary 的釋義和詞源，中文詞義和說明由 Qwen 寫（標 AI），例句用 Tatoeba（標作者）；Wiktionary 豐富版做成免費的「前 100 字試用版」放 AnkiWeb，用 CC BY-SA 釋出。
5. GIF 用到的模型都可以商用（LTX-Video 限年營收 1,000 萬美元以下，我們遠低於）；但 **AnimateDiff-Lightning 和 DreamShaper 8 的條款要再確認一次**，不確定就改用 Apache 2.0 的 Wan 2.2。
6. DELF 是法國教育部轄下 France Éducation international（FEI）的考試名稱：**可以寫「適用 DELF A1–A2 備考」，不能用官方標誌、不能寫「官方」「指定」「保證通過」**。

---

## 1. 盤點：每個欄位從哪裡來

### 1.1 現有法文牌組（v5，1,000 字，17 個欄位）

資料：打包程式 `build_french_deck.py`（Anki side session 的筆記資料夾）、`french_top1000_v5.apkg`（實際解開來數）、資料庫 `field_provenance`。

| 欄位 | 有值的卡 | 文字量（字元） | 來源 | 授權 | 性質 |
|---|---:|---:|---|---|---|
| Rank（排名） | 1000 | 2,893 | wordfreq＋Lexique 3.83 詞頻 | 資料 CC BY-SA 4.0 | 事實（數字） |
| Word | 1000 | 5,979 | 詞表 | — | 事實 |
| Article（冠詞） | 529 | 1,314 | Kaikki `fr_gender` | CC BY-SA | 事實 |
| POS（詞性） | 1000 | 10,463 | Kaikki | CC BY-SA | 事實 |
| IPA | 1000 | 7,645 | Kaikki | CC BY-SA | 事實 |
| Audio（單字發音） | 999 | — | Wikimedia Commons／Lingua Libre 錄音、Azure TTS | 逐檔不同（見 1.3） | 錄音 |
| Meaning（英文短義） | 999 | 18,858 | Kaikki（英文 Wiktionary） | CC BY-SA | **創作性文字** |
| English（英文釋義） | 999 | 76,197 | Kaikki | CC BY-SA | **創作性文字** |
| French（法文釋義） | 985 | 263,599 | 法文 Wiktionnaire 網頁 | CC BY-SA | **創作性文字** |
| Conjugation（變位表） | 150 | 65,255 | Kaikki `forms` | CC BY-SA | 事實 |
| Forms（複數、陰性） | 613 | 15,499 | Kaikki | CC BY-SA | 事實 |
| Examples（例句＋英譯） | 1000 | 814,202 | Tatoeba（9,946 句） | CC BY 2.0 FR | 有創作性，但**不要求同樣授權** |
| Synonyms | 611 | 102,782 | 法文 Wiktionnaire＋Kaikki（每個詞附英文短義） | CC BY-SA | 清單（低創作性）＋短義 |
| Antonyms | 255 | 22,407 | 同上 | CC BY-SA | 同上 |
| Homophones | 296 | 4,301 | Kaikki | CC BY-SA | 事實 |
| Derived（衍生詞） | 919 | 282,297 | 同 Synonyms | CC BY-SA | 清單＋短義 |
| Etymology（詞源） | 991 | 350,912 | 法文 Wiktionnaire（另有英譯標 AI） | CC BY-SA | **創作性文字** |

**比例（以文字量算，共約 204 萬字元）**

| 來源 | 字元 | 比例 |
|---|---:|---:|
| Wiktionary 創作性文字（Meaning、English、French、Etymology） | 約 71 萬 | **35%** |
| Wiktionary 事實與清單（詞性、音標、變位、詞形、同反義、衍生） | 約 51 萬 | 25% |
| Tatoeba 例句與英譯 | 約 81 萬 | 40% |
| AI 產生 | 約 0.1%（同義／衍生詞短義 18 筆標 AI） | ≈0% |
| 自己寫的 | 0 | 0% |

媒體 8,718 個檔（160 MB）：單字發音 999 個、例句音檔 9,946 個引用（其中 Piper 合成 5,520 個，其餘多為 Azure 合成）。

### 1.2 主人要賣的中文版（fr→zh-TW）目前的狀態

資料庫 `field_values` 裡法文詞條：英文母語（en）16,731 字，**中文母語（zh-TW）只有 120 字**。這 120 字的中文欄位來源：

| 欄位 | Kaikki | Tatoeba | Qwen（`ai_translate`，標 AI） | 詞庫內部對照 |
|---|---:|---:|---:|---:|
| 中文詞義 native_definition | — | — | 378 | — |
| 例句 | 127 | 808 | 432 | — |
| 例句中譯 | — | 668 | 612 | — |
| 同義詞（法文） | 192 | — | 764 | — |
| 同義詞中文 | — | — | 888 | 32 |
| 相關詞 | 192 | — | 874 | — |

注意：現在的 Qwen 中文詞義是**拿 Wiktionary 英文釋義去翻譯**（`adapters/ai.py` 的 `native_definition` 把 gloss 原文送給模型）。翻譯整句釋義在法律上算改作，會被 CC BY-SA 綁住；甲案要改成只產生**短的對等詞**（見 2.1）。

### 1.3 發音檔授權（資料庫 `audio_assets`，法文全部）

| 授權 | 檔數 | 付費版能不能用 |
|---|---:|---|
| CC BY-SA（2.0–4.0） | 約 7,300 | ✅ 可以，逐檔標作者；這些檔本身仍是 CC BY-SA，但**不會讓整副牌組變 CC BY-SA**（原檔照放、只轉格式，不算改作） |
| CC BY（2.0–4.0） | 約 3,090 | ✅ 逐檔標作者 |
| CC0／公有領域 | 約 2,160 | ✅ |
| Azure 合成（單字 379、例句 8,975） | 9,354 | ✅ 可商用（微軟條款寫「輸出歸客戶」，此次未能打開官方頁面，**待確認**）；要標「合成語音」 |
| Piper `fr_FR-siwis-medium` 合成 | — | ✅ 訓練資料 SIWIS 為 CC BY 4.0，標出處即可 |
| **授權欄空白（Kaikki 帶進來的）** | **3,611** | ❌ **付費版先排除**，或重抓 Commons 頁面補授權後再用 |

Tatoeba 的**錄音**不一定是 CC BY，有些是「不得商用」；目前法文例句音檔都是 Azure／Piper 合成，沒有用到 Tatoeba 錄音，之後也不要加。

---

## 2. 兩個方案

### 2.1 甲案（建議）：付費版不放 Wiktionary 的創作性文字

**付費版 DELF A1–A2 中文版（約 1,500 字）每個欄位怎麼做**

| 欄位 | 做法 | 量 | 標示 |
|---|---|---:|---|
| 單字、詞性、陰陽性、冠詞、IPA、變位、複數／陰性 | 照用 Kaikki（事實） | 1,500 字 | Credit：「詞形與音標資料：Wiktionary／Kaikki」 |
| 中文詞義 | Qwen 依「法文單字＋詞性＋2 句 Tatoeba 例句」寫**短對等詞**（≤ 12 字，如「快樂的；幸福的」）；英文釋義只當提示、**不翻譯整句** | 約 3,000 個義項 | 每筆標 AI |
| 中文用法說明（取代法文／英文釋義） | Qwen 原創一句白話說明（如「放在名詞後面」「口語常用」） | 約 1,500 句 | 標 AI；Claude 抽查 5% |
| 例句 | Tatoeba 法文句，每字 5 句 | 約 7,500 句 | 銷售頁和 credits.html 列句子編號與作者 |
| 例句中譯 | 先用 Tatoeba 既有中文翻譯（cmn，簡轉繁＋台灣用語），沒有的 Qwen 翻 | 約 7,500 句（估 Qwen 6,000） | Qwen 翻的標 AI |
| 同義／反義／相關詞 | Qwen 從我們詞庫已有的字裡挑 3 個，用 wordfreq 過濾冷僻字 | 約 4,500 個 | 標 AI |
| 詞源 | **不放**（或之後 Qwen 寫一句「來自拉丁文 xx」，標 AI） | — | — |
| 法文釋義、英文釋義 | **不放** | — | — |
| 單字發音 | 只用授權明確的錄音；沒有就 Azure／Piper | 1,500 個 | Credit 欄逐檔：「錄音：作者，授權，Wikimedia Commons」 |
| 例句發音 | Azure／Piper 合成 | 7,500 個 | 「合成語音」 |
| GIF | 自己的 ComfyUI 產出 | 先 300 個具體動作／名詞 | 「動畫由 AI 生成」 |

**要改的程式（交給 CLI 卡，約 3 張）**
- `adapters/ai.py`：新增「短對等詞」模式（不送整句 gloss 給模型，或送了但輸出限 12 字，超過丟棄）。
- 打包程式：新筆記類型「DELF 中文版」（欄位見上，加一個 `Credit` 欄和 `License` 欄），GUID 用 `sha1(fr+lemma+pos+義項序)`。
- 授權過濾：發音只收 license 不為空的檔；例句只收 `source='tatoeba'` 且 `license='CC BY 2.0 FR'`；產生 `credits.html`。

**時間與成本**
- Qwen 本機：約 1.7 萬個短項目（詞義、說明、例句翻譯、相關詞），以每項 0.5–1 秒批次估算 **約 3–5 小時 GPU**，排在夜間跑；電費約 NT$10–20。
- Claude：抽查 5%（約 850 項）＋寫程式，約 3 張卡。
- 日曆時間：**約 1–2 週**（含抽查和主人在 iPad 試用）。

**免費引流版**：同一套欄位加上法文 Wiktionnaire 釋義與詞源，只放前 100 字，整副用 **CC BY-SA 4.0** 發布到 AnkiWeb；說明裡放付費版連結。

### 2.2 乙案：照用 Wiktionary，整副 CC BY-SA

- **要改的東西**：幾乎不用改，只補標示（下面 2.3）和排除授權不明的 3,611 個發音檔。中文欄位一樣要用 Qwen 補（同甲案的量，因為中文版本來就沒有）。
- **成本**：開發約 1 張卡；Qwen 時間同甲案。
- **代價**：買的人可以合法把整副牌組轉傳、甚至轉賣；我們賣的只剩「每月更新的便利」和 GIF。GIF 可以宣告不在 CC BY-SA 範圍（它不是由 Wiktionary 改作來的），但 AI 生成的圖本來就很難主張著作權，實際上擋不住。

### 2.3 授權標示怎麼寫

**牌組說明（甲案付費版）**
> 本牌組由「（主人的品牌名）」製作，供個人學習使用，請勿轉傳。
> 中文詞義、用法說明、部分例句翻譯與 GIF 動畫由 AI 生成，經人工抽查，卡上標有「AI」。
> 例句：Tatoeba（tatoeba.org），CC BY 2.0 FR，作者見 credits.html。
> 發音：Wikimedia Commons／Lingua Libre 錄音（作者與授權見每張卡的 Credit 欄）；其餘為 Azure、Piper 合成語音。
> 詞形與音標資料：Wiktionary（Kaikki.org 整理）。
> 本牌組為 DELF A1–A2 備考用的自製教材，與 France Éducation international 無關，非官方教材。

**牌組說明（乙案，或甲案的免費版）**再加一行：
> 釋義與詞源取自 Wiktionary 與 Wiktionnaire 貢獻者，依 CC BY-SA 4.0 授權；本牌組的文字內容同樣以 CC BY-SA 4.0 釋出（https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hant）。

**卡片 Credit 欄（每張卡背面最下方小字）**
`#123 · 發音：Lingua Libre／作者 X（CC BY-SA 4.0）· 例句：Tatoeba #12345 作者 Y（CC BY 2.0 FR）· 中文詞義 AI`

**銷售頁（方格子／Patreon）**
- 寫清楚：哪些是 AI 生成、資料出處、「非官方」聲明、退款規則。
- 甲案不要寫「CC BY-SA」以外的開放授權字眼，避免讓人以為可以轉傳；乙案要寫明「文字內容 CC BY-SA，可自由分享」，誠實說明付費買的是更新服務。

---

## 3. 倉鼠 GIF 和 ComfyUI 模型授權

GIF 是我們自己產生的 AI 內容：照專案規則標 AI。倉鼠是自創角色，不要模仿現有卡通角色（像哈姆太郎），提示詞裡也不要放其他作品或畫家的名字。

| 模型（`comfy_trial` 實際用到） | 用在哪 | 授權 | 能不能商用 |
|---|---|---|---|
| DreamShaper XL Lightning（SFW） | 靜圖 `pipeline.py keys` | OpenRAIL++ | ✅ 一般可商用輸出（OpenRAIL 系列禁止特定用途，例如傷害、誤導），**待確認**模型頁有無額外限制 |
| DreamShaper 8（SD 1.5） | 動畫底模 `pipeline.py anim` | 「other」，詳見 Civitai 頁面 | ⚠ **待確認**：到 Civitai 頁面看「可販售生成圖」圖示 |
| AnimateDiff-Lightning 4-step | 動畫 | CreativeML OpenRAIL-M | 🔶 一般可商用輸出；模型卡說 1-step 版只供研究，我們用的是 4-step，**待確認** |
| LTX-Video 2B 0.9.8 | `video_test.py` 試驗 | LTXV Open Weights License（2025-04-15） | ✅ 年營收 < US$1,000 萬可商用；輸出不歸 Lightricks；禁止深偽等用途，要揭露是機器生成 |
| Wan 2.2 TI2V 5B | `video_test.py` 試驗 | Apache 2.0 | ✅ 可商用，模型方「不主張輸出的權利」 |
| umt5-xxl、t5xxl 文字編碼器 | 上面兩個的輔助 | Apache 2.0 | ✅ |

建議：在 `comfy_trial/` 放一個 `MODEL_LICENSES.md` 記下每個模型的版本、下載網址、授權連結和確認日期；正式上架的 GIF 檔頭（或 credits.html）記錄是哪個模型做的。若 DreamShaper 8／AnimateDiff-Lightning 確認不行，就把正式流程改成 DreamShaper XL 靜圖＋Wan 2.2 動畫。這是技術選擇，由 CLI 卡處理，不需要主人決定。

---

## 4. DELF 用語

- DELF／DALF 由 1985 年部長令設立，現行依據是 2020-1196 號政令，由 France Éducation international 設計與管理。這次沒查到商標註冊的細節（可到法國 INPI、歐盟 EUIPO 資料庫查），**一律當成商標處理**。
- ✅ 可以：「DELF A1–A2 備考單字」「適用 DELF A1、A2 程度」「依 DELF 考試主題分類」（描述用途，屬合理使用）。
- ❌ 不要：用 DELF／FEI／法國教育部的標誌或配色；寫「官方」「指定教材」「FEI 認證」「保證通過」；把 DELF 放在品牌名裡（例如「DELF 倉鼠」）。
- 每個銷售頁和牌組說明都加一句「本產品與 France Éducation international 無關，非官方教材」。
- 不要放 FEI 的官方考古題或範例題原文（有著作權）；主題分類、程度描述可以自己用白話寫。

---

## 5. 待決定（照規則開成問題回報）

- **#1950 已決定（主人 12/8：「付費版要放 Wiktionary」）→ 乙案**：付費版放 Wiktionary 釋義與詞源，文字內容整副以 CC BY-SA 4.0 釋出；牌組說明用 2.3 的乙案寫法，不寫「請勿轉傳」。GIF 另外標「AI 生成」。打包器卡 #1646、中文內容卡 #1649 已改規格。
- #1949（平台）、#1951（月費或買斷）照舊，內容不變。
- 注意：這三則原本的標題是「[待決定] 卡 #1635：…」，卡 #1635 一 done，派工程式（`dispatch_tick.prune_decisions`）就在 09:11 自動關掉了，主人沒看到。12/08 已重新打開，標題改成不綁卡號的寫法，卡號放在括號裡，之後卡片結束也不會再被關。

其他都是技術選擇，由 CLI 卡處理：排除 3,611 個授權不明的發音檔、Qwen 改成短對等詞、模型授權再確認、`credits.html` 和 Credit 欄。

---

## 來源

- 專案：`docs/french_sources.md`（各來源授權表，2026-10-19）、`lexicon/backend/app/adapters/ai.py`、`lexicon/tools/card1227_piper_tts.py`、`lexicon/tools/comfy_trial/pipeline.py`、`video_test.py`
- Tatoeba 使用條款（2022-04-24）https://tatoeba.org/en/terms_of_use
- LTX-Video 授權 https://huggingface.co/Lightricks/LTX-Video/blob/main/LTX-Video-Open-Weights-License-0.X.txt
- Wan 2.2 TI2V 5B https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B
- DreamShaper XL Lightning https://huggingface.co/Lykon/dreamshaper-xl-lightning 、DreamShaper https://huggingface.co/Lykon/DreamShaper
- AnimateDiff-Lightning https://huggingface.co/ByteDance/AnimateDiff-Lightning
- umt5-xxl https://huggingface.co/google/umt5-xxl
- Wiktionary 授權 https://en.wiktionary.org/wiki/Wiktionary:Copyrights
- CC BY-SA 4.0 中文說明 https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hant
- DELF／DALF：FEI https://www.france-education-international.fr/hub/diplomes-tests 、維基百科 https://en.wikipedia.org/wiki/Dipl%C3%B4me_d%27Etudes_en_Langue_Fran%C3%A7aise
