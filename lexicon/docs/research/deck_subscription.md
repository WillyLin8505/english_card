# 訂閱制 Anki 牌組（含 GIF 動畫）：平台、自動發布與更新研究

看板卡 #1635 · 2026-12-08 · Claude · 訂閱制牌組研究
範圍：只做研究，沒有註冊帳號、沒有發布、沒有改程式。費率會變，正式開賣前請再到各平台官方頁面確認一次（下面標「待確認」的尤其要看）。

---

## 一句話結論

**錢和檔案分開處理**：收款交給一個平台（建議先用台灣的方格子，想做海外再加 Patreon），牌組檔案放自己的雲端（Cloudflare R2，網域已有 willylinai.com），每月自動打包一次新版 .apkg。
Anki 本身做得到「更新不洗掉學習進度」，前提是每張卡的 GUID 和筆記類型欄位永遠不變。
真正的瓶頸有兩個，都不在平台：
1. **GIF 太大**：現在每張約 3 MB（`lexicon/tools/comfy_trial/out2/` 108 張平均 3.0 MB），1,000 字就是 3 GB，手機匯入會卡死。要先壓到每張 ≤ 0.5 MB。
2. **授權**：用到 Wiktionary／Kaikki 的文字，整副牌組依 CC BY-SA 必須用同樣授權釋出，訂閱者可以合法轉傳。付費版最好不用這些文字，或接受「賣的是持續更新，不是獨佔」。

---

## 推薦方案前三名

| 名次 | 方案 | 為什麼 | 缺點 |
|---|---|---|---|
| 1 | **方格子沙龍訂閱 + 自己的 R2 下載連結** | 台灣讀者用台幣刷卡、介面中文、平台代扣稅、按月匯到台灣銀行；DELF 中文牌組的買家幾乎都在台灣（港澳次之） | 實拿約 74%（官方範例：扣金流與稅後 ×80%）；沒有公開 API，每月發文要手動（約 10 分鐘） |
| 2 | **Patreon 會員 + 自己的 R2 下載連結** | 國際知名、有 API v2 和 webhook（新訂閱／取消可自動處理）、允許 AI 生成內容；PayPal 出金到台灣 | 新創作者平台費 10% + 金流約 3–4% + 出金 1%，實拿約 85%；台灣讀者要用外幣刷卡（多 1.5% 海外手續費），中文介面不完整；API 不能代發貼文 |
| 3 | **Gumroad 會員（Membership）** | 平台是法定賣方（MoR），全球稅它處理；買家的「Library」永遠拿到最新檔案；有 Ping webhook | 10% + 每筆約 US$0.5 再加金流，實拿約 82–87%；2026/3 起最低出金 US$100；會員功能陽春；沒有上傳檔案的 API |

不推薦當主平台的：
- **Lemon Squeezy**：官方費用頁已公告不再接受新註冊、**2027/3/31 關閉**。
- **Ko-fi**：會員 5%（Gold 每月 US$12 可降到 0%，但 Stripe 會員不適用）；台灣只能用 PayPal，不是 MoR，稅要自己處理。小額試水溫可以，但不比方格子方便。
- **Buy Me a Coffee**：5%；據台灣部落格說出金只剩 Stripe，而 Stripe 不收台灣個人戶（待確認），風險高。
- **Payhip**：免費方案 5%，會員和 webhook 都有，但 MoR 只管歐盟／英國 VAT、API 只有優惠碼和授權碼。可當 Gumroad 的備案。
- **Polar.sh**：4% + US$0.40，官方列出台灣可出金（Stripe Connect Express），但它主要給軟體開發者，買家不能用 PayPal，學語言的使用者會覺得陌生。
- **大陸平台（愛發電、淘寶／閒魚、小紅書、B 站充電）**：都要大陸身分證或大陸收款帳戶（支付寶／微信）才能提領，台灣個人實務上做不到；另外大陸對境外「出版物／教材」有管制。這次搜尋沒找到愛發電最新費率與台灣收款的資料（待確認），先排除。
- **Pressplay**：以影片課程和知識訂閱為主，舊報導抽成從 10% 漲到 20%，今年的費率沒查到（待確認）；比方格子貴、不適合發檔案。
- **AnkiHub**：訂閱費（約 US$5／月）付給 AnkiHub，官方 FAQ **沒有創作者分潤**；論壇也說訂閱到期不會收回牌組。適合免費的協作牌組，不適合賺錢。

---

## 平台比較表

實拿比例是粗估（含平台費、刷卡手續費、出金費，以月費 NT$150／US$5 一筆計），只供比較；「台灣個人收款」指不開公司能不能拿到錢。

| 平台 | 平台抽成 | 粗估實拿 | 台灣個人收款 | 自動交付檔案 | API／webhook | 備註 |
|---|---|---|---|---|---|---|
| 方格子（沙龍訂閱／數位商品） | 扣金流（藍新信用卡約 2.8%）與稅後再 ×80% | ~74% | ✅ 匯到台灣銀行（非台北富邦每次扣 NT$30），每月 1 日結算 | 數位商品可附檔；訂閱文章可放連結 | ❌ 沒有公開 API | 台灣讀者最熟；平台代扣稅 |
| Pressplay | 舊資料 20%（待確認） | ~75%? | ✅ | 以影片／文章為主 | ❌ | 不適合發檔 |
| Patreon | 10%（2025/8/4 後新頁面）+ 金流 2.9%+US$0.3（海外 PayPal 3.9%） | ~83–85% | ✅ PayPal（出金 1%，最低 US$10）或 Payoneer | 貼文可附檔，不能鎖單一檔案自動寄 | ✅ API v2 讀會員、webhook（新增／更新／取消） ❌ 不能代發文 | 允許 AI 生成作品 |
| Gumroad 會員 | 10% + 約 US$0.5／筆 + 金流 | ~82–87% | ✅ PayPal 或台灣銀行台幣（最低出金 US$100） | ✅ 買家 Library 永遠是最新檔 | ✅ API v2（讀銷售）、Ping webhook ❌ 無上傳檔案 API | MoR，稅它處理 |
| Lemon Squeezy | 5%+US$0.5，國際 +1.5%、訂閱 +0.5% | — | ✅ PayPal（3%，上限 US$30） | ✅ | ✅ 完整 API | **2027/3/31 關閉，不要用** |
| Payhip | 免費 5%／Plus 2%（US$29/月）／Pro 0%（US$99/月）+ 金流 | ~88–90% | ✅ PayPal | ✅ 可發更新信給買過的人 | 🔶 webhook 有訂閱事件；API 只有優惠碼／授權碼 | MoR 只管歐盟英國 VAT |
| Ko-fi 會員 | 5%（Gold US$12/月 → 0%）+ 金流 | ~88–92% | 🔶 只能 PayPal | 🔶 商店可附檔，會員貼文附連結 | 🔶 webhook（付款通知） | 非 MoR |
| Buy Me a Coffee | 5% + 金流 | ~88% | ⚠ 出金可能只剩 Stripe（台灣個人難開，待確認） | 🔶 | 🔶 | 風險高 |
| Polar.sh | 4%+US$0.4，出金另計 Stripe 費 | ~88% | ✅ 官方列出台灣（Stripe Connect Express） | ✅ 檔案下載權益 | ✅ 完整 API／webhook | 面向開發者 |
| 愛發電／淘寶／閒魚／小紅書／B 站充電 | 各異 | — | ❌ 需大陸身分或收款帳戶 | — | — | 排除 |
| AnkiHub | 錢歸 AnkiHub | 0% | — | ✅ 自動同步（桌機外掛） | — | 無創作者分潤 |

台灣稅務提醒：財政部 2025/12/23 函釋，網路創作者收入屬「執行業務所得」，2026/6/30 前是輔導期。海外平台（Patreon／Gumroad）的收入要自己申報；方格子會代扣繳。

---

## Anki 怎麼持續更新又不洗掉進度

**結論：做得到，靠「同一張卡永遠同一個 GUID」。**

- 重新匯入 .apkg 時，Anki 用筆記的 GUID 認出「這是之前匯入過的那張」，只改內容，**卡片的排程（下次複習時間、間隔）留在使用者那邊不動**。新增的字會變成新卡。
- 匯入視窗（Anki 23.10 以後，AnkiMobile／AnkiDroid 也一樣）有「更新筆記」和「更新筆記類型」：預設「較新才更新」；如果使用者自己改過卡片內容，就要選「一律更新」才會覆蓋。「匯入學習進度」要**不勾**（否則會帶入作者自己的排程）。
- **筆記類型的欄位名稱、數量、順序不能改**，改了就無法更新舊卡。Anki 2.1.67 以後有欄位／模板 ID，可以「合併」新增的欄位，但仍建議：版型（CSS、模板）可以改，欄位只加不刪、不改順序。
- 我們現有打包程式（另一個 session 的 `build_french_deck.py`）用 `'frt' + sha1(lemma)[:12]` 當 GUID，是穩定的，很好；但**同一個字不同詞性會撞在一起**，建議改成 `sha1(語言 + lemma + 詞性 + 義項序)`，並固定 model id、deck id。
- 「較新才更新」看的是筆記修改時間。打包時只有內容真的變了（比對內容雜湊）才把修改時間設成新的，沒變的卡維持舊時間，這樣使用者自己改過的卡不會被無謂覆蓋。
- 媒體檔：同檔名同內容會跳過，所以**GIF 檔名要帶內容雜湊**（例如 `courir_3f9a.gif`），換了新動畫才會真的更新。

**其他更新管道**
- **AnkiWeb 共享牌組**：只能公開、免費，沒有私人分享或收費功能；下載很少的牌組三個月後自動下架；涉嫌侵權會被移除。可用來放「免費試用版」（例如前 50 字）引流。
- **CrowdAnki**：牌組轉成 JSON 放 git，適合我們自己管版本，但使用者端只能手動「從 git 匯入」，不會自動拉更新。
- **自製 Anki 外掛自動下載**：技術上可行（外掛定時查 `latest.json`，帶訂閱者 token 下載新版並匯入），但**只有桌機版能裝外掛**，AnkiMobile 不行（iPhone 使用者靠 AnkiWeb 從桌機同步過去，或手動匯入）。建議等訂閱者超過 50 人再做。
- **AnkiHub**：自動同步最好用，但錢不歸創作者（見上）。

**檔案大小限制**
- AnkiWeb：單一媒體檔 ≤ 100 MB，媒體總量目前不限；集合本體壓縮後 ≤ 100 MB（媒體不算）。
- AnkiMobile：支援大牌組，但媒體多時匯入非常慢（論壇有 10 萬檔跑 2 小時的例子）；GIF 會動但要開 iOS「自動播放動態影像」；**動態 WebP 在 iOS 上不一定會動**，所以繼續用 GIF。
- 建議目標：每張 GIF 320 px 寬、12 fps、約 2 秒、64 色以內，**≤ 500 KB**；1,000 字約 0.5 GB，每月新增 100 字約 50 MB，手機吃得下。

---

## 建議的自動化流程（文字流程圖）

```
[1 產生] comfy_trial/pipeline.py 生 GIF（本機 ComfyUI，GPU ≤ 80%）
   │
[2 品管] judge.py 打分 → 不及格重生 → 人工抽 10 張看
   │
[3 壓縮] gifsicle / ffmpeg：320px、12fps、64 色、≤ 500 KB；檔名加內容雜湊
   │
[4 打包] build_deck.py（genanki 或 ankivenv 的 anki 套件）
   │      固定 model/deck id、GUID = sha1(語言+字+詞性+義項)
   │      內容沒變的卡維持舊修改時間；寫 CHANGELOG（新增幾字、改了哪些）
   │
[5 自我檢查] 用 ankivenv 開一個測試集合：匯入上一版 → 模擬複習 20 張
   │      → 匯入新版 → 確認排程沒變、新卡有加、媒體都在；不過就停
   │
[6 上傳] Cloudflare R2：decks/delf-a1/v2026.12/xxx.apkg + latest.json
   │      （R2 免出流量費；下載連結用簽名網址，7 天有效）
   │
[7 通知訂閱者]
   ├─ 方格子：腳本產生貼文草稿（更新內容 + 下載說明），主人貼上發布 ← 手動，~10 分鐘/月
   ├─ Patreon：webhook 收到新訂閱 → 自家 API 寄個人下載連結；
   │          每月新版仍要主人發一篇貼文（API 不能代發）
   └─ Gumroad／Payhip：用網頁換掉產品檔，按「寄更新給買家」← 手動
   │
[8 回報] 看板記一筆：版本號、字數、檔案大小、測試結果
```

哪些能全自動、哪些只能手動：
- **全自動**：1–6（本機排程即可，dispatch_tick 已有類似機制）、Patreon／Gumroad／Payhip／Polar 的「新訂閱 → 寄下載連結」（靠 webhook，需要自家 API 接收）。
- **只能手動**：方格子、Pressplay 發文；Patreon 發貼文；Gumroad／Payhip 換檔案。每月一次，約 10–15 分鐘。
- 可以用瀏覽器自動化代發，但會碰到登入與平台條款，不建議。

---

## 版權和平台規範

| 素材 | 授權 | 能不能放進付費牌組 |
|---|---|---|
| Wiktionary／Kaikki（釋義、例句、詞性） | CC BY-SA 4.0（＋GFDL） | 可以賣，但**牌組必須用 CC BY-SA 釋出、標出處**，買的人可以合法轉傳 |
| Wikimedia Commons 發音檔 | 各檔不同（多為 CC BY-SA） | 同上，要逐檔標作者 |
| ECDICT | MIT | ✅ 標註即可 |
| AI 生成的 GIF（SDXL、Wan 2.2、LTX-Video） | SDXL：OpenRAIL++（可商用）；Wan 2.2：Apache 2.0；LTX-Video：看版本，新版對年營收 US$10M 以下可商用（待確認） | ✅ 可商用；但 AI 生成圖在台灣／美國**多半不受著作權保護**，別人抄了也難追 |
| 自己（或 AI）寫的中文解釋、例句 | 自有 | ✅ 可以獨佔 |

平台對 AI 內容：Patreon 允許 AI 作品（成人內容另有規定）；Gumroad、方格子這次沒查到限制（待確認）。建議在商品頁寫明「動畫由 AI 生成、人工挑選」。
倉鼠是自己的原創角色，沒有角色版權問題；DELF 是法國教育部（France Éducation international）的考試名稱，**商品名可以寫「DELF A1 單字」描述用途，但不要用官方標誌，也不要暗示官方授權**。

所以付費牌組有兩條路：
- **甲（建議）**：付費版的中文釋義、例句全部自己寫（或 Qwen 寫、人工抽查），只用 MIT／公有領域資料和自己的 GIF；Wiktionary 版做成**免費**牌組放 AnkiWeb 引流。
- **乙**：照用 Wiktionary，整副 CC BY-SA；賣點是「每月更新的便利」和「GIF」。

---

## 粗估成本

| 項目 | 金額 | 說明 |
|---|---|---|
| 平台費 | 營收的 15–26% | 方格子 ~26%、Patreon ~15% |
| Cloudflare R2 | 前 10 GB 免費，之後 US$0.015/GB/月；下載不收費 | 1,000 字壓縮後約 0.5 GB，免費額度內 |
| 本機 GPU 電費 | 每 100 張 GIF 約 NT$10–30 | 假設每張 3–5 分鐘、整機 300 W、每度 NT$4（實測後更新） |
| 自家 API（收 webhook、寄連結） | 0（現有 api.willylinai.com）＋寄信：Resend／Brevo 免費額度 | 訂閱者 < 300 人免費 |
| 主人時間 | 每月 10–15 分鐘發文 + 抽看 10 張 GIF | |
| 一次性開發 | 約 2–3 張看板卡（壓縮、打包改 GUID、更新測試、R2 上傳） | 由 Claude CLI 做 |

損益兩平：以月費 NT$120、方格子實拿 74% 計，每位訂閱者約 NT$89／月；現有固定成本接近 0，**第一位訂閱者就打平**，主要成本是 GPU 時間和主人的時間。

---

## 需要主人決定的事（已開成 [待決定] 問題回報 #1949、#1950、#1951）

1. **先用哪個平台收錢？** A：方格子（建議，台灣讀者台幣付款、代扣稅）　B：Patreon（海外讀者多時）　C：兩個都開
2. **付費牌組的釋義來源？** A：自己寫（Qwen 產生＋抽查），Wiktionary 版做免費引流（建議）　B：照用 Wiktionary，整副 CC BY-SA
3. **怎麼賣？** A：月費 NT$120 左右、每月新增約 100 字＋修正，訂閱滿 3 個月送完整版（建議先試 3 個月）　B：一次買斷 NT$490、一年免費更新　C：兩種都給

不需要主人決定、我建議直接做的（技術題）：GIF 壓到 ≤ 500 KB、GUID 改成含詞性、R2 放檔、更新前自動測試學習進度。

---

## 來源

- Anki 手冊：匯入 .apkg 與更新 https://docs.ankiweb.net/importing/packaged-decks.html
- AnkiWeb 檔案大小 https://docs.ankiweb.net/faqs/are-there-limits-on-file-sizes-on-ankiweb
- AnkiWeb 條款 https://ankiweb.net/account/terms
- Anki 論壇：Anki 交給 AnkiHub 經營（2026/2/2）https://forums.ankiweb.net/t/ankis-growing-up/68610
- Anki 論壇：付費 Anki 課程的存取控制（2026/1）https://forums.ankiweb.net/t/best-practices-for-access-control-in-paid-structured-anki-based-programs/68297
- Anki 論壇：AnkiMobile GIF 不會動 https://forums.ankiweb.net/t/gif-animations-not-running-on-ankimobile-working-on-desktop/56253 、動態 WebP https://forums.ankiweb.net/t/animation-of-webp-file-not-working-in-ankimobile/66612
- AnkiHub FAQ https://www.ankihub.net/faq
- CrowdAnki https://github.com/Stvad/CrowdAnki 、Remote Decks https://github.com/c-okelly/anki-remote-decks
- Patreon 費用 https://support.patreon.com/hc/en-us/articles/11111747095181 、AI 政策 https://support.patreon.com/hc/en-us/articles/34055590411789
- Lemon Squeezy 費用與關閉公告 https://docs.lemonsqueezy.com/help/getting-started/fees
- Ko-fi Gold https://help.ko-fi.com/hc/en-us/articles/360005506873
- Payhip webhook https://help.payhip.com/article/115-webhooks
- Polar 支援國家 https://polar.sh/docs/merchant-of-record/supported-countries
- Buy Me a Coffee 費用 https://help.buymeacoffee.com/en/articles/8105744
- 方格子沙龍條款（分潤範例）https://vocus.cc/terms/salon
- 台灣創作者平台比較（AI 撰寫，2026/8 更新）https://www.shareuhack.com/zh-TW/posts/digital-product-platform-comparison-asia-2026 、海外收款 https://www.shareuhack.com/zh-TW/posts/taiwan-indie-dev-global-payments-guide-2026
- Gumroad 費用整理 https://checkoutpage.com/blog/gumroad-fees
- 財政部網紅所得函釋（EY 摘要）https://globaltaxnews.ey.com/news/2026-0298
- Wiktionary 授權 https://en.wiktionary.org/wiki/Wiktionary:Copyrights
