# 驗證 A：只用本機檔案重做 1951–2000 這 50 個字（2026-12-23，卡 #1701）

方案來源：`lexicon/docs/flow_first_principles_1223.md` 的 P2。這份文件只有量測結果，沒有動 Anki、沒有上網、沒有叫 AI。
程式：`lexicon/tools/deck/new_words/offline_build.py`（做卡）、`offline_compare.py`（逐欄比對）、`offline_report.py`（產生這份文件）。

## 結論：時間和 token 過關，「九成五欄位相同」沒過

| 通過條件 | 結果 | 過了嗎 |
|---|---|---|
| 2 分鐘內跑完 | 約 10 秒（50 個字；其中 9 秒是讀 Tatoeba 例句檔，字再多也差不多這個時間） | 過 |
| 0 token | 0 次 AI、0 次上網（程式裡直接擋掉連線） | 過 |
| 九成五以上欄位相同或更完整 | 只用字典檔 79.8 %；加上硬碟裡存過的 Wiktionnaire 頁面 87.9 % | **沒過** |

沒過的原因有三個，都不是程式寫不出來，而是「本機沒有那份資料」：

1. **法文解釋沒有本機來源（50 個字全部空白）。** 原本以為 `kaikki-index.fr.sqlite3` 是法文版 Wiktionnaire，實際打開看，它只是英文版字典那個 0.58 GB 檔的索引（裡面寫著來源就是那個檔），內容一模一樣，沒有任何法文解釋。硬碟上唯一的法文解釋，是之前花 3 小時下載、放在舊工作資料夾的 1001 個網頁；新的字沒有。
2. **同義詞、反義詞、衍生詞大部分也是從 Wiktionnaire 網頁來的。** 已交付的 50 張卡共有 482 個相關字，只用英文版字典檔只找得到 186 個。就算加上存過的網頁，候選的相關字共 568 個，其中 279 個在英文版字典查不到可用的英文意思，還是要 AI 寫或判斷丟掉（原流程也是 AI 做的：已交付的卡上有 210 個相關字的英文是 AI 寫的，這部分沒有省到）。
3. **詞源來源不同（這是要請主人看的）。** 已交付的是「法文詞源＋AI 翻成英文」，本機版是「英文版字典自己寫的英文詞源」，不是 AI 寫的，但平均短很多（已交付的法文加英譯平均 300 個字元，本機版的英文平均 91 個字元），下面五個字可以直接比。

另外兩個小差別：
- **發音**：第一段 48／50 找得到（mail、régional 兩個字在字典檔裡沒有錄音）；第二段 43 個是真人、7 個要用 Piper 代替（已交付的版本這 7 個後來在網路上搜到了真人錄音）。
- **例句**：492 句裡有 426 句跟已交付的一模一樣，其餘是同一份 Tatoeba 裡的另一句；gamme 和 standard 兩個字 Tatoeba 不夠 10 句，要 AI 補 8 句（原流程也是）。例句錄音本機版全部是 Piper；已交付的 500 句裡有 183 句是 Azure 的聲音、317 句是 Piper。

## 我的建議（選項，建議的放第一個）

1. **（建議）下載一次 kaikki.org 的「法文版 Wiktionnaire 抽取檔」**（一個檔案，跟現有的英文版檔同一個網站、同一種格式；大小我沒辦法在不上網的情況下確認，估幾百 MB 到 1 GB）。有了它，法文解釋、法文詞源、同義詞／反義詞／衍生詞清單都能在本機查，不必再一頁一頁下載 3 小時。下載需要主人同意，所以這次沒做；同意後我再加讀這個檔的程式並重跑這份驗證。
2. 不下載：新的字繼續用現有流程（`run.py`）抓網頁；本機版只拿來省「第二段發音搜尋」（6 小時 → 直接下載）和詞源翻譯。
3. 詞源要哪一種：（a）維持法文詞源＋AI 英譯（最完整，要 AI）；（b）改用英文版字典的英文詞源（0 token，但比較短）；（c）兩個都放。這個看下面的樣本決定。

如果選 1 而且 AI 把剩下的相關字英文補完，用這次存過的網頁推算，相同或更完整的比例會到 93 % 左右（不含詞源），接受英文詞源的話 98 % 左右。這是推算，不是量到的。

## 每個欄位原本從哪裡來、本機可以用什麼代替

| 欄位 | 已交付的卡從哪裡來 | 本機可以代替的檔案 | 這次比對結果 |
|---|---|---|---|
| 排名、單字 | 字表 | 字表 | 50 個一樣 |
| 冠詞、詞性、音標 | 字庫（來源是英文版字典 kaikki） | `kaikki-index.fr.sqlite3`（英文版字典的索引） | 一樣；fonctionnaire 多了「un / une」 |
| 主要意思、英文解釋 | 字庫（kaikki） | 同上 | 50 個一樣 |
| 動詞變化、變化形、同音字 | 字庫（kaikki）＋ `forms_1692.py` | 同上 | 一樣；cycle 多 2 個同音字 |
| 法文解釋 | 逐頁下載 Wiktionnaire 網頁（3 小時） | **沒有**（只有舊字存過的網頁） | 只用字典檔：50 個都沒有 |
| 同義詞、反義詞、衍生詞 | Wiktionnaire 網頁的清單＋字庫；英文意思先查 kaikki，查不到的 AI 寫 | kaikki 的清單（少很多）；英文意思查 kaikki，查不到的不放、列入 `ai_todo.json` | 見下表 |
| 詞源 | Wiktionnaire 法文詞源＋AI 英譯 | kaikki 的英文詞源（英文版字典自己寫的） | 來源不同，請主人看 |
| 例句 | 字庫（Tatoeba）＋不夠時 AI 補 | `raw-data/tatoeba/fr-en/` 的 Tatoeba 匯出檔（字庫用的同一份） | 426／492 句一樣 |
| 例句錄音 | 字庫裡有的用 Azure，沒有的用 Piper | 全部 Piper（本機） | 聲音不同，句子一樣 |
| 發音 1 | 字庫下載好的 Commons 錄音 | kaikki 裡的錄音網址（這次只列清單，沒下載） | 45 個同一個檔、3 個是另一位真人、2 個沒有 |
| 發音 2 | 用 API 搜尋另一位說話者（6 小時），找不到用 Piper | kaikki 裡另一位說話者的錄音網址 | 43 個真人、7 個 Piper |
| 動畫 | 動畫流程 | 不在這裡做 | 都是空的 |

比對規則（跑之前就定好，寫在 `offline_compare.py` 開頭）：「一樣」＝內容相同；「更完整」＝已交付的都有而且更多；「同等」只用在錄音和例句（另一位真人的錄音、同樣數量但不同句的 Tatoeba 例句）；「比較少」「內容不同」「沒有」都算沒過；詞源單獨一類。

## 結果一：只用本機字典檔（新的字今天就是這個結果）

- 花的時間：**10 秒**（讀字典 0.0、讀 Tatoeba 例句檔 9.7、組卡 0.1）；上網 0 次；AI 0 次（0 token）。
- 一樣＋更完整＋同等：**758／950＝79.8 %**（門檻 95 %）。如果主人接受詞源改用英文字典自己的說明，則是 84.7 %。
- 留給 AI 補的：例句不足 10 句的字 2 項、相關字的英文 27 項；沒有任何本機來源、AI 也不能寫的：發音 1 2 個字、詞源 3 個字、法文解釋 50 個字。
- 錄音：要下載的檔案 91 個（清單已列好，沒有下載）；第二段發音找不到真人、要用 Piper 代替的 7 個字；例句錄音 465 句全部用本機 Piper。

| 欄位 | 一樣 | 更完整 | 同等 | 來源不同（待主人看） | 內容不同 | 比較少 | 沒有 |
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
| 例句 Examples | 3 |  | 45 |  |  | 2 |  |
| 同義詞 Synonyms | 22 |  |  |  | 1 | 6 | 21 |
| 反義詞 Antonyms | 41 |  |  |  |  | 1 | 8 |
| 同音字 Homophones | 49 | 1 |  |  |  |  |  |
| 衍生詞 Derived | 6 |  |  |  | 26 | 7 | 11 |
| 詞源 Etymology |  |  |  | 47 |  |  | 3 |
| 動畫 Animation | 50 |  |  |  |  |  |  |
| **合計（950 格）** | **705** | **2** | **51** | **47** | **27** | **23** | **95** |

## 結果二：再加上硬碟裡已經存過的 Wiktionnaire 頁面（只有 1001–2000 這些舊字才有）

- 花的時間：**9 秒**（讀字典 0.0、讀 Tatoeba 例句檔 8.5、組卡 0.4）；上網 0 次；AI 0 次（0 token）。
- 一樣＋更完整＋同等：**835／950＝87.9 %**（門檻 95 %）。如果主人接受詞源改用英文字典自己的說明，則是 93.2 %。
- 留給 AI 補的：詞源英譯 3 項、例句不足 10 句的字 2 項、相關字的英文 279 項；沒有任何本機來源、AI 也不能寫的：發音 1 2 個字。
- 錄音：要下載的檔案 91 個（清單已列好，沒有下載）；第二段發音找不到真人、要用 Piper 代替的 7 個字；例句錄音 465 句全部用本機 Piper。

| 欄位 | 一樣 | 更完整 | 同等 | 來源不同（待主人看） | 內容不同 | 比較少 | 沒有 |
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
| 例句 Examples | 3 |  | 45 |  |  | 2 |  |
| 同義詞 Synonyms | 39 |  |  |  | 1 | 7 | 3 |
| 反義詞 Antonyms | 49 |  |  |  |  | 1 |  |
| 同音字 Homophones | 49 | 1 |  |  |  |  |  |
| 衍生詞 Derived | 8 |  |  |  | 14 | 24 | 4 |
| 詞源 Etymology |  |  |  | 50 |  |  |  |
| 動畫 Animation | 50 |  |  |  |  |  |  |
| **合計（950 格）** | **782** | **2** | **51** | **50** | **15** | **41** | **9** |

## 五個字並排

只列有差別的欄位。「只用字典檔」是結果一，「加已存頁面」是結果二。
同義詞／衍生詞「比較少」多半是那些字在英文版字典查不到英文意思：本機版不放上卡片，列在 `ai_todo.json` 等 AI 補（補上後會標 AI）。
詞源那一格：已交付的是「法文原文＋AI 英譯（結尾有 AI）」；本機版的英文是英文版字典自己寫的，不是上面那段法文的翻譯。

### gamme（第 1951 名，nom · féminin）

| 欄位 | 已交付的卡 | 只用字典檔 | 加已存頁面 |
|---|---|---|---|
| 法文解釋 | （4 個）(Musique) Ensemble des sept notes principales de la musique disposées selon leur ordre naturel dans l’intervalle d’une octave.、(Sens figuré) Ton du langage.、(Sens figuré) Portée.、(Par extension) Succession de nuances. | （空白）【沒有】 | （4 個）(Musique) Ensemble des sept notes principales de la musique disposées selon leur ordre naturel dans l’intervalle d’une octave.、(Sens figuré) Ton du langage.、(Sens figuré) Portée.、(Par extension) Succession de nuances.【一樣】 |
| 例句 | 10 句（其中 AI 寫的 1 句） | 9 句【比較少】 | 9 句【比較少】 |
| 同義詞 | （6 個）assortiment、clavier、registre、suite、échelle、éventail | （1 個）échelle【比較少】 | （6 個）assortiment、clavier、registre、suite、échelle、éventail【一樣】 |
| 衍生詞 | （4 個，其中 4 個的英文是 AI 寫的）être hors de gamme、faire des gammes、gamme de fabrication、gamme de produits | （空白）【沒有】 | （空白）【沒有】 |
| 詞源 | (Nom commun 1) De gamma, nom de la troisième lettre de l’alphabet grec, qui répond à notre g. Au XIe siècle les notes de l’échelle des sons étaient indiquées par les lettres A, B, C, D, E, F, G, a, b, c, d, e, f, g, aa, bb, cc, dd. La lettre A répondait au la au-dessous de la grosse corde du violon, ou au la grave du violoncelle. On ajouta alors une corde encore au-dessous de ce la, le sol grave du violoncelle, et on la désigna par le gamma grec « Γ », pour ne pas reprendre le G ni le g. C’est Gui d’Arezzo qui le dit lui-même dans son Micrologus : In primis ponitur graecum a modernis adjunctum… (Noun 1) From gamma, name of the third letter of the Greek alphabet, matching our g. In the 11th century the notes of the scale were marked by letters A to g. A string was added below, designated by the Greek gamma "Γ", as Guido of Arezzo says in his Micrologus. AI | Borrowed from Medieval Latin gamma. Doublet of gamma.【來源不同（待主人看）】 | (Nom commun 1) De gamma, nom de la troisième lettre de l’alphabet grec, qui répond à notre g. Au XIe siècle les notes de l’échelle des sons étaient indiquées par les lettres A, B, C, D, E, F, G, a, b, c, d, e, f, g, aa, bb, cc, dd. La lettre A répondait au la au-dessous de la grosse corde du violon, ou au la grave du violoncelle. On ajouta alors une corde encore au-dessous de ce la, le sol grave du violoncelle, et on la désigna par le gamma grec « Γ », pour ne pas reprendre le G ni le g. C’est Gui d’Arezzo qui le dit lui-même dans son Micrologus : In primis ponitur graecum a modernis adjunctum… Borrowed from Medieval Latin gamma. Doublet of gamma.【來源不同（待主人看）】 |

### sec（第 1959 名，adjectif）

| 欄位 | 已交付的卡 | 只用字典檔 | 加已存頁面 |
|---|---|---|---|
| 發音 1 | 真人錄音 | 真人：Fr-sec.ogg【同等】 | 真人：Fr-sec.ogg【同等】 |
| 發音 2 | 真人錄音 | 真人：LL-Q150 (fra)-DSwissK-sec.wav【同等】 | 真人：LL-Q150 (fra)-DSwissK-sec.wav【同等】 |
| 法文解釋 | （4 個）Qui a peu ou pas d’humidité.、Il est opposé à vert et frais, lorsqu’on parle des herbes, des plantes.、Dont on a évaporé les éléments humides, séché ou asséché.、(Sens figuré) Décharné ; nerveux ; osseux. | （空白）【沒有】 | （4 個）Qui a peu ou pas d’humidité.、Il est opposé à vert et frais, lorsqu’on parle des herbes, des plantes.、Dont on a évaporé les éléments humides, séché ou asséché.、(Sens figuré) Décharné ; nerveux ; osseux.【一樣】 |
| 例句 | 10 句 | 10 句【同等】 | 10 句【同等】 |
| 同義詞 | （1 個）aride | （空白）【沒有】 | （1 個）aride【一樣】 |
| 反義詞 | （4 個）moite、mouillé、onctueux、gras | （空白）【沒有】 | （4 個）moite、mouillé、onctueux、gras【一樣】 |
| 衍生詞 | （11 個，其中 4 個的英文是 AI 寫的）archisec、archi-sec、assécher、asséché、dessécher、desséché、pète-sec、sèchement、sécher、séché、sècheresse | （空白）【沒有】 | （7 個）assécher、dessécher、desséché、pète-sec、sèchement、sécher、sècheresse【比較少】 |
| 詞源 | Du latin siccus (« sec, desséché, tari, vide (en parlant d’une coupe), sobre (qui ne boit pas), insensible, indifférent ») qui aussi a donné « siccatif » en français. From Latin siccus ("dry, parched, empty (of a cup), sober, insensible, indifferent"), which also gave French siccatif. AI | Inherited from Old French sec, from Latin siccus (“dry”), from Proto-Indo-European *seyk-.【來源不同（待主人看）】 | Du latin siccus (« sec, desséché, tari, vide (en parlant d’une coupe), sobre (qui ne boit pas), insensible, indifférent ») qui aussi a donné « siccatif » en français. Inherited from Old French sec, from Latin siccus (“dry”), from Proto-Indo-European *seyk-.【來源不同（待主人看）】 |

### mail（第 1981 名，nom · masculin）

| 欄位 | 已交付的卡 | 只用字典檔 | 加已存頁面 |
|---|---|---|---|
| 發音 1 | 真人錄音 | （沒有）【沒有】 | （沒有）【沒有】 |
| 發音 2 | 真人錄音 | Piper 合成【比較少】 | Piper 合成【比較少】 |
| 法文解釋 | （4 個）Petite masse cylindrique de bois, à long manche, dont on se servait pour jouer en poussant, en chassant avec force une boule de buis.、Jeu où l’on fait usage du mail.、Lieu, l’allée où l’on joue au mail.、(Par extension) Dans quelques villes, pour désigner l… | （空白）【沒有】 | （4 個）Petite masse cylindrique de bois, à long manche, dont on se servait pour jouer en poussant, en chassant avec force une boule de buis.、Jeu où l’on fait usage du mail.、Lieu, l’allée où l’on joue au mail.、(Par extension) Dans quelques villes, pour désigner l…【一樣】 |
| 例句 | 10 句 | 10 句【同等】 | 10 句【同等】 |
| 衍生詞 | （2 個）maillet、mailloche | （1 個）maillet【比較少】 | （2 個）maillet、mailloche【一樣】 |
| 詞源 | (Nom 1) De l’ancien français mail, du latin malleus. (Nom 2) De l’anglais mall (« galerie marchande ou centre commercial »), issu lui-même après 1737 du précédent. (Nom 3) Abréviation de e-mail, de l’anglais, issu de l’anglais mail (« courrier »), lui-même de l’anglo-normand et ancien français male, qui vient du vieux-francique *malha (« sac en cuir ») par métonymie car le courrier était transporté dans des sacs en cuir. (Noun 1) From Old French mail, from Latin malleus. (Noun 2) From English mall ("shopping arcade"). (Noun 3) Short for e-mail, from English mail ("post"), from Anglo-Norman/Old French male, from Old Frankish *malha ("leather bag"), as mail was carried in leather bags. AI | Inherited from Latin malleus (“hammer”).【來源不同（待主人看）】 | (Nom 1) De l’ancien français mail, du latin malleus. (Nom 2) De l’anglais mall (« galerie marchande ou centre commercial »), issu lui-même après 1737 du précédent. (Nom 3) Abréviation de e-mail, de l’anglais, issu de l’anglais mail (« courrier »), lui-même de l’anglo-normand et ancien français male, qui vient du vieux-francique *malha (« sac en cuir ») par métonymie car le courrier était transporté dans des sacs en cuir. Inherited from Latin malleus (“hammer”).【來源不同（待主人看）】 |

### standard（第 1961 名，nom · masculin）

| 欄位 | 已交付的卡 | 只用字典檔 | 加已存頁面 |
|---|---|---|---|
| 法文解釋 | （4 個）Élément de référence, règle fixée pour définir ou évaluer un produit, une méthode de travail, une quantité à produire, le montant d’un budget.、Modèle, norme de fabrication à suivre dans la réalisation de produits en série ; ce qui est conforme à la norme.… | （空白）【沒有】 | （4 個）Élément de référence, règle fixée pour définir ou évaluer un produit, une méthode de travail, une quantité à produire, le montant d’un budget.、Modèle, norme de fabrication à suivre dans la réalisation de produits en série ; ce qui est conforme à la norme.…【一樣】 |
| 例句 | 10 句（其中 AI 寫的 7 句） | 3 句【比較少】 | 3 句【比較少】 |
| 同義詞 | （1 個）normal | （空白）【沒有】 | （空白）【沒有】 |
| 詞源 | (Nom commun) (1857) De l’anglais standard, emprunté à l’ancien français estandart, estandard (« étendard, enseigne de guerre »), probablement issu du vieux-francique *standhard (« stable, fixe »). Une autre théorie défendue par le dictionnaire d’Oxford relie l’ancien français estandart au latin médiéval standardum dérivé du verbe extendere (« étendre, déployer »). L’origine du sens « étalon de mesure ou de poids » est obscure : il est attesté dès le XIIIe siècle en anglo-français et en latin anglo-normand, absent de l’ancien français continental. À partir de cet emploi le terme a pris les sens… (Noun) (1857) From English standard, borrowed from Old French estandart ("banner, war ensign"), probably from Old Frankish *standhard ("stable, fixed"). Another theory links it to medieval Latin standardum, from extendere ("to extend"). The origin of the sense "measure standard" is obscure. AI | English standard. Doublet of étendard.【來源不同（待主人看）】 | (Nom commun) (1857) De l’anglais standard, emprunté à l’ancien français estandart, estandard (« étendard, enseigne de guerre »), probablement issu du vieux-francique *standhard (« stable, fixe »). Une autre théorie défendue par le dictionnaire d’Oxford relie l’ancien français estandart au latin médiéval standardum dérivé du verbe extendere (« étendre, déployer »). L’origine du sens « étalon de mesure ou de poids » est obscure : il est attesté dès le XIIIe siècle en anglo-français et en latin anglo-normand, absent de l’ancien français continental. À partir de cet emploi le terme a pris les sens… English standard. Doublet of étendard.【來源不同（待主人看）】 |

### paradis（第 1956 名，nom · masculin）

| 欄位 | 已交付的卡 | 只用字典檔 | 加已存頁面 |
|---|---|---|---|
| 法文解釋 | （4 個）(Bible, Religion) Jardin de délices, d’éden.、(Bible, Religion) Selon certaines religions, lieu de bonheur éternel et de délices où vont les hommes bienheureux, les âmes des justes (parfois aussi les animaux), après leur mort.、(Par extension) Lieu merveill… | （空白）【沒有】 | （4 個）(Bible, Religion) Jardin de délices, d’éden.、(Bible, Religion) Selon certaines religions, lieu de bonheur éternel et de délices où vont les hommes bienheureux, les âmes des justes (parfois aussi les animaux), après leur mort.、(Par extension) Lieu merveill…【一樣】 |
| 例句 | 10 句 | 10 句【同等】 | 10 句【同等】 |
| 同義詞 | （4 個，其中 1 個的英文是 AI 寫的）ciel、éden、poulailler、jardin d’Éden | （空白）【沒有】 | （3 個）ciel、éden、poulailler【比較少】 |
| 衍生詞 | （9 個，其中 7 個的英文是 AI 寫的）paradisiaque、paradisier、aller au paradis、arbre du paradis、coin de paradis、graine de paradis、graine de Paradis、grue de paradis、ne pas l’emporter au paradis | （5 個）paradisier、ne pas l'emporter au paradis、oiseau de paradis、paradis fiscal、graines de paradis【內容不同】 | （2 個）paradisiaque、paradisier【比較少】 |
| 詞源 | (Xe siècle) De l’ancien français paradis, qui a supplanté les formes populaires pareïs, parais et parevis – la dernière ayant donné parvis – du latin ecclésiastique paradīsus, du grec ancien παράδεισος, parádeisos (« enclos pour animaux, jardin ; paradis »), le terme fut utilisé lors de la traduction de la bible en grec pour désigner l’Éden ; le mot est lui-même issu de l’avestique 𐬞𐬀𐬌𐬭𐬌⸱𐬛𐬀𐬉𐬰𐬀, paiṛidaēza (« jardin, enclos, espace clos ») composé de paiṛi (« autour ») et de daēza (« mur ») et a été transmis en Grèce par l’intermédiaire du persan پردیس, pardêz (« jardin ; paradis »). (10th century) From Old French paradis, which replaced pareïs, parais and parevis (the last gave parvis), from ecclesiastical Latin paradīsus, from Ancient Greek parádeisos ("enclosure for animals, garden; paradise"), from Avestan pairi-daēza ("walled enclosure"), via Persian pardêz. AI | Inherited from Middle French paradis, from Old French paradis, borrowed from Latin paradīsus, from Ancient Greek παράδεισος (parádeisos), ultimately from Proto-Iranian *paridayjah. Doublet of parvis.【來源不同（待主人看）】 | (Xe siècle) De l’ancien français paradis, qui a supplanté les formes populaires pareïs, parais et parevis – la dernière ayant donné parvis – du latin ecclésiastique paradīsus, du grec ancien παράδεισος, parádeisos (« enclos pour animaux, jardin ; paradis »), le terme fut utilisé lors de la traduction de la bible en grec pour désigner l’Éden ; le mot est lui-même issu de l’avestique 𐬞𐬀𐬌𐬭𐬌⸱𐬛𐬀𐬉𐬰𐬀, paiṛidaēza (« jardin, enclos, espace clos ») composé de paiṛi (« autour ») et de daēza (« mur ») et a été transmis en Grèce par l’intermédiaire du persan پردیس, pardêz (« jardin ; paradis »). Inherited from Middle French paradis, from Old French paradis, borrowed from Latin paradīsus, from Ancient Greek παράδεισος (parádeisos), ultimately from Proto-Iranian *paridayjah. Doublet of parvis.【來源不同（待主人看）】 |

