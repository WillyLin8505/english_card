# 驗證 A：只用本機檔案重做 1951–2000 這 50 個字（2026-12-23，卡 #1701）

> **主人 12/23 的決定：不採用。** 新的字照舊用抓網頁的流程（`new_words/run.py`），詞源維持「法文原文＋AI 英譯」。本機做卡保留為備用，不是預設：`pipeline.py --text-source offline`（預設是 `web`）。下面是當時的量測結果，留作紀錄。

方案來源：`lexicon/docs/flow_first_principles_1223.md` 的 P2。這份文件只有量測結果，沒有動 Anki、沒有上網、沒有叫 AI。
程式：`lexicon/tools/deck/new_words/offline_build.py`（做卡）、`build_frwikt_index.py`（把法文版字典檔整理成索引）、`offline_compare.py`（逐欄比對）、`offline_report.py`（產生這份文件；最前面這段手寫說明放在 `offline_verify_A_head.md`，重跑不會被蓋掉）。

**12/23 第二版**：主人同意後，Manager 下載了 kaikki.org 的「法文版 Wiktionnaire 抽取檔」（400 MB）。這一版用「英文版字典檔＋法文版字典檔」重跑，完全不讀之前存的網頁。

## 結論：時間和 token 過關；「九成五欄位相同」現在是 89.2 %，還是沒過，差的都是「等 AI 補」的格子

| 通過條件 | 結果 | 過了嗎 |
|---|---|---|
| 2 分鐘內跑完 | 約 8 秒（50 個字；其中 8 秒是讀 Tatoeba 例句檔，字再多也差不多這個時間） | 過 |
| 0 token | 0 次 AI、0 次上網（程式裡直接擋掉連線） | 過 |
| 九成五以上欄位相同或更完整 | **847／950＝89.2 %**（下載前是 79.8 %） | **沒過** |

沒過的 103 格分成兩種：

- **70 格在等 AI 補（不算過）**：詞源英譯 45 格、相關字的英文意思 23 格、例句 2 格。這些原本的流程也是 AI 寫的。AI 補完後最多到 96.5 %（推算，不是量到的；AI 判斷某個相關字不該放的話，那一格還是會跟已交付的不同）。
- **33 格是真的不一樣**：衍生詞 23 格、同義詞 4 格、反義詞 1 格（挑到的字不同，見下面第 2 點），詞源 5 格的法文原文跟已交付的不一樣（見第 3 點）。

### 下載法文版字典檔之後變好的

1. **法文解釋：50 個字都有了**（下載前 50 個全空）。35 個字跟已交付的一字不差；15 個字解釋文字相同，只有前面括號裡的標籤順序或合併方式不同（例：已交付「(Bible, Religion)」，本機版「(Religion)」；已交付「(Sens figuré) (Familier)」，本機版「(Familier) (Sens figuré)」），判為「同等」。已交付的 171 條法文解釋，有 169 條的文字在字典檔裡找得到一模一樣的。
2. **同義詞、反義詞、衍生詞**：已交付的 482 個相關字，本機版現在有 337 個相同（下載前 186 個）；另外 129 個在清單裡、只是等 AI 寫英文意思；15 個字典檔有但沒被挑中（清單順序跟網頁不同，取前 12 個時取到別的字）；1 個字典檔裡沒有。
3. **詞源：50 個字都有法文原文**（照主人決定：法文原文＋英譯，英譯留給 AI、標 AI；英文版字典自己的詞源不再放進英譯那一格）。法文原文跟已交付的比：33 個字完全一樣；12 個字只少了開頭的年代（例：已交付「(XIVe siècle) Du latin evidentia…」，字典檔沒有「(XIVe siècle)」）；5 個字不一樣（bourse、oreille、publicité 是句子中間的年代不見；mail 的小標題寫法不同「(Nom 1)」對「(Nom commun 1)」；alimentation 字典檔少一個空格「Motdérivé」）。**年代不見是法文版字典檔本身的缺漏，本機補不回來。**
4. **發音：50 個字兩段都有真人錄音了**（下載前第一段缺 2 個、第二段 7 個要用 Piper）。法文版字典檔列的錄音比英文版多。第一段 45 個跟已交付的是同一個檔、5 個是另一位真人；第二段 44 個同一個檔、6 個是另一位真人。要下載 100 個檔，清單已列好，這次沒有下載。

### AI 還要做多少（每 50 個字）

| | 原本的流程（已交付的卡上） | 本機版 |
|---|---:|---:|
| 相關字的英文意思 | 210 個（另外還有問了 AI 但被判定不放的） | 185 個 |
| 詞源英譯 | 50 段 | 50 段 |
| 例句不夠、AI 補寫 | 8 句（2 個字） | 8 句（2 個字） |
| 合計 | 268 | 243 |

法文版字典檔裡每個字自己的「英文翻譯」欄可以直接當相關字的英文意思：之前查不到英文的 279 個相關字，現在有 90 個查得到（英文版字典檔只多救到 0 個），所以 AI 只少做一成左右。**token 主要還是花在這三項上，本機版省的是時間（抓網頁 3 小時、搜尋第二段發音 6 小時都不用了），不是 AI 的量。**

### 索引

法文版字典檔解開是 3.3 GB，不適合每次都讀。`build_frwikt_index.py` 讀一次壓縮檔（不解壓到硬碟），只留做卡需要的欄位，做成 `lexicon/raw-data/kaikki-frwiktionary/frwiktionary-index.sqlite3`：**66.7 秒做完，806 MB，2,115,720 筆**。之後每次做卡查索引不到 1 秒。字典檔更新時重跑這支程式即可。

解釋前面括號裡的標籤，字典檔存的是英文代號（figuratively、music…），卡片要顯示法文（Sens figuré、Musique…）。對照表 `fr_label_map.json` 是用 `learn_fr_labels.py` 從之前存的 948 個網頁數出來的（133 個標籤，1951–2000 這 50 個字沒有拿來數），不是人編的；對照表裡沒有的代號，卡片上就不顯示那個標籤。

## 當時的建議（主人選了 3：維持原流程）

1. **（建議）新的字改用本機版做文字**，AI 只補 `ai_todo.json` 列的三種東西，流程用 `lexicon/tools/deck/pipeline.py` 串起來。跟現在的卡相比，看得到的差別只有：部分詞源開頭少了年代、少數解釋的標籤順序不同、衍生詞挑到的字有些不同。
2. 如果年代一定要有：只有詞源那一欄繼續抓網頁（每個字一頁），其他欄位用本機版。
3. 維持原流程。

## 每個欄位原本從哪裡來、本機現在用什麼

| 欄位 | 已交付的卡從哪裡來 | 本機版用的檔案 | 這次比對結果 |
|---|---|---|---|
| 排名、單字 | 字表 | 字表 | 50 個一樣 |
| 冠詞、詞性、音標 | 字庫（來源是英文版字典 kaikki） | `kaikki-index.fr.sqlite3`（英文版字典的索引；名字有 fr，但內容是英文版字典裡的法文字） | 一樣；fonctionnaire 多了「un / une」 |
| 主要意思、英文解釋 | 字庫（kaikki） | 同上 | 50 個一樣 |
| 動詞變化、變化形、同音字 | 字庫（kaikki）＋ `forms_1692.py` | 同上 | 一樣；cycle 多 2 個同音字 |
| 法文解釋 | 逐頁下載 Wiktionnaire 網頁（3 小時） | 法文版字典檔的索引 | 35 個一樣、15 個只有標籤寫法不同 |
| 同義詞、反義詞、衍生詞 | Wiktionnaire 網頁的清單＋字庫；英文意思先查 kaikki，查不到的 AI 寫 | 法文版字典檔的清單＋英文版的清單；英文意思先查英文版字典、再查法文版字典的英文翻譯欄，都沒有的不放、列入 `ai_todo.json` | 見下表 |
| 詞源 | Wiktionnaire 法文詞源＋AI 英譯 | 法文版字典檔的法文詞源；英譯列入 `ai_todo.json` | 法文原文 33 個一樣、12 個少年代、5 個不同；英譯 50 個等 AI |
| 例句 | 字庫（Tatoeba）＋不夠時 AI 補 | `raw-data/tatoeba/fr-en/` 的 Tatoeba 匯出檔（字庫用的同一份） | 426／492 句一樣 |
| 例句錄音 | 字庫裡有的用 Azure，沒有的用 Piper | 全部 Piper（本機） | 聲音不同，句子一樣 |
| 發音 1 | 字庫下載好的 Commons 錄音 | 兩個字典檔裡的錄音網址（這次只列清單，沒下載） | 45 個同一個檔、5 個是另一位真人 |
| 發音 2 | 用 API 搜尋另一位說話者（6 小時），找不到用 Piper | 兩個字典檔裡另一位說話者的錄音網址 | 44 個同一個檔、6 個是另一位真人 |
| 動畫 | 動畫流程 | 不在這裡做 | 都是空的 |

法文版字典檔裡的引文例句沒有英文翻譯，卡片的例句要法英對照，所以沒有用；例句仍然全部來自 Tatoeba。

比對規則（寫在 `offline_compare.py` 開頭）：「一樣」＝內容相同；「更完整」＝已交付的都有而且更多；「同等」用在錄音（另一位真人）、例句（同樣數量但不同句的 Tatoeba 例句）、法文解釋（文字相同，只有括號標籤不同）；「等 AI 補完」＝來源查得到的部分相同，剩下的列在 `ai_todo.json`，**不算過**；「比較少」「內容不同」「沒有」都算沒過。「同等」用在法文解釋和「等 AI 補完」這兩條是這一版才加的（上一版沒有法文解釋可比）。

還沒驗證的：100 個錄音檔沒有實際下載（網址來自字典檔，可能有失效的）；AI 補完後的 96.5 % 是推算；只量了這 50 個字。

## 結果一：英文版＋法文版兩個字典檔（現在新的字就是這個結果）

- 花的時間：**8 秒**（讀字典 0.0、讀 Tatoeba 例句檔 7.8、組卡 0.2）；上網 0 次；AI 0 次（0 token）。
- 一樣＋更完整＋同等：**847／950＝89.2 %**（門檻 95 %）。另有 70 格在等 AI 補（不算過）；AI 補完後最多到 96.5 %（推算）。
- 留給 AI 補的：詞源英譯 50 項、例句不足 10 句的字 2 項、相關字的英文 185 項；沒有任何本機來源、AI 也不能寫的：0。
- 錄音：要下載的檔案 100 個（清單已列好，沒有下載）；第二段發音找不到真人、要用 Piper 代替的 0 個字；例句錄音 465 句全部用本機 Piper。
- 詞源的法文原文跟已交付的比：完全一樣 33 個字、已交付的多一點（年代或標題）12 個字、不一樣 5 個字、沒得比 0 個字。

| 欄位 | 一樣 | 更完整 | 同等 | 等 AI 補完 | 內容不同 | 比較少 | 沒有 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 排名 Rank | 50 |  |  |  |  |  |  |
| 單字 Word | 50 |  |  |  |  |  |  |
| 冠詞 Article | 49 | 1 |  |  |  |  |  |
| 詞性 POS | 50 |  |  |  |  |  |  |
| 音標 IPA | 50 |  |  |  |  |  |  |
| 發音 1 Audio | 45 |  | 5 |  |  |  |  |
| 發音 2 Audio2 | 44 |  | 6 |  |  |  |  |
| 主要意思 Meaning | 50 |  |  |  |  |  |  |
| 英文解釋 English | 50 |  |  |  |  |  |  |
| 法文解釋 French | 35 |  | 15 |  |  |  |  |
| 動詞變化 Conjugation | 50 |  |  |  |  |  |  |
| 變化形 Forms | 50 |  |  |  |  |  |  |
| 例句 Examples | 3 |  | 45 | 2 |  |  |  |
| 同義詞 Synonyms | 39 | 2 |  | 5 | 1 | 2 | 1 |
| 反義詞 Antonyms | 48 |  |  | 1 |  | 1 |  |
| 同音字 Homophones | 49 | 1 |  |  |  |  |  |
| 衍生詞 Derived | 7 | 3 |  | 17 | 19 | 3 | 1 |
| 詞源 Etymology |  |  |  | 45 | 5 |  |  |
| 動畫 Animation | 50 |  |  |  |  |  |  |
| **合計（950 格）** | **769** | **7** | **71** | **70** | **25** | **6** | **2** |

## 結果二（對照）：只用英文版字典檔（下載法文版之前）

- 花的時間：**8 秒**（讀字典 0.0、讀 Tatoeba 例句檔 7.8、組卡 0.2）；上網 0 次；AI 0 次（0 token）。
- 一樣＋更完整＋同等：**758／950＝79.8 %**（門檻 95 %）。另有 3 格在等 AI 補（不算過）；AI 補完後最多到 80.1 %（推算）。
- 留給 AI 補的：例句不足 10 句的字 2 項、相關字的英文 27 項；沒有任何本機來源、AI 也不能寫的：發音 1 2 個字、詞源 3 個字、法文解釋 50 個字。
- 錄音：要下載的檔案 91 個（清單已列好，沒有下載）；第二段發音找不到真人、要用 Piper 代替的 7 個字；例句錄音 465 句全部用本機 Piper。
- 詞源的法文原文跟已交付的比：完全一樣 0 個字、已交付的多一點（年代或標題）0 個字、不一樣 47 個字、沒得比 3 個字。

| 欄位 | 一樣 | 更完整 | 同等 | 等 AI 補完 | 內容不同 | 比較少 | 沒有 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 排名 Rank | 50 |  |  |  |  |  |  |
| 單字 Word | 50 |  |  |  |  |  |  |
| 冠詞 Article | 49 | 1 |  |  |  |  |  |
| 詞性 POS | 50 |  |  |  |  |  |  |
| 音標 IPA | 50 |  |  |  |  |  |  |
| 發音 1 Audio | 45 |  | 3 |  |  |  | 2 |
| 發音 2 Audio2 | 40 |  | 3 |  |  | 7 |  |
| 主要意思 Meaning | 50 |  |  |  |  |  |  |
| 英文解釋 English | 50 |  |  |  |  |  |  |
| 法文解釋 French |  |  |  |  |  |  | 50 |
| 動詞變化 Conjugation | 50 |  |  |  |  |  |  |
| 變化形 Forms | 50 |  |  |  |  |  |  |
| 例句 Examples | 3 |  | 45 | 2 |  |  |  |
| 同義詞 Synonyms | 22 |  |  | 1 | 1 | 6 | 20 |
| 反義詞 Antonyms | 41 |  |  |  |  | 1 | 8 |
| 同音字 Homophones | 49 | 1 |  |  |  |  |  |
| 衍生詞 Derived | 6 |  |  |  | 26 | 7 | 11 |
| 詞源 Etymology |  |  |  |  | 47 |  | 3 |
| 動畫 Animation | 50 |  |  |  |  |  |  |
| **合計（950 格）** | **705** | **2** | **51** | **3** | **74** | **21** | **94** |

## 結果三（對照）：英文版字典檔＋之前存的 Wiktionnaire 網頁（只有 1001–2000 的舊字才有）

- 花的時間：**9 秒**（讀字典 0.0、讀 Tatoeba 例句檔 8.3、組卡 0.4）；上網 0 次；AI 0 次（0 token）。
- 一樣＋更完整＋同等：**835／950＝87.9 %**（門檻 95 %）。另有 88 格在等 AI 補（不算過）；AI 補完後最多到 97.2 %（推算）。
- 留給 AI 補的：詞源英譯 50 項、例句不足 10 句的字 2 項、相關字的英文 279 項；沒有任何本機來源、AI 也不能寫的：發音 1 2 個字。
- 錄音：要下載的檔案 91 個（清單已列好，沒有下載）；第二段發音找不到真人、要用 Piper 代替的 7 個字；例句錄音 465 句全部用本機 Piper。
- 詞源的法文原文跟已交付的比：完全一樣 50 個字、已交付的多一點（年代或標題）0 個字、不一樣 0 個字、沒得比 0 個字。

| 欄位 | 一樣 | 更完整 | 同等 | 等 AI 補完 | 內容不同 | 比較少 | 沒有 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 排名 Rank | 50 |  |  |  |  |  |  |
| 單字 Word | 50 |  |  |  |  |  |  |
| 冠詞 Article | 49 | 1 |  |  |  |  |  |
| 詞性 POS | 50 |  |  |  |  |  |  |
| 音標 IPA | 50 |  |  |  |  |  |  |
| 發音 1 Audio | 45 |  | 3 |  |  |  | 2 |
| 發音 2 Audio2 | 40 |  | 3 |  |  | 7 |  |
| 主要意思 Meaning | 50 |  |  |  |  |  |  |
| 英文解釋 English | 50 |  |  |  |  |  |  |
| 法文解釋 French | 50 |  |  |  |  |  |  |
| 動詞變化 Conjugation | 50 |  |  |  |  |  |  |
| 變化形 Forms | 50 |  |  |  |  |  |  |
| 例句 Examples | 3 |  | 45 | 2 |  |  |  |
| 同義詞 Synonyms | 39 |  |  | 8 | 1 | 1 | 1 |
| 反義詞 Antonyms | 49 |  |  | 1 |  |  |  |
| 同音字 Homophones | 49 | 1 |  |  |  |  |  |
| 衍生詞 Derived | 8 |  |  | 27 | 14 | 1 |  |
| 詞源 Etymology |  |  |  | 50 |  |  |  |
| 動畫 Animation | 50 |  |  |  |  |  |  |
| **合計（950 格）** | **782** | **2** | **51** | **88** | **15** | **9** | **3** |

## 五個字並排

只列有差別的欄位；右邊是「英文版＋法文版兩個字典檔（現在新的字就是這個結果）」。
同義詞／衍生詞「等 AI 補完」＝少掉的字都列在 `ai_todo.json` 等 AI 寫英文意思（補上後會標 AI）；本機版不會自己編。
詞源那一格：已交付的是「法文原文＋AI 英譯（結尾有 AI）」；本機版只有法文原文，英譯等 AI 寫。

### gamme（第 1951 名，nom · féminin）

| 欄位 | 已交付的卡 | 本機版 | 判定 |
|---|---|---|---|
| 例句 | 10 句（其中 AI 寫的 1 句） | 9 句 | 等 AI 補完 |
| 衍生詞 | （4 個，其中 4 個的英文是 AI 寫的）être hors de gamme、faire des gammes、gamme de fabrication、gamme de produits | （1 個）gamme de produits | 等 AI 補完 |
| 詞源 | (Nom commun 1) De gamma, nom de la troisième lettre de l’alphabet grec, qui répond à notre g. Au XIe siècle les notes de l’échelle des sons étaient indiquées par les lettres A, B, C, D, E, F, G, a, b, c, d, e, f, g, aa, bb, cc, dd. La lettre A répondait au la au-dessous de la grosse corde du violon, ou au la grave du violoncelle. On ajouta alors une corde encore au-dessous de ce la, le sol grave du violoncelle, et on la désigna par le gamma grec « Γ », pour ne pas reprendre le G ni le g. C’est Gui d’Arezzo qui le dit lui-même dans son Micrologus : In primis ponitur graecum a modernis adjunctum… (Noun 1) From gamma, name of the third letter of the Greek alphabet, matching our g. In the 11th century the notes of the scale were marked by letters A to g. A string was added below, designated by the Greek gamma "Γ", as Guido of Arezzo says in his Micrologus. AI | De gamma, nom de la troisième lettre de l’alphabet grec, qui répond à notre g. Au XIe siècle les notes de l’échelle des sons étaient indiquées par les lettres A, B, C, D, E, F, G, a, b, c, d, e, f, g, aa, bb, cc, dd. La lettre A répondait au la au-dessous de la grosse corde du violon, ou au la grave du violoncelle. On ajouta alors une corde encore au-dessous de ce la, le sol grave du violoncelle, et on la désigna par le gamma grec « Γ », pour ne pas reprendre le G ni le g. C’est Gui d’Arezzo qui le dit lui-même dans son Micrologus : In primis ponitur graecum a modernis adjunctum. Le gamma comm… | 等 AI 補完 |

### sec（第 1959 名，adjectif）

| 欄位 | 已交付的卡 | 本機版 | 判定 |
|---|---|---|---|
| 發音 1 | 真人錄音 | 真人：Fr-sec.ogg | 同等 |
| 發音 2 | 真人錄音 | 真人：LL-Q150 (fra)-DSwissK-sec.wav | 同等 |
| 例句 | 10 句 | 10 句 | 同等 |
| 衍生詞 | （11 個，其中 4 個的英文是 AI 寫的）archisec、archi-sec、assécher、asséché、dessécher、desséché、pète-sec、sèchement、sécher、séché、sècheresse | （8 個）assécher、dessécher、desséché、pète-sec、sèchement、sécher、séché、sècheresse | 等 AI 補完 |
| 詞源 | Du latin siccus (« sec, desséché, tari, vide (en parlant d’une coupe), sobre (qui ne boit pas), insensible, indifférent ») qui aussi a donné « siccatif » en français. From Latin siccus ("dry, parched, empty (of a cup), sober, insensible, indifferent"), which also gave French siccatif. AI | Du latin siccus (« sec, desséché, tari, vide (en parlant d’une coupe), sobre (qui ne boit pas), insensible, indifférent ») qui aussi a donné « siccatif » en français. | 等 AI 補完 |

### mail（第 1981 名，nom · masculin）

| 欄位 | 已交付的卡 | 本機版 | 判定 |
|---|---|---|---|
| 發音 1 | 真人錄音 | 真人：LL-Q150 (fra)-Lepticed7-mail.wav | 同等 |
| 發音 2 | 真人錄音 | 真人：LL-Q150 (fra)-LoquaxFR-mail.wav | 同等 |
| 例句 | 10 句 | 10 句 | 同等 |
| 衍生詞 | （2 個）maillet、mailloche | （1 個）maillet | 比較少 |
| 詞源 | (Nom 1) De l’ancien français mail, du latin malleus. (Nom 2) De l’anglais mall (« galerie marchande ou centre commercial »), issu lui-même après 1737 du précédent. (Nom 3) Abréviation de e-mail, de l’anglais, issu de l’anglais mail (« courrier »), lui-même de l’anglo-normand et ancien français male, qui vient du vieux-francique *malha (« sac en cuir ») par métonymie car le courrier était transporté dans des sacs en cuir. (Noun 1) From Old French mail, from Latin malleus. (Noun 2) From English mall ("shopping arcade"). (Noun 3) Short for e-mail, from English mail ("post"), from Anglo-Norman/Old French male, from Old Frankish *malha ("leather bag"), as mail was carried in leather bags. AI | (Nom commun 1) De l’ancien français mail, du latin malleus. (Nom commun 2) De l’anglais mall (« galerie marchande ou centre commercial »), issu lui-même après 1737 du précédent. (Nom commun 3) Abréviation de e-mail, de l’anglais, issu de l’anglais mail (« courrier »), lui-même de l’anglo-normand et ancien français male, qui vient du vieux-francique *malha (« sac en cuir ») par métonymie car le courrier était transporté dans des sacs en cuir. | 內容不同 |

### standard（第 1961 名，nom · masculin）

| 欄位 | 已交付的卡 | 本機版 | 判定 |
|---|---|---|---|
| 例句 | 10 句（其中 AI 寫的 7 句） | 3 句 | 等 AI 補完 |
| 同義詞 | （1 個）normal | （空白） | 沒有 |
| 詞源 | (Nom commun) (1857) De l’anglais standard, emprunté à l’ancien français estandart, estandard (« étendard, enseigne de guerre »), probablement issu du vieux-francique *standhard (« stable, fixe »). Une autre théorie défendue par le dictionnaire d’Oxford relie l’ancien français estandart au latin médiéval standardum dérivé du verbe extendere (« étendre, déployer »). L’origine du sens « étalon de mesure ou de poids » est obscure : il est attesté dès le XIIIe siècle en anglo-français et en latin anglo-normand, absent de l’ancien français continental. À partir de cet emploi le terme a pris les sens… (Noun) (1857) From English standard, borrowed from Old French estandart ("banner, war ensign"), probably from Old Frankish *standhard ("stable, fixed"). Another theory links it to medieval Latin standardum, from extendere ("to extend"). The origin of the sense "measure standard" is obscure. AI | (Nom commun) De l’anglais standard, emprunté à l’ancien français estandart, estandard (« étendard, enseigne de guerre »), probablement issu du vieux-francique *standhard (« stable, fixe »). Une autre théorie défendue par le dictionnaire d’Oxford relie l’ancien français estandart au latin médiéval standardum dérivé du verbe extendere (« étendre, déployer »). L’origine du sens « étalon de mesure ou de poids » est obscure : il est attesté dès le XIIIe siècle en anglo-français et en latin anglo-normand, absent de l’ancien français continental. À partir de cet emploi le terme a pris les sens de « m… | 等 AI 補完 |

### paradis（第 1956 名，nom · masculin）

| 欄位 | 已交付的卡 | 本機版 | 判定 |
|---|---|---|---|
| 法文解釋 | （4 個）(Bible, Religion) Jardin de délices, d’éden.、(Bible, Religion) Selon certaines religions, lieu de bonheur éternel et de délices où vont les hommes bienheureux, les âmes des justes (parfois aussi les animaux), après leur mort.、(Par extension) Lieu merveill… | （4 個）(Religion) Jardin de délices, d’éden.、(Religion) Selon certaines religions, lieu de bonheur éternel et de délices où vont les hommes bienheureux, les âmes des justes (parfois aussi les animaux), après leur mort.、(Par extension) Lieu merveilleux, qui appor… | 同等 |
| 例句 | 10 句 | 10 句 | 同等 |
| 同義詞 | （4 個，其中 1 個的英文是 AI 寫的）ciel、éden、poulailler、jardin d’Éden | （5 個）ciel、éden、poulailler、supramonde、jardin d’Éden | 更完整 |
| 衍生詞 | （9 個，其中 7 個的英文是 AI 寫的）paradisiaque、paradisier、aller au paradis、arbre du paradis、coin de paradis、graine de paradis、graine de Paradis、grue de paradis、ne pas l’emporter au paradis | （4 個）paradisiaque、paradisier、grue de paradis、oiseau de paradis | 內容不同 |
| 詞源 | (Xe siècle) De l’ancien français paradis, qui a supplanté les formes populaires pareïs, parais et parevis – la dernière ayant donné parvis – du latin ecclésiastique paradīsus, du grec ancien παράδεισος, parádeisos (« enclos pour animaux, jardin ; paradis »), le terme fut utilisé lors de la traduction de la bible en grec pour désigner l’Éden ; le mot est lui-même issu de l’avestique 𐬞𐬀𐬌𐬭𐬌⸱𐬛𐬀𐬉𐬰𐬀, paiṛidaēza (« jardin, enclos, espace clos ») composé de paiṛi (« autour ») et de daēza (« mur ») et a été transmis en Grèce par l’intermédiaire du persan پردیس, pardêz (« jardin ; paradis »). (10th century) From Old French paradis, which replaced pareïs, parais and parevis (the last gave parvis), from ecclesiastical Latin paradīsus, from Ancient Greek parádeisos ("enclosure for animals, garden; paradise"), from Avestan pairi-daēza ("walled enclosure"), via Persian pardêz. AI | De l’ancien français paradis, qui a supplanté les formes populaires pareïs, parais et parevis – la dernière ayant donné parvis – du latin ecclésiastique paradīsus, du grec ancien παράδεισος, parádeisos (« enclos pour animaux, jardin ; paradis »), le terme fut utilisé lors de la traduction de la bible en grec pour désigner l’Éden ; le mot est lui-même issu de l’avestique 𐬞𐬀𐬌𐬭𐬌⸱𐬛𐬀𐬉𐬰𐬀, paiṛidaēza (« jardin, enclos, espace clos ») composé de paiṛi (« autour ») et de daēza (« mur ») et a été transmis en Grèce par l’intermédiaire du persan پردیس, pardêz (« jardin ; paradis »). | 等 AI 補完 |

