# 宣傳平台、文案與觸及率（看板卡 #1656）

2026-12-08 · Claude · 訂閱制牌組研究
主人原話：「幫我找可以宣傳的文宣和平台，用以宣傳我的卡片模板，並且我要可以知道觸及綠」
相關：`lexicon/docs/research/subscription_setup.md`（訂閱、發布流程）、`deck_licensing.md`（授權標示）。
**只準備好，沒有用主人的帳號註冊或發文。**

> **2026-12-25 主人決定（蓋過下面的平台順序）：**
> 1. 「我先以這個法語老鼠為主，如果真的有搞頭、有瀏覽量的話，我再做其他的。」只推法語倉鼠牌組，不開其他語言或動物。
> 2. 「先主打英文」。牌組現在是法文→英文 2000 字（沒有中文釋義版），所以先做英文平台：
>    AnkiWeb 免費版 → r/Anki → r/learnfrench、r/languagelearning → Anki 論壇 Shared Decks；訂閱先只開 Patreon。
>    Threads、IG、Dcard、PTT、方格子等台灣平台先不做，等有中文釋義版再說。
> 3. 「那就免費 200 個字，用 Patreon 訂閱」「目前預計都會一直推出新的單字卡」：免費版 200 字（有動畫的字優先，蓋過下面寫的 50 字），
>    收費用 Patreon 月訂閱，每月持續出新字和新動畫。
> 4. 發文前還缺：免費試用版（200 字）、Patreon 頁（主人還沒註冊）。下面第 0 節的字數、動畫數、模型是 12/8 的舊資料。

---

## 0. 先講結論

1. **用免費試用版帶付費版。** Reddit、Anki 論壇和 Dcard、PTT 的語言看板，都很討厭純廣告。最穩的做法：先放「前 50 字免費版」（AnkiWeb 共享牌組加落地頁下載），貼文主題是「我做了一副有倉鼠 GIF 的法語卡，免費給大家用」，付費版只在文末或落地頁提一句。
2. **最先做的三個平台：** Threads／IG Reels（自己帳號，不受版規限制，GIF 最吃香）、r/Anki（一開始就說明價格和授權）、AnkiWeb 免費版（長期有人搜尋）。
3. **觸及率已經可以量：**
   - 每個平台的貼文放 `https://api.willylinai.com/go/<代碼>`。點的人先看到落地頁 `/deck`，系統會記下是從哪個平台來的，再看他有沒有按試用或訂閱。
   - 數字頁：在這台電腦開 http://127.0.0.1:8123/promo/reach 。
   - 各平台自己顯示的觀看數、方格子訂閱數，填進 `platform_stats.csv`；Patreon 訂閱數可以用 API 自動抓。
4. **對外貼文要等兩件事：**
   - 有人點進來，一定要拿得到東西：免費試用版（至少 50 字）要先做好；方格子或 Patreon 至少一個能訂閱。
   - GIF 用的模型授權要確認（卡 #1647）。DreamShaper 8、AnimateDiff-Lightning 還沒查完，查完前公開的宣傳素材先只用確認過的模型做的 GIF。

---

## 1. 平台一覽

規則都是 12/8 查到的，版規常常改，**發文前請再看一次該版置頂和側欄**。效果是依照同類貼文的經驗估的，不是保證。

| 平台（代碼） | 受眾 | 能不能宣傳 | 預估效果 | 優先 |
|---|---|---|---|---|
| Reddit r/Anki（`rdanki`） | 全球 Anki 使用者，約 20 萬訂閱 | 可以分享，但 2026/2 起的規則 3 要求**寫清楚價格和授權**；付費案會被嚴格檢查。只分享免費版最安全 | 好的「我做了……」貼文約 50–300 讚、上千次觀看；被刪的機率中等 | ★★★ |
| Reddit r/learnfrench（`rlearnfr`） | 學法語的人，英語為主 | 看得到別人分享自己做的工具；側欄規則要再確認 | 中，看 GIF 有不有趣 | ★★ |
| Reddit r/French（`rfrench`） | 學法語＋法語母語者 | 有 FAQ／資源頁，廣告通常只能放在固定串 | 低到中；要先看置頂串 | ★ |
| Reddit r/languagelearning（`rlang`） | 各語言學習者 | 有限度可以，「先說明你是作者」比較不會被封；可以先貼在置頂串，不算自我宣傳次數 | 中 | ★★ |
| Reddit r/taiwan（`rtw`） | 在台外國人 | 一般不接受廣告，只適合「台灣人做的有趣作品」 | 低 | － |
| Anki 論壇 Shared Decks（`ankiforum`） | 重度 Anki 使用者 | 分享**免費**牌組可以；論壇使用者說商業推廣幾乎都會被拒 | 低量但精準，會帶到 AnkiWeb 下載 | ★★ |
| AnkiWeb 共享牌組（`ankiweb`） | 在 Anki 裡搜尋 French 的人 | 只能放免費牌組；下載數很少的牌組 3 個月後會被自動移除。可以放作者支援連結 | 長期穩定，每月幾十到幾百下載 | ★★★ |
| Threads（`threads`） | 台灣 20–35 歲，語言學習帳號多 | 自己的帳號，沒有限制 | GIF 短文容易被推；一篇 1 千–1 萬觀看 | ★★★ |
| Instagram Reels／限動（`ig`） | 台灣學生、上班族 | 自己的帳號，連結放簡介或限動連結貼紙 | Reels 觀看多，但點連結的比例低（約 0.5–1%） | ★★ |
| YouTube Shorts（`yt`） | 廣，搜尋得到 | 自己的頻道；連結放說明欄或置頂留言 | 慢熱，長期累積 | ★★ |
| TikTok（`tiktok`） | 年輕族群 | 自己的帳號；個人帳號要有一定粉絲數才能在簡介放連結 | 爆發力最大，但不穩 | ★ |
| Dcard（`dcard`） | 台灣大學生 | 2026/3 起付費推廣受「商業內容規範」管；**個人頁面不受限**；看板要看各板版規（很多板直接刪業配） | 心得型文章在法文／語言相關板可以有上千觀看 | ★★ |
| PTT French 板（`ptt`） | 學法語的台灣人，少量但精準 | 沒查到 French 板版規。PTT 一般禁止商業廣告，要先看板規或問板主；可以用「免費分享」文 | 低量，留言品質高 | ★ |
| Facebook 法語學習社團（`fb`） | 30 歲以上的學習者、留法學生 | 各社團規定不同，很多社團固定日子才能宣傳 | 中 | ★★ |
| 方格子免費文章（`vocusfree`） | 方格子讀者 | 自己的沙龍，可以 | 帶得到訂閱，因為讀者就在同一個平台 | ★★★ |

### 建議順序（第一個月）
1. 第 1 週：AnkiWeb 免費版上架，方格子寫一篇免費文章（「我怎麼用 Anki＋倉鼠 GIF 背法語」），Threads 開始每 2–3 天一篇 GIF。
2. 第 2 週：r/Anki 分享（強調免費版、寫清楚付費版價格），Anki 論壇 Shared Decks。
3. 第 3 週：IG Reels／YouTube Shorts（同一支 15 秒影片），Dcard 心得文。
4. 第 4 週：看數字頁，只留點擊率最高的 2–3 個平台繼續經營。

---

## 2. 素材建議

- **GIF：** courir、boire、ouvrir、maison（已放在 `docs/deck_landing/`，每張約 0.6 MB）。動作字的效果最好：manger、dormir、danser 做好後優先用。
- **截圖：**
  - Anki 正面和背面各一張（手機版，iPhone 直式）；
  - 「重新匯入後進度還在」的對照圖（複習畫面的到期日）；
  - 一張「一個字有哪些欄位」的拼圖。
- **15 秒短影片：**
  - 0–3 秒：倉鼠在跑，配字幕「法文的『跑』怎麼說？」
  - 3–8 秒：翻卡，看到 courir、IPA、發音、例句
  - 8–12 秒：連播 3 個 GIF（喝、打開、房子）
  - 12–15 秒：「免費前 50 字，連結在簡介」
- **不要用：** 別人的牌組截圖、DELF 官方標誌，也不要寫「官方」「保證考過」。

---

## 3. 文案草稿

連結一律用追蹤連結（括號是代碼）；正式網址都是 `https://api.willylinai.com/go/<代碼>`。

### 3.1 Reddit r/Anki（英文，`rdanki`）
**Title:** I made a French deck with animated hamster GIFs for verbs and nouns (free 50-word sample)

> I've been learning French with Anki and kept forgetting verbs, so I started making a deck where common actions and nouns get a short hamster GIF (courir = a hamster sprinting, boire = drinking…).
> Each card has IPA, native/TTS audio (played twice), gender + article, 5 example sentences, conjugation tables and etymology.
> **Free sample (first 50 words):** https://api.willylinai.com/go/rdanki
> **Pricing / license, per Rule 3:** the full deck (DELF A1–A2, updated monthly, re-importing keeps your progress) is a paid subscription, US$2/month. Text content is CC BY-SA 4.0 (definitions from Wiktionary/Wiktionnaire); some explanations, translations and the GIFs are AI-assisted and marked "AI" on the cards.
> The explanations are in Traditional Chinese for now. Would an English-explanation version be useful? Feedback welcome!

素材：一張 2×2 的 GIF 拼圖（Reddit 支援 GIF）、一張卡片背面截圖。

### 3.2 Reddit r/learnfrench／r/languagelearning（英文，`rlearnfr`／`rlang`）
> **A hamster GIF for every common French verb — does this help you remember?**
> I'm testing whether short animations help vocabulary stick. Here are 4 (courir, boire, ouvrir, maison). If you use Anki, the first 50 words are free: https://api.willylinai.com/go/rlearnfr
> (Disclosure: I made this; the full deck is a small monthly subscription.)

r/languagelearning：先貼在每週置頂的資源串。

### 3.3 Anki 論壇 Shared Decks／AnkiWeb 牌組說明（英文，`ankiforum`／`ankiweb`）
> **French A1 – 50 words with animated GIFs (Traditional Chinese explanations)**
> IPA · audio twice · gender/article · examples with translations · conjugation · hamster GIFs for actions and objects.
> License: CC BY-SA 4.0 (Wiktionary/Wiktionnaire contributors; Tatoeba sentences CC BY 2.0 FR). AI-assisted parts are marked "AI".
> Full A1–A2 deck, updated monthly: https://api.willylinai.com/go/ankiweb

AnkiWeb 的說明欄位只放一行連結，不寫價格和「購買」，避免被當成廣告。

### 3.4 Threads（繁中，`threads`）
> 法文的「跑」怎麼說？🐹💨
> courir /ku.ʁiʁ/
> 我在做一副有倉鼠動畫的法語 Anki 單字卡，每個動作都有一隻倉鼠示範。
> 前 50 字免費 👉 api.willylinai.com/go/threads
> #法文 #學法文 #DELF #Anki

素材：單張 GIF。之後一篇一個字，固定格式「法文的 ___ 怎麼說？」。

### 3.5 Instagram Reels（繁中，`ig`）
> 用倉鼠記法文單字 🐹 courir 跑／boire 喝／ouvrir 打開
> 每張卡都有發音、例句、動詞變位，用 Anki 每天複習 10 分鐘。
> 前 50 字免費，連結在簡介 🔗
> #法文 #法語學習 #DELF #Anki #單字卡

簡介連結：`api.willylinai.com/go/ig`。素材：第 2 節的 15 秒短影片。

### 3.6 YouTube Shorts（繁中，`yt`）
標題：**法文單字用倉鼠記 🐹 courir 跑步 #shorts**
說明欄：「免費試用 50 字：https://api.willylinai.com/go/yt 每月更新，重新匯入不會洗掉進度。」同一支影片也可以給 TikTok（`tiktok`）用。

### 3.7 Dcard（繁中，`dcard`；用心得文，不要寫成業配）
**標題：** 自學法文半年，我做了一副「倉鼠動畫」單字卡（免費分享）
> 自學法文最痛苦的是動詞一直忘，所以我把常用的動作和名詞都配了一隻倉鼠 GIF，搭配 Anki 每天複習。
> 每張卡有：中文意思、陰陽性、IPA、發音、例句和翻譯、動詞變位。
> 前 50 字免費下載：api.willylinai.com/go/dcard
> 完整版（DELF A1–A2，每月更新）是付費訂閱，有興趣再看就好。
> 有什麼想加的欄位都歡迎留言！

發文前先看該板的版規；如果禁止商業內容，就刪掉付費那一句，只放免費版，或改貼在個人頁面。

### 3.8 PTT French 板（繁中，`ptt`）
**標題：** [分享] 法語 A1 單字 Anki 卡（含動畫、發音、例句）免費版
> 內文同 Dcard，但要更精簡、少用表情符號。**付費的事不要寫**，有人問再回。發文前先看板規。

### 3.9 Facebook 社團（繁中，`fb`）
> 跟 Dcard 同一篇，開頭改成「各位版友好～」。很多社團只能在固定的宣傳日發，**先看社團規則**。

### 3.10 方格子免費文章（繁中，`vocusfree`）
**標題：** 我怎麼用 Anki＋倉鼠 GIF 背法語單字（附免費 50 字牌組）
大綱：
1. 為什麼動詞最難記
2. 一張卡有哪些欄位（附截圖）
3. 匯入教學（電腦、手機）
4. 更新為什麼不會洗掉進度
5. 免費版下載＋訂閱方案

文末連結：`api.willylinai.com/go/vocusfree`

---

## 4. 觸及率怎麼看

| 要看的 | 從哪裡來 | 自動？ |
|---|---|---|
| 每個平台點進來的人數 | 追蹤連結 `/go/<代碼>`（同一人同一天算一次，連結預覽機器人不算） | 自動 |
| 點「試用／方格子／Patreon」的人數 | 落地頁按鈕 `/go/<代碼>/<目標>` | 自動 |
| 觸及（觀看／曝光） | 各平台後台的數字 → 填 `lexicon/docs/promo/platform_stats.csv` | 手動（每週一次，約 5 分鐘） |
| 點擊率 | 訪客 ÷ 觀看 | 自動算 |
| Patreon 訂閱數 | Patreon API（`.env` 放 `PATREON_CREATOR_TOKEN`，只讀） | 自動（放了金鑰之後） |
| 方格子訂閱數 | 沙龍後台 → CSV 一列 `platform=vocus_subs`，數字填在 views 欄 | 手動 |

- 數字頁：http://127.0.0.1:8123/promo/reach（加 `?days=7` 只看最近 7 天）。終端機版：`python lexicon/tools/promo/reach.py`。
- **沒有存 IP。** 訪客只存一個「每天換一次的雜湊」，隔天就認不出是同一個人。
- 平台代碼和目標網址都在 `lexicon/docs/promo/links.json`。主人註冊好方格子和 Patreon 後，把沙龍和 Patreon 頁網址填進 `targets`（或告訴我）。在那之前，按鈕會顯示「即將開放」。
- 程式：`lexicon/tools/promo/golinks.py`（連結＋落地頁）、`reach.py`（數字頁）。serve_app 掛在 `/go/`、`/deck`、`/promo/reach`。測試：`lexicon/tests/test_promo_links.py`。
- 要更好看的網址（例如 `deck.willylinai.com/go/threads`），主人要在 Cloudflare Tunnel 加一個公開主機名稱，`start_services.py` 也要多加一個 `--public-host`。這是選擇性的，現在的 `api.willylinai.com` 就能用。
- 沒用 PostHog：連結的終點是方格子和 Patreon，我們不能在它們的頁面裝追蹤碼。追蹤點在自己的落地頁就夠了，也不用多註冊一個服務。之後如果落地頁變複雜，再照 add-product-analytics 的做法加 PostHog。

---

## 5. 來源

- r/Anki 規則 3 要寫明價格和授權（2026/2 的公告，透過鏡像站看到）：https://r.datuan.dev/r/Anki
- r/languagelearning 的推廣規則：https://r.darklab.sh/r/languagelearning/wiki/rules_for_promotion
- AnkiWeb 條款（共享牌組、3 個月下載太少會自動移除）：https://ankiweb.net/account/terms
- Anki 論壇：沒有官方的付費牌組平台：https://forums.ankiweb.net/t/is-there-a-way-to-sell-my-decks-for-a-fee/17315
- Anki 論壇：商業推廣幾乎都被拒：https://forums.ankiweb.net/t/anki-read-only-mode-selling-legal/53405
- 共享牌組的支援連結：https://forums.ankiweb.net/t/shared-decks-now-have-a-support-link/85
- Dcard 商業內容規範（2026/3）與版規：https://www.dcard.tw/f/announcement/p/234243656 、https://www.dcard.tw/terms
- **沒查到的（發文前要看）：** r/learnfrench、r/French 的完整規則，PTT French 板的板規，各 FB 社團的規則。
