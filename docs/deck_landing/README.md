# 牌組推廣網站（卡 #1681）

網址：serve_app 的 `/deck`（例如 `https://api.willylinai.com/deck`），貼文用 `/go/<平台代碼>` 帶過來。
本機預覽：`python -m http.server 8131 --directory docs/deck_landing`，打開 http://localhost:8131/
（.claude/launch.json 的 `deck-landing`）。

## 只改設定的地方

| 想做的事 | 改哪裡 |
|---|---|
| 換主角 | `config/site.js` 的 `mascot`：名字、品牌名、首頁大圖、動畫清單。動畫檔放 `mascots/<id>/` |
| 加介面語言 | 複製 `lang/en.js` 成 `lang/<代碼>.js` 翻好，在 `config/site.js` 的 `ui.languages` 加一行 |
| 推出新組合（學習語言 × 母語） | `config/site.js` 的 `decks.available` 加一筆；沒列的組合自動顯示「尚未提供」 |
| 價格、按鈕 | `config/site.js` 的 `stores`；連結網址在 `lexicon/docs/promo/links.json` 的 `targets` |
| 頁面上的文字 | `lang/zh-Hant.js`、`lang/en.js`；`{mascot}` 會換成主角名字 |

頁面程式 `index.html`、`app.js`、`style.css` 不用動。

## 示範卡

`samples/` 是從牌組抽出來的真卡（欄位、兩段單字發音、10 句例句發音）。新版牌組或換示範字時重跑：

```
python lexicon/tools/promo/build_landing_samples.py \
  --anki-collection "%APPDATA%/Anki2/User 1/collection.anki2" --anki-media "%APPDATA%/Anki2/User 1/collection.media" \
  --apkg <牌組.apkg（只拿卡片 CSS）> --anim-dir <動畫 webp 資料夾> --anim-map <guid_animation.json> \
  --words manger,porter,lire --mascot hamster
```
Anki 的資料庫只會複製一份來讀，不會寫入。改完再跑下面的 landing_cache_bust.py。

舊版落地頁備份：`index_v1_backup.html`。舊的 `*.gif` 保留給以前貼文用的連結。

## 上線前

改過任何 .js／.css 後跑 `python lexicon/tools/promo/landing_cache_bust.py`：在網址加上 `?v=<內容雜湊>`，
Cloudflare 快取的舊檔就不會被用到（index.html 本身不快取）。
