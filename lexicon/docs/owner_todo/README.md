# 主人待辦頁（owner 12/8）

主人：「每次你需要我做的事情，你都幫我放在一個 html 中，我只要看那個 html 就可以知道我到底要做什麼，完成後我可以按完成刪除那個事情卡片。」

- 頁面：artifact「主人待辦」 https://claude.ai/artifact/EyrmPNcPogSLcdo3WJtqES
  （slug `71371f65-339d-47fc-8f65-701271916673`，原始檔 `index.html`，改頁面後用 publish_files 重發）
- 資料在 artifact 的資料庫 collection `todos`，一件事一筆文件。主人按「完成」會把 `done` 設成 true，卡片收進「已完成」，也可以復原。
- 需要主人親手做或決定的事（登入、付款、註冊、實機操作、[待決定]），在聊天裡說明之外，**也要加一張卡**。

## 加一張卡（有 claude-artifacts 工具的 Claude session）

`db_write`，slug 如上，op `set`，path `todos/<短名>-<MMDD>`：

```json
{"title": "一句話要做什麼", "category": "Anki|影片|翻譯|商業|決定|App|其他",
 "priority": "high|normal|low", "added": "12/08", "by": "session 名", "time": "約 5 分鐘",
 "done": false, "why": "為什麼要主人做", "steps": ["步驟 1", "步驟 2"],
 "warn": "（選填）做錯會怎樣", "where": "連結或檔案位置"}
```

- 改舊卡要用 `update` 並帶 `ifVersion`（先用 `db_get`／`db_list` 讀出版本）。
- 主人做完就不要再加同一件事；用 `db_query` 查 `done == true` 可以知道哪些已經做完。
- 沒有這個工具的 CLI：把要主人做的事寫進 result.md 或問題回報，由 Manager 轉成卡片。

## 流程進度分頁（owner 12/8 「做一個流程介面，我才知道現在在甚麼流程」）

同一個 artifact 的第一個分頁。一條工作線一筆文件，放在 collection `flows`，path `flows/<短名>`：

```json
{"title": "法文 1000 字牌組 v7：補空欄、修錯", "category": "Anki|影片|翻譯|商業|App|其他", "order": 1,
 "updated": "12/08 19:25", "session": "翻譯 session",
 "steps": [{"name": "步驟", "state": "done|doing|wait|todo", "note": "（選填）數字、時間、檔案"}]}
```

- `wait` 表示在等主人，會顯示成橘色；同一件事也要在待辦分頁加一張卡。
- 步驟有進展就用 `update` 加上 `ifVersion` 改 `steps` 和 `updated`。整條線做完後，把最後一步改成 done；要從頁面拿掉，就加 `"hidden": true`。
- 現有的工作線：`anki-v7`、`anim`、`release`、`promo`。子 session 做到下一步時自己更新；沒有 artifact 工具的，由 Manager 更新。
