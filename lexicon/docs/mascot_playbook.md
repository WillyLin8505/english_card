# 換主角動物的檢查清單（踩過的坑）

主人 12/14：「你现在踩的雷全部都要写到流程里面，所以我在下次不同动物的时候，应该可以套用这一次踩到的坑跟 bug」。
第一隻主角是**倉鼠**（2026-11 ～ 12 月，法文 Top 1000，卡片 #1663 #1676 #1679）。換新動物時，**從頭到尾照這份做**；
每次踩到新的坑，就把它補進這份文件（寫清楚：現象 → 原因 → 怎麼避免）。

固定的單字流程在主人待辦頁的 `flows/word-pipeline`。這份文件只管第 7 步「動畫」，還有它前後跟主角有關的部分。

---

## 通用規則：所有動物共用（主人 12/14：之後可能是海獺、企鵝、禿鷹、恐龍…）

倉鼠踩過的坑，大部分不是「倉鼠的問題」，而是「動物演人類單字」本身的問題。這裡整理成換任何動物都適用的規則。
下面第 0～10 節是倉鼠的實際紀錄和技術細節。

### 通則 0：所有規則的目的——讓角色看起來更可愛（主人 12/14）

主人：「主要是为了让角色看起来更可爱」。手指像人手會被嫌「噁心」、站著張手顯得呆板、物理錯了顯得怪，這些都是「不可愛」的原因。
有兩個做法衝突時，**選比較可愛的那個**。

可愛的共通做法，換任何動物都一樣：
- **比例**：頭大、身體小（頭約佔身高 1/3 到 1/2），四肢短而圓，整體輪廓圓滾滾的，沒有尖角。
- **臉**：眼睛大而圓、有反光點，眼睛間距寬，嘴巴小，可以加淡淡的腮紅。表情開心、好奇或專心，不要面無表情。
- **細節少**：不畫指節、指甲、爪尖、牙齒、肌肉線條。猛禽的爪子、恐龍的牙齒都收起來或畫成圓的。
- **顏色和光**：暖色、柔和，毛或羽毛蓬鬆，柔光，背景淡、不搶戲。
- **動作**：小步、輕快、有一點笨拙的可愛感（企鵝搖擺、倉鼠鼓起臉頰），不要僵直、不要像人。
- **同一隻角色**：每個字都要看得出是同一隻（同樣的顏色、比例、特徵），不能每張長得不一樣。
- **寫實的程度**：太寫實（真實的毛、真實的爪）會變得不可愛，甚至讓人不舒服。換新動物時，基準 10 字要同時試「現在的風格」和「更 Q 版的風格」兩種，讓主人挑。
  - **倉鼠定案用 Q 版（chibi，主人 12/15）**：基準 10 字三排對照（舊版／current／chibi）後主人選 chibi。`hamster.json` 的 `default_style` 是 chibi，之後的新字和重畫不加 `--style` 就是 Q 版，輸出到 `*_chibi` 資料夾；要舊風格加 `--style current`。12/15 前匯入的是 current 風格。**不全部重畫（主人 12/15）**：沒有人手的舊動畫保留；只有新字、以及之後需要重做的字才用 Q 版。
  - 新動物也一樣：設定檔寫 `default_style`，主人挑完就改這一格，不改程式。
- **35B 檢查多一題**：「這隻角色看起來可愛、友善嗎？」答 no 就不合格。

### 通則 1：先看「身體構造」，再決定牠能怎麼碰東西

每隻動物先歸類：牠用哪個部位碰東西、拿東西。分鏡只能用這些部位。

| 身體類型 | 例子 | 能怎麼拿東西 | 主要風險 |
|---|---|---|---|
| **小掌、會捧**（囓齒類） | 倉鼠、松鼠 | 用小爪拿、捧、抱（爪子合起來包住東西）、嘴叼、推 | 手指張開像人手（倉鼠的坑 1、2） |
| **掌很靈活、會抓** | 海獺、浣熊、猴子 | 雙掌抱、拿石頭敲、抱在胸前 | **最容易畫成人手**：手指、拇指的反向提示詞要最強 |
| **鰭或翅膀、不能抓** | 企鵝、海豹 | **只能用嘴叼**、用身體推、用肚子滑 | 鰭被畫成手臂拿東西；站著不動的畫面變多 |
| **爪從上面抓** | 老鷹、禿鷹、貓頭鷹 | 爪子抓住（從上方）、嘴叼、站在上面 | 翅膀被畫成手臂；看起來太兇 |
| **前肢很短或不用** | 暴龍、恐龍、狗 | 嘴叼、腳踩、頭頂、身體推 | 前肢被畫成人的手臂；體型比例；太嚇人 |

### 通則 2：分鏡照「互動階梯」由上往下挑，挑到能用的第一個就停

1. **這隻動物在牠的環境裡本來就會做的事**：企鵝滑冰、海獺浮在水上、老鷹俯衝、倉鼠鑽木屑。最自然，也最不會出錯。
2. **用嘴（或喙）叼、咬、啃、喝**：所有動物都有嘴，這是最通用的拿東西方式。
3. **用整個身體互動**：坐上去、躺在上面、鑽進去、推、頂、踩、抱住（只限會抱的）。
4. **用牠自己的肢體做牠能做的動作**：拿、捧、抱（囓齒類，主人 12/16「仓鼠可以拿东西」）、抓（海獺、鳥爪）。爪子要合起來包住東西，不要張開手指。
5. **看著、靠近、對東西有反應**：好奇地聞、驚訝地看、躲在後面。最多佔 1 成，因為動作很小（lampe 那一版就是這樣）。
6. **都不行就不做動畫**，在名單裡寫明原因。不要硬做出「站著張手」。

> 永遠不用的：手指張開像人手、看得到拇指或分開的長手指、站著揮手或張開雙手。這些換任何動物都會失敗。
> 拿東西本身可以（主人 12/16「仓鼠可以拿东西，只是手指不要张开太像人的手就好了」）：倉鼠用小爪握蠟筆、捧杯子、抱書都行，分鏡寫「holding the X in its small rounded paws」，起始圖正向寫 no spread fingers, no thumb。

### 通則 3：外觀用「牠真正的部位名稱」描述，反向提示詞每隻都要排除人手

- 正向：寫出該部位真正的樣子。
  - 「small rounded pink hamster paws, the paws may hold or hug things with the paw closed around them, no spread fingers, no thumb」（倉鼠，12/16 起）
  - 「black flippers held at its sides」（企鵝）
  - 「curved yellow talons」（老鷹）
  - 「short tiny forearms」（暴龍）
- 反向：**每隻動物都要有** human hands, fingers, thumbs, human arms, spread fingers, human-like hands。
  - 寫 `human arms`，不要只寫 `arms`：暴龍、猴子的前肢本來就是 arm，只寫 arms 會把牠的前肢也去掉，或跟正向打架（Claude 12/14 改）。
- **反向提示詞的力量很小，不能只靠它**（Claude 12/14 補，技術上的限制）：
  - LTX 影片用 cfg 1.0，**cfg 1 時反向提示詞完全不起作用**。影片的反向那一串只是寫著好看。
  - SDXL Lightning 起始圖用 cfg 2.0，反向只有一點點效果。
  - 所以外觀和物理要靠：①正向寫清楚正確的樣子（「tiny round paws held closed」比反向寫「no fingers」有用）、
    ②起始圖本來就畫對（影片會照著起始圖動）、③35B 檢查擋掉錯的。
- **12/16 起取代「藏手」：倉鼠可以拿、捧、抱東西，只要手指不張開、不像人手**（主人 12/16「仓鼠可以拿东西，只是手指不要张开太像人的手就好了」）。
  - 設定檔：`limbs_positive_paw`（爪子合起來包住東西、no spread fingers, no thumb）、`can_do`／`cannot_do`、`storyboard_rule`。
  - 第三輪的藏手寫法（下面這段）只留著做紀錄，`--hidepaws` 不再用。藏手讓 32 支看不出字義（第三輪沒過的 61 支裡最大宗），所以改回來。
- （舊，12/15–12/16 停用）**最穩的做法是根本不讓前掌出現**（Card Manager 12/15，主人看到 île：「這個手看起來還是很詭異」）：
  - 趴著、坐著時前掌收在身體下面；用嘴或整個身體互動（通則 2 的階梯）。
  - 起始圖不寫 arms/hands raised；`--hidepaws` 會把正向換成設定檔的 `limbs_positive_hidden`（前掌收在身體下面、圓圓一團），反向加 `negative_hidden`（waving、arms outstretched、visible fingers…），物理句也拿掉「掌碰著東西」。
  - 倉鼠第一輪保留的 48 個舊版裡，47 個都有人手（張開的手指、舉手、揮手、比讚）；只有 courir 沒有。
- **35B 第 8 題：前掌是不是張開的人手**，答 yes 就不合格。**12/16 起只有「手指張開、看起來像人手」才算；倉鼠爪握著、捧著、抱著東西不算**（主人 12/16）。12/15 的寫法：分開的長手指、拇指、張開的五指手掌、像人手那樣握東西（例：fraise 握草莓、appeler 舊版）。倉鼠前爪往前伸、小小的爪子、舉起或放在胸前、像倉鼠那樣捧食物都**不算**（主人 12/15「这两版其实都可以啊，是被判的太严了吧」）。題目寫「不確定就答 no」。
  - 題目字句在設定檔 `judge_human_hands`。
  - 影片除了 85 % 那一格，25 %、50 % 兩格也單獨問這一題（`judge.hands`），人手常出現在中間。
  - 踩過的坑（12/15）：要求回 JSON，35B 常常只回一個字「no」。第一次只認 JSON，把 280 個「no」全當成有人手，140 支全部判不合格。現在兩種回答都認；**新題目上線先拿 1–2 張圖看原始回答，再整批跑**。
  - 35B 人手題偏嚴（12/15）：題目寫「不確定就答 yes」，71 支判出 52 支有人手。抽 12 支看，fraise、appeler、tenir 是真人手，livre、crayon、parc、prison 只是正常前爪。**判定流程多一步：人手題沒過、且重畫也沒過的，Claude 逐支看原尺寸的 25/50/85 % 三格；沒有明顯人手指就保留（看不清不算人手）。**不能只靠 35B 的 yes 直接清空。
  - **放寬後複看（12/15）**：因人手清空的 46 字照新標準重看，35 字改用第三輪 Q 版（35B 起始圖或片段分數沒過也用，只要沒人手、看得懂字義）、9 字保留舊版、只有 sur、fin 兩字兩版都不行仍清空。**清空前一定先看 Q 版再看舊版**，兩版都不行才清空。
  - 同一天第二個坑：重跑掛在別人借用的 35B 上，借用時限（3 小時）一到 35B 被關，重跑做到一半斷掉。**補跑要自己開一段 35B（`judge.with_judge`），不要寄生在別人的時段上**；腳本要能從中斷處接著跑（`hands_fixed` 標記）。
  - 主人寧可沒有動畫，也不要詭異的手：重做還不合格的字，Animation 欄位清空。
  再加上這隻動物特有的錯誤，例如企鵝要排除 flippers used as hands、holding with flippers。
- 反向也要排除**長得很像的別種動物**，避免畫錯種：
  - 倉鼠：排除 rat、mouse、long tail
  - 企鵝：排除 puffin、duck
  - 海獺：排除 beaver、seal
  - 禿鷹：排除 hawk、chicken

### 通則 4：物理規則全部共用，加上「環境」的物理

- 共用：東西有支撐、碰到才會動、液體往下流、不穿模、不中途變大變小、腳要踩在地上或水裡。
- 環境：
  - 會飛的：要拍翅才在空中。
  - 會游的：在水面要浮著，水花往外濺。
  - 大型動物：走路時地面和周圍的東西要有反應。
- 35B 的物理題目每隻都問一樣的，只把「腳在地上」換成這隻動物對應的環境。

### 通則 5：體型比例要先定

- **小動物**（倉鼠、松鼠）：物品可以比牠大，這是正常的。
- **大動物**（恐龍）：一般物品對牠來說很小。分鏡要用「縮小版場景」，或改用牠尺度的東西（例如一整棵樹、一塊大石頭）；不然東西小到看不見，就違反「東西要大、清楚」。
- 判斷時，不要因為比例「不像真實世界」就扣分，只檢查同一支影片裡的比例有沒有前後一致。

### 通則 6：可愛、不嚇人

- 牌組是學習用的，主角要可愛、圓潤、眼睛大。
- 猛禽和恐龍特別容易畫得兇。正向加 cute, friendly, rounded，反向加 scary, sharp teeth showing, aggressive, blood。

### 通則 7：單字分類是共用的，分鏡要每隻動物重寫

- **共用、不用重做**：哪些字是具體字、抽象字、手勢字、多字詞，以及不做動畫的「抽象字名單」，跟動物無關。
- **每隻動物都要重做**：
  - 分鏡：動作不同，要整批重寫，再經過 Claude 逐字看。
  - 「這隻動物做不到」的名單：例如倉鼠能捧杯子，企鵝不行，要換成用嘴叼或改場景。

### 通則 8：每隻新動物都跑同一組「基準字」試做

- 用同一組 10 個字試做，涵蓋各種互動，這樣不同動物才能互相比較，也能一次看出這隻動物的弱點：
  - **喝**：boire（液體、低頭）
  - **吃**：manger（嘴、拿食物）
  - **拿**：prendre（抓取）
  - **細長物**：crayon（最難的抓握）
  - **大物件**：livre（翻頁、物件變形）
  - **小物件**：tasse（捧、放）
  - **開**：ouvrir（推、拉）
  - **移動**：courir（全身動作）
  - **環境**：lampe（光線、小動作）
  - **兩隻以上**：donner（一隻把東西給另一隻）
  - 固定清單在 `comfy_trial/mascots/benchmark.json`，`python ltx100.py fast --mascot <動物> --benchmark` 就跑這 10 個。
  - crayon 對大部分動物都做不到抓握，正常結果是改成「用嘴或身體推」。拿它來看這隻動物退到階梯第幾層，不是要求一定抓得住。
- 試做結果做成「上排舊主角、下排新主角」的對照縮圖給主人看，主人說 OK 才大量做。

### 通則 9：檢查題目跟著設定檔換，不改程式

- 35B／4B 的題目裡，「是不是卡通倉鼠」「掌是不是小圓粉色」都改成從設定檔帶入：「是不是卡通〈動物〉」「〈部位〉像不像〈正確樣子〉，而不是人手」。
- 「像人手」的掃描對每隻動物都要做，邊緣分數也要算進去（倉鼠的坑 8）。
- 已經做好了（Claude 12/15）：題目字句在 `mascot.py`，動物的部分在設定檔（judge_species、judge_limbs、contact_part、judge_ground）。換動物不用改 judge.py。
- **第 6 題照詞性問不同的題目**（Card Manager 12/15）：
  - 動詞：「主角真的在做這個動作嗎，不是只站著或揮手？」（設定檔 `judge_action_verb`）
  - 名詞、形容詞、地點和其他：「場景有沒有把這個字表現出來，主角有參與，不是只站在不相干的背景前？」（設定檔 `judge_action_other`）
  - 原因：倉鼠 97 字那次，不合格的 68 個裡有 63 個卡在「真的在做動作」。地點、衣服、形容詞本來就沒有大動作，用動詞的題目問會全部被擋。
  - 詞性從 scenes*.json 的 pos 欄位來；查不到的字當動詞問（比較嚴）。
- 第 7 題「看起來可愛、友善嗎」（通則 0），答 no 就不合格。

### 主角設定檔要有的欄位（`lexicon/tools/comfy_trial/mascots/<動物>.json`）

| 欄位 | 說明 | 企鵝的例子 |
|---|---|---|
| `name`／`name_zh` | 名字 | penguin／企鵝 |
| `body_type` | 通則 1 的哪一類 | flippers |
| `look` | 外觀（起始圖 STYLE 用） | round baby emperor penguin, fluffy grey down, big glossy eyes |
| `limbs_positive` | 部位真正的樣子 | small black flippers held at its sides, orange webbed feet |
| `negative_extra` | 這隻特有的反向（人手那串程式會自動加） | puffin, duck, flippers used as hands |
| `can_do` | 本來就會做的動作（通則 2 第 1～4 階） | waddle, belly-slide, swim, dive, peck, carry in beak, huddle, flap |
| `cannot_do` | 做不到的動作 | hold, grip, carry with flippers, sit on chair like a human |
| `habitat` | 環境（通則 4） | ice, snow, cold water |
| `scale` | small／medium／large（通則 5） | small |
| `crowd_word` | 多隻時用的字 | penguins |
| `judge_species`／`judge_limbs` | 35B 題目帶入用 | a cartoon penguin／small black flippers |
| `tone` | 可愛度（通則 6） | cute, friendly |

### 開始一隻新動物的固定步驟

1. 寫設定檔：照上表填，再依通則 1 和通則 3 補上反向提示詞。
2. **給主人看設定**。主人對外觀的意見寫進 `look`、`limbs_positive`、`negative_extra`。
3. 跑基準 10 字（通則 8），做對照縮圖，**主人說 OK 才繼續**。
4. Qwen 依通則 2 的階梯重寫全部具體字的分鏡，Claude 逐字看過。
5. 照第 6 節的 GPU 規則整批跑，新的合格才換。
6. 跑 `word_check.py --gate 90`，過了才匯入。
7. 這次踩到的新坑補進這份文件（通用的寫進通則，只跟這隻動物有關的寫進牠的設定檔）。

---

## 0. 開工前：先為新動物寫一份主角設定

每隻動物一份設定，換動物只換設定，不改程式。設定要有：

| 欄位 | 倉鼠的例子 | 為什麼要有 |
|---|---|---|
| 名字、外觀描述 | 圓滾滾的金黃色倉鼠、短腿 | 起始圖的提示詞要用 |
| **身體構造** | 小圓肉掌、**沒有長手指、沒有拇指** | 不寫的話，模型會畫出人手（坑 1） |
| **反向提示詞** | human hands, fingers, thumb, spread fingers… | 同上 |
| **這隻動物本來就做得到的動作** | 低頭喝、雙掌捧、坐在上面、鑽進去、聞、啃、推、躺 | 分鏡只能從這裡挑（坑 3） |
| **做不到的動作** | 握筆寫字、用工具、單手拿細長的東西 | 分鏡遇到就改寫或列成不做動畫 |
| 體型比例 | 物品可以比牠大很多 | 杯子、書比牠大是正常的，判斷時不要扣分 |

> 這張表要先給主人看過再開工。主人對外觀的意見（例如「手指太像人類、太噁心」）要寫進「身體構造」和「反向提示詞」。

## 1. 外觀：手指和手掌（坑 1、坑 2）

- **坑 1：動物的手畫成人手。** 倉鼠的第一版有長手指和拇指，主人覺得「太像人類、有點噁心」，結果舊動畫全部重掃，其中 97 個要重畫。
  - 避免方法：身體構造和反向提示詞從第一張圖就要寫好。**每批先試做 5 個字**，給主人看對照縮圖，主人說可以才放量。
- **坑 2：手指張得很開。** 主人：「手指不要張太開」。提示詞要寫「掌是合起來的、自然垂下或捧著東西」。

## 2. 物理（坑 4）

- 主人：「老鼠好像都沒有遵從物理定律」。
  - 東西要有東西撐著，不能飄在空中。
  - 喝水要低頭，碰到杯子才有喝的動作。
  - 東西不能穿過身體。
  - 影片中間物品的大小不能突然改變。livre 那一版的第 5 格書頁突然變很大，就整支作廢。
- 35B 影片檢查的問題要包含：「有沒有東西飄著、穿模、或中途變大變小」。

## 3. 動作要配合場景，而且是這隻動物做得到的（坑 3、坑 5）

- **坑 3：大部分動畫都是「站在原地、手張開，只有背景不同」**（主人 12/14 指出）。
  - 規則：「站著張手」不能超過 1 成。
  - 每個字的分鏡都要寫出「做什麼動作，碰到什麼東西」。
- **坑 5：起始圖模型（SDXL DreamShaper）不太會畫「動物用掌拿著東西」。** 15 張圖只有 1 張有碰到東西。
  - 所以分鏡優先選「不用細抓」的動作：捧、推、坐上去、鑽進去、低頭喝、啃。
  - 「握筆寫字」這類做不到的，就換一個表達方式。例如 crayon 改成在一堆彩色鉛筆上推一支筆。
  - 真的沒辦法就列進「不做動畫」，並寫明原因。
- 手勢字、抽象字（例如 bonjour、oui、besoin、société）不適合用動物演，這次 119 個裡有 22 個保留舊版（名單和原因在 `scenespaw_fix119.py` 的 SKIP）。一開始就把它們分出來。

## 4. 分鏡（坑 6）

- **坑 6：Qwen 寫的分鏡，字義常常錯。** 5 個裡只有 2 個對，例如 lampe 寫成燈泡、prendre 寫成推、livre 寫成抱大書。
  - 規則：**Qwen 寫完，Claude 要逐字看過全部的分鏡文字**（只看字不看圖，約佔每週額度 0.5 %）。改正後才進 GPU。
  - 影片照規定抽看 1/5。
- **12/22 起（#1692）分鏡改由 Claude 寫，照 `hamster.json` 的 `storyboard_recipes` 依詞性寫：**
  - 動詞：倉鼠自己在做那個動作。
  - 名詞：東西很大、很明顯，就在倉鼠旁邊或拿在小爪裡。
  - 形容詞／副詞：一個對比畫面。
  - 介詞／方位：倉鼠和一個木箱的相對位置。
- **寫完先做「可畫性預檢」（只看文字，不花 GPU）**：對照 `hamster.json` 的 `drawable`。
  - 用到 cannot 的項目（遞東西、按按鈕、細手部動作、兩個角色互動、文字、開門、手勢）就改寫成 can 的畫法。例如：donner → 倉鼠把禮物盒往前捧；ouvrir → 用頭頂開箱子蓋；lampe → 坐在亮著的檯燈下。
  - 改不了的字在 scenes 檔寫 `"no_anim": "<原因>"`，batch 會直接列進 clear.json，不畫。
  - 每批結束後，把新發現畫得出／畫不出的東西補進 `drawable`。
  - 分鏡裡不要寫 fingers、hands：`_paws()` 會把它們改成 paws。
  - **12/23 1051 批（30/38 第 1 支可用）學到的：**
    - 「摸臉、摸額頭、爪子放在葉子上」這種分鏡容易長出人手（front、vert）。改成爪子放在身側，用物件表達，例如額頭貼 OK 繃。
    - 東西要寫成「很大、很清楚」才畫得出來：papier（紙）、télé（電視）、accident（撞壞的車）第一次都沒畫出來。
    - 「大笑」容易畫成像受到驚嚇：寫成「瞇眼笑」。
    - 「丟東西」最後一格會糊掉。

- **坑 15：構圖和姿勢千篇一律（主人 12/23 看 1051 總表：「老鼠都直溜溜地站在畫面正中間，初始動作也都一樣，略顯呆板」）。**
  - 原因：
    - 分鏡只寫「a hamster …」，沒寫構圖、鏡位、起始姿勢，SDXL 就畫出正面、置中、站著的吉祥物。
    - 風格裡又有 full body；影片 TAIL 寫 smooth natural motion，動作自然就小。
    - `_one_action()` 還會把動作切到只剩第一句。
  - 規則：
    - 每個分鏡從 `hamster.json` 的 `composition` 各選一項：鏡位、位置、起始姿勢。三項寫在 scene 最前面，也存成 shot／place／pose 欄位。
    - 同一批裡，同一種組合不超過 20 %；「正面、置中、站著」最多 10 %。`batch.py` 開跑前用 `composition_check` 檢查，不合格就以 exit 13 退回分鏡。
    - action 要寫全身或跨過畫面的大動作，例如跑過去、跳上去、滾過去、撲上去、舉過頭。物件可以佔滿畫面，倉鼠可以畫小。
    - 有 shot 欄位的分鏡，`pair()` 不再把動作切成只剩一句。
    - TAIL 改成 energetic, large clear movement（`hamster.json` 的 motion_tail）。起始圖的反向提示加上「置中、對稱、正面、吉祥物站姿」（`still_neg_extra`）。
    - 判圖加題：起始圖 D、影片 Q9，「是不是又是正面置中直立、只動一點」，是的話算不過。
  - 對照：`cmp_stiff.py` 拿 8 個字比舊和新（`out2/ltxcmp_paw_chibi/old_vs_new.jpg`）。
  - 第 1 輪（只加構圖字）：SDXL 不理構圖字，動作變大約一半，位置幾乎沒變。
  - 第 2 輪（1216 寬圖依位置裁成 832、姿勢字放前面、拿掉 full body 和大頭字）：位置變了，但倉鼠變大被裁（soldat 看不到制服），遠景不遠，Q 版感沒了（偏寫實），tirer／chaud／soldat 意思變弱。
  - **第 3 輪（12/23，`cmp3.py`，主人選「繼續修第 2 輪」）有效寫法：**
    - 只有 close 鏡位才裁切。其他鏡位整張寬圖縮小：wide 或 far_right 縮到寬 640，其他縮到寬 960，再依 place 裁兩側。空出來的上下（和兩側）用 SDXL 補背景（`ltx100._outpaint`：SetLatentNoiseMask，denoise 0.9，先用模糊拉伸的原圖當底）。保留區要內縮 16 px、羽化 10 px，內縮 6 px／羽化 4 px 會留下接縫。倉鼠真的變小，全身和制服都看得到。
    - Q 版感靠的是「very big round head on a small round body」這句頭身比。同一個 seed 下，A（整串風格字放在姿勢字後面）和 B（只拿掉 full body）畫出來幾乎一樣，所以 full body 有沒有都沒差。頭身比那句不能拿掉。
    - 只寫 `(side profile of:1.3)` 時，8 張全都轉向鏡頭。要再加身體方向的權重字（`VIEW_W`）：side 加 `(in profile facing right, body turned sideways:1.4)`，behind 加 `(back view, facing away from the camera, back of the head:1.5)`。加了以後 soldat、château、mur、approcher 都轉開了。three_quarter 和 low 還是常常正面，分鏡優先用 side 或 behind。
    - 意思：tirer 要寫「繩子掛在肩上（`(pulling a rope over its shoulder:1.3)`）、拉在身後的車」，否則會畫成往前推小車或滑板。chaud 不要放冰淇淋（會變成在吃東西），寫紅臉、太陽、大葉子（汗珠權重寫太重會變黃斑，見下面 3b）。寫「躲在花盆後面」時，花盆會長出一張臉，改成空地或草地。cuisine 用 crouch 不用 climb，避免雙手張開。
    - 起始圖第一張（seed 301）過 2/8，換 seed 加改分鏡後（302／303）8/8。
    - 影片可用 4/8：mur、cuisine、tirer、approcher 可用。LTX 會把起始圖轉回正面（soldat、château）、讓倉鼠張開雙手（soldat）、把鏡頭推成大頭特寫（chaud）。
    - 3b（seed 2）：影片提示加 `KEEP_VIEW`（保持側面或背面、不轉向鏡頭）和 `KEEP_CAM`（不推近），反向提示加 `VNEG_VIEW`（轉正面、張手、推近）。
      - 推近有效：chaud 不再變大頭。
      - 背面保持住了：château 救回，不再多一隻倉鼠，但雙手舉起來。
      - soldat 照樣轉正面張手。tribunal 寫「拿起法槌敲」時，雙手張開，法槌從旁邊飛進來。
      - 結論：寫了保持朝向，LTX 2B 也只有一部分會聽。分鏡少用「雙爪舉東西」「行軍走過畫面」這種容易變成正面張手的動作；做不出來的就交給 seed 2 和判圖擋掉，不要硬救。
    - 起始圖判圖加 E 題（`batch.START_Q`）：毛色和臉要像同一隻 Q 版吉祥物（金黃毛、白肚、大圓頭、大黑眼、閉嘴），不可以有黃斑或怪花紋、大張嘴、寫實倉鼠。chaud 的汗珠寫太重（`dripping with sweat:1.4`）會變成滿身黃斑、張大嘴。
    - **1201 批（12/23）補背景的坑：**
      - 縮小的圖下面留空白時，補背景會把倉鼠下半身補成人腿穿鞋、裙子，或機器下面多一個娃娃（palais、jardin、arme、machine）。現在縮小圖一律貼齊底部（`PLACE_Y_DEFAULT = 1.0`），只補上方。
      - 補背景的提示詞帶著 Q 版角色字（adorable chibi、big round head、huge eyes）時，上方會補出一張 Q 版女孩臉（machine、jardin）。補背景只寫背景字，反向提示加 girl／face／head／doll／person。
      - 這兩個都是程式的錯，害 machine、jardin、palais 多畫了 1～2 次。machine 和 jardin 仍然在 3 次內沒過，算 no_anim。
    - 1201 批起始圖一次過只有 14/34（41 %）。最常見的失敗：
      - three_quarter、low 鏡位還是正面置中（acteur、danse、monter、cerveau）。改成 side 或 behind 才轉開。
      - 道具沒畫出來（鬧鐘、小船、引擎、腦模型、窗簾按鈕）。道具要加權重，例如 `(a big red alarm clock:1.3)`。
      - 動物配角畫成一顆卡通馬頭（cheval）。
      - 寫「開車」會畫成大倉鼠配小玩具車（auto）。
    - 寫分鏡時鏡位優先用 side 或 behind。three_quarter、low 只留給一定要正面才看得懂的字。
    - 1201 批影片：seed 1 過 9/24，seed 2 救回 2/15，最後可用 11/24（46 %），佔 41 字 27 %，遠低於 1051 批（92 %）。影片失敗的主因：
      - 幾乎不動（écran、bâtiment、danser、joie、tourner 的滾輪不轉、agriculture 的拖拉機不動）。
      - 分鏡要的那一下沒做到（salon 沒跳上沙發、lac 沒跳上船、ajouter 的草莓沒進碗、construire 沒推積木）。
      - 走向鏡頭變大頭（palais、arme）。
      - 配角憑空出現（docteur 的熊）。
      - 結論：「推、跳上某物、把東西放進去」這種有目標物的動作，LTX 2B 多半做不到；它只會做原地小動作或走一段。
    - 1201b（12/23，1201 沒過的 23 字改寫成「走過、轉身走開、跳一下、轉圈、探頭、低頭聞」）：可用 9/23（39 %），沒有比 1201 好。
      - 重用起始圖的 11 字，影片可用 4 字。
      - 兩張挑一張的 10 字：起始圖第一輪過 8/10，比 1201 單張的 41 % 好很多；影片可用 5/9。
      - 影片還是常見原地張手、倉鼠消失或變形、走向鏡頭、車衝向鏡頭、多一隻倉鼠。
      - 結論：問題不在分鏡動作，是 LTX 2B 加上「偏離中央、側面或背面、縮小」的起始圖，可用率就掉到四成左右；1051 那種置中、近景、小動作可以到九成。
      - 兩張挑一張對起始圖有效，可以當預設。
    - 1351t 小測試（12/23，1351 前 12 字）：不縮小（`--noshrink`，每個鏡位都照位置裁切，倉鼠保持大），起始圖兩張挑一張（現在是預設，`--one-still` 可以關掉），影片只寫原地小動作。
      - 起始圖第一輪過 8/12，最後 10/12。conduire 每次都畫成倉鼠旁邊放一台玩具車，dormir 每次都睜著眼睛。
      - 影片可用 7/12（58 %），佔做了影片的 10 字 70 %，比縮小構圖的四成好。
      - 失敗的是要「倒下、滑倒」的字（chute、chuter）和 champion（又變成正面張手）。
      - 影片判圖加 Q10：倉鼠全程要在畫面裡，而且看得清楚（Manager 抽查 1201b 時發現 auto 看不到倉鼠、salon 快走出畫面）。
    - 73 格對 49 格（12/23，1201 已過的 8 字，同一張起始圖、同一個 seed）：49 格每支 10.8 秒、73 格 16.7 秒，省 35 %；但可用數 49 格 2/8、73 格 5/8（héros 飛出畫面、star 不動、collège 書包消失）。維持 73 格。
    - 側面 profile 容易畫成寫實倉鼠，所以 lead 寫成 `a (cute chibi:1.3) hamster`。chaud 改成低角度趴著、紅臉、太陽、大葉子，不寫汗珠；溫度計畫不出來。
    - **12/24 用 1351t 寫法跑完 1351～2000（`scenes_noshrink_src.py`，五批：1351r、1501、1651、1801、1951）：**
      - 指令固定是 `ltx100.py batch --set <批> --paw --style chibi --noshrink`，判完再跑同一行。判定用 `judge_write.py <批> start|video <檔>` 寫入。
      - 可以同時開兩三批：一批等 Claude 判圖時，下一批用 `out2/comfy.lock` 排隊畫圖，GPU 不會空著。
      - 結果（做了影片的字裡可用的比例）：1351r 24/27、1501 16/18、1651 16/20、1801 26/28、1951 7/7，合計 89/100，每批都在 80 % 以上；起始圖第一輪就過約 85 %。
      - 鏡位只用 side、behind、close 三種，沒有再出現「正面置中」被退的情形。
      - 起始圖三次都畫不出來的類型，下次直接列 no_anim 或換畫法：
        - 「痛、睡著」這種要靠表情的（douleur、sommeil、之前的 dormir）：眼睛永遠睜開。
        - 影子（ombre）、一堆東西（tas：只會散在地上）。
        - 倉鼠旁邊放「裝著另一隻動物的容器」（poisson：倉鼠跑進魚缸，魚在外面）。
        - 提示詞裡有 crown（樹冠）會在頭上畫皇冠（arbre）；有 tooth model 會畫出有臉的牙齒角色（dent）。
        - 小物件配「next to」容易多畫一隻倉鼠（huile、portable）。
        - 「另一隻小動物」和倉鼠同框時，倉鼠會被畫成那隻動物（oiseau 第一輪變成鳥）。要寫 `a furry golden hamster without wings` 並把動物放在地上。
      - 影片兩支都沒過的類型：
        - 道具要被「拿著吃」的近景（glace）：冰淇淋飄在身前、張手。
        - 從洞裡探頭（trou）：倉鼠整隻跑出畫面。動作不要寫「縮回去再出來」。
        - 站姿加華麗衣服（princesse、aventure）：會張手或走出畫面。
        - 單一小道具站在桌上（portable、bloc）：LTX 會憑空多畫東西（白柱、第二隻倉鼠）。
      - 軍階（commandant、lieutenant、colonel）、要兩個角色的字（voisin、copain、pote、invité、épouser、baiser）、人的身體部位（doigt、jambe、lèvre）在分鏡階段就列 no_anim。
      - D 槽當天只剩 4～7 GB；一批約用 0.3～0.7 GB，ComfyUI 的 output 資料夾已累積 12 GB 舊檔沒清（坑 10）。

## 5. 檢查員（35B）的限制（坑 7、坑 8）

- **坑 7：35B 檢查起始圖太嚴，15 張 0 張通過**，等於擋不了什麼，還花掉約 22 % 的時間。
  - 改成用已經在跑的 4B 從 3 張裡挑最好的（12/14 決定，先跟 35B 比較 10 字，確認沒有變差才換）。
- **坑 8：35B 掃「像人手」時漏掉很多。** 它只標出 17 個明顯的，但 1 分的 102 個裡也有很多手張開的。
  - 規則：自動掃描的「邊緣分數」也要算進去，並抽看縮圖確認。不要只信最高分那一堆。

## 6. 跑 GPU 的規則（坑 9、坑 10）

- 顯示卡只有 8 GB，一次只放得下一個大模型（4B／SDXL／LTX／35B）。
  - 每換一次要 25～60 秒，所以**每個階段一次跑完全部的字**：全部起始圖 → 全部檢查 → 全部影片 → 全部檢查 → 不合格的第二輪。整批只換 6 次模型。
  - 每次換完都要把 App 用的 4B 恢復。
- **坑 9：12/14 21:34 整批在第 75 張起始圖時被中斷**（可能是記憶體上限）。
  - 程式要能從中斷的地方接著跑，而且中斷後要自動把 4B 恢復。
- **12/16 起的預設流程（#1688，主人「再優化五十趴」，A/B 見 `ab_speed.py`、`strip_test.py`）**：
  1. `ltx100.py fast`：每字只畫 1 張起始圖（seed 301），**不用 4B 排序**。3 張加排序並沒有挑到比較好的片段：第三輪用第 1 張的字可用 65 %、4B 改挑的 72 %，基準 10 字 B0 可用 7 個，A 是 6 個。`--stills3` 可以換回舊做法。
  2. 第 1 支影片（73 格 @24 fps，不改成 12 fps：12 fps 每支只快 23 %，基準 10 字可用從 6 掉到 5）。
  3. 35B 一次看三格：25/50/85 % 拼成一張，問一次。和 Claude 的一致度是 76／111，逐格問是 75／111；每支 12.5 秒，逐格 17.2 秒。`--perframe` 可以換回逐格。
  4. **Claude 複看在第 1 支判完之後、第 2 支之前**：
     - 看 `review.json` 列出的 35B 沒過的字（25/50/85 % 三格、放寬標準），可用的寫進 `claude_pick.json` {字: 1}。
     - 35B 通過的也要快看一張總表：一次看三格時，35B 給過但 Claude 不要的有 9／111 支。
  5. 只有 Claude 仍不能用的字跑 `ltx100.py seed2 <字>`。第 2 支同樣先 35B，沒過的再給 Claude 看。
  - 預估 81 字：128.7 分 → 約 64 分（−50 %），不含 Claude 看圖的時間。
- **12/22 起（#1692）的預設流程：一個指令 `ltx100.py batch --set <set> --paw --style chibi [字…]`，35B 不再判影片，改由 Claude 判：**
  1. 預檢：可用 RAM ≥ 20 GB、VRAM 空 ≥ 1.5 GB、GPU < 80 %。不夠就每分鐘寫一行 log 等，最多等 60 分鐘，之後以 exit 11 結束，不硬跑。
  2. 一次 ComfyUI：整批起始圖（每字 1 張）加整批第 1 支影片，編碼在 CPU 同時做。
  3. 每字拼成三格圖 `3f/<字>_3f.jpg`（25/50/85 %），再寫 `review_sheet.jpg` 和 `judge_todo.json`，然後以 exit 10 結束。
     - Claude session 用子代理（Sonnet）判，一張圖一個字，問 Q1、Q6、Q7、Q8，手的標準照 hamster.json。
     - 結果寫進 `claude_judge.json` {字: {ok, why, seed}}，然後再跑同一個指令。
  4. 只有沒過的字再開一次 ComfyUI 畫第 2 支，然後同樣拼圖、Claude 判。
  5. 編碼後寫 `delivery/`：guid_animation.json、media/、clear.json、review_sheet.jpg、stats.json。這個格式固定不再改，Card Manager 用 import_delivery.py 匯入。
  - 每批只換兩次模型。`--judge35b` 可以換回 35B 判。
  - with_comfy 和 with_judge 結束後，只恢復「開始前原本的樣子」：4B 原本是關的就不開，Qwen 原本暫停就不解除。
  - **坑 9c（12/22）**：可用 RAM 被別的專案的 dev 伺服器吃掉約 17 GB，所以要有預檢等待，不能硬跑。
- **坑 9b：35B 判到一半被系統關掉**（12/15 13:28、12/16 08:08，各跑了 10～20 分鐘後）。
  - llama-server 的 log 停在處理中，沒有錯誤訊息；當時 RAM 98 %，平常不開 35B 時 commit 就已經 76／96 GB，35B 一開就頂到上限。
  - 判定每支存一次檔，所以重跑會從斷掉的地方接著判。腳本每一步要包重試（最多 3 次、間隔 30 秒），不要讓整串停下來。
  - 開 35B 前先看 commit 用量；超過 75 % 時，先關掉不用的大程式再開。
- **坑 10：硬碟快滿**（12/14 D 槽 96 %、C 槽 88 %）。
  - 開大批之前先看剩多少空間，中間檔案（keys、試做圖）跑完就清掉。
- GPU 守在 80 % 以下；GPU_SUSPEND 不可以打開（會讓顯示卡驅動當機、筆電關機，0x116）。
- 一字約 2.4～3.2 分鐘；100 字約 4～5 小時，排在晚上跑。

## 7. 替換和匯入（坑 11、坑 12）

- **新的合格才換，不合格就保留舊的**，並列出原因。重畫永遠不能讓牌組變差。
- **坑 11：寫入 Anki 時 Anki 還沒完全關掉。**
  - 寫入前先關 Anki，等程式真的結束（用迴圈檢查）。還開著就停手。
  - 寫入前要備份 collection。
  - 用 GUID 更新，前後比對學習統計（卡片數、間隔、到期、複習次數、revlog），不能動到學習進度。
- **坑 12：篩選牌組用牌組名稱搜尋找不到**（名稱裡有全形括號）。改用 note type 搜尋：`"note:French Top (layout A)" Animation:_*`。
- 匯入之前一定要跑 `python lexicon/tools/deck/word_check.py --gate 90`。動畫通過率要算「需要動畫的字」。
- **坑 13（12/22 基準測試）：重做沒過的字被 clear.json 清掉了原本合格的動畫**（ouvrir、donner），從備份還原才救回來。
  規則就是上面第一條：不合格就保留舊的。現在 `batch.py` 的 clear 項目帶 `keep_existing: true`，`import_delivery.py` 遇到
  卡上已有動畫就跳過（印 kept_existing_animation）；真的要清（像 #1679 人手）要在項目上寫 `"force": true`。
- **坑 14（12/22）：guid 用 lemma 代替**（boire、prendre、courir 沒有 guid 就寫字本身），匯入時對不到卡、動畫沒進去。
  guid 永遠是 `frt` + sha1(lemma)[:12]，`batch.py` 找不到就自己算；`import_delivery.py` 對不到會印 WARNING。

## 8. 給主人看的方式

- 每次試做都要做「上排舊版、下排新版」的對照縮圖，一張圖看完。
- 新動畫另外放一個「動畫驗收」篩選牌組，主人看完可以刪掉。
- 問主人的時候，建議的選項放第一個；要下載大檔（模型）一定要先問。

## 9. 技術細節（照抄可用；12/14 補，Claude · 影片 GIF）

程式都在 `lexicon/tools/comfy_trial/`：`ltx100.py`（整條流程）、`pipeline.py`（ComfyUI 與換模型）、`judge.py`（35B／4B 題目）、
`video_test.py`（LTX、Wan 的 graph）、`shrink.py`（縮檔）、`anim_registry.py`（哪一版動畫算數）、`qwen_story.py`（Qwen 寫分鏡）、
`hands_scan.py`（舊動畫掃人手）、`compare_rank.py`（4B 和 35B 挑圖比較）。牌組那端是 `lexicon/tools/deck/add_anim.py`、`word_check.py`。

### 9.1 模型和參數

| 步驟 | 模型 | 參數 |
|---|---|---|
| 起始圖 | SDXL `DreamShaperXL_Lightning-SFW` | 832×624、6 steps、cfg 2.0、dpmpp_sde／karras；seed 301（`--paw` 時 301／302／303 三張） |
| 影片 | LTX-Video `ltxv-2b-0.9.8-distilled-fp8` | 512×384、73 格（24 fps，3 秒）、8 steps、cfg 1.0、euler_ancestral／linear_quadratic；seed 1，不合格才跑 seed 2 |
| 影片（備用） | Wan 2.2 `wan2.2_ti2v_5B_fp16`（**已下載**） | 640×480、49 格、20 steps；12/7 測：每段 155～199 秒（LTX 約 45 秒），8 GB 跑得動 |
| 影片檢查 | 35B（:8793） | 只看影片 85 % 位置的**一格**；temperature 0、不開 thinking |
| 挑起始圖 | 4B（:8790，App 也在用） | 經 `lexicon/tools/model_gate.py` 呼叫，照 TAGGER_GPU_DUTY 節流 |
| 縮檔 | `shrink.py` | 每檔上限 350 KB，先降品質再降格數；WebP 比 GIF 小一半、看不出差別 |

### 9.2 提示詞（倉鼠版，換動物時照這個結構改）

- **起始圖正向**：`<分鏡的 scene>, the objects big and clearly visible. ` + STYLE。
  STYLE = soft 3D animated film still, adorable fluffy golden hamster with realistic soft fur and long whiskers, big glossy black eyes,
  pink nose, **tiny round pink hamster paws held closed with no visible fingers, feet standing firmly on the ground, objects resting
  on surfaces, realistic gravity**, white belly, full body, warm natural sunlight, shallow depth of field, softly blurred real background。
  - **場景要放在最前面**：12/8 把風格放前面，SDXL 畫出正面吉祥物、道具都不見了。
- **起始圖反向**：flat illustration, 2D, line art, outlines, anime, vector, cel shading, cat, dog, rat, mouse, long tail, scary, abstract,
  text, letters, watermark, deformed, extra limbs, extra fingers, extra hamster, blurry subject, tiny objects, **human hands, fingers,
  long fingers, spread fingers, open paws, knuckles, human-like hands, thumbs, floating objects, levitating, clipping, morphing,
  objects passing through, floating hamster, sliding**。
  - 畫面要多隻倉鼠的字（分鏡裡有 two／hamsters／crowd／another…），反向要拿掉 `extra hamster`（程式裡的 CROWD）。
- **影片正向**：分鏡的 action + TAIL。TAIL = The paws touch the object the whole time it moves; it never floats, passes through anything,
  appears, disappears or changes shape; liquids pour downward; the feet stay on the ground. The camera is static. Soft 3D animation,
  smooth natural motion。
- **影片反向**：blurry, distorted, deformed, extra limbs, morphing, text, watermark, camera shake, static image, no motion ＋ 上面粗體那串。

### 9.3 35B／4B 的題目（`judge.py`）

- **影片檢查**（每題只答 yes／no，12/7 試過 0～10 分，結果前後不一致）：先用 5～10 字描述畫面，再答
  Q1 有沒有清楚演出〈check〉、Q2 背景是不是簡單真實、Q3 主角是不是卡通倉鼠、Q4 掌是不是小圓粉色（不是人手）、
  Q5 是否符合物理、Q6 是否真的在做事（不是站著或揮手）。Q1、Q3～Q6 有一題 no 就不合格。
- **起始圖檢查**（QS，S1～S6）：有沒有演出〈check〉且動作已經在進行、掌有沒有碰到東西、東西是否完整可辨識、
  是否只是站著張手、掌像不像人手、有沒有東西飄著或穿模。S1～S3 要 yes、S4～S6 要 no，算 0～6 分。
- **舊動畫掃人手**（`hands_scan.py`）：影片 25 %、50 %、85 % 三格並排成一張，一次問 0～10 分。

### 9.4 試過、沒用的做法

| 做法 | 結果 | 結論 |
|---|---|---|
| AnimateDiff／SDXL 關鍵格（12/7） | 演不出「喝水」 | 改用圖生影片（LTX） |
| 分鏡寫「雙掌抓住鉛筆、筆尖在紙上」 | SDXL 還是畫成站在東西旁邊 | 起始圖模型畫不出抓握，分鏡不要用抓握 |
| 起始圖直接畫「動作進行中」（第二次試做） | 5 字 2 個變好 | 有幫助但不夠，要配合「動物本來會做的動作」 |
| 35B 檢查起始圖 | 15 張 0 張通過 | 擋不了什麼，改成只挑 3 張裡最好的 |
| 只用「影片提示詞」寫物理規則 | LTX 照樣讓杯子浮起來變大 | 物理要靠起始圖本來就正確，加上 35B 檢查 |
| 一個 prompt 放兩個 sampler | RAM 不夠時每段 250～380 秒 | 一段影片一個 prompt（約 45 秒） |
| 35B 只看一格 | 中間變形（livre 第 5 格書頁變大）看不到 | Claude 抽看時要看 6 格縮圖，不能只信 35B |

### 9.5 中斷和接著跑（resume）

- 每一步都看「檔案在不在」決定要不要做：`start/<字>_s<0-2>.png`、`stillcheck.json`、`clip/<字>_<seed>.gif`、
  `clipjudge35.json`、`finals.json`。中斷後**同一個指令再跑一次**就會接著做。
- 要整批重做：把 `out2/ltx<set>_paw/` 整個搬到 `%TEMP%`（不要刪），再跑。
- **坑 13：手動停掉正在換模型的程式**（TaskStop、殺 process），收尾不會執行：4B 停著、Grokbot／Qwen 暫停、guard 開著。
  - 避免：停掉後一定要跑恢復（`pipeline.n.start_4b()`、`n.wait(8790)`、`n.guard(False)`、resume Qwen 和 Grokbot），
    再用 `curl :8790/health` 確認。恢復 Grokbot 前先確認不是主人自己暫停的。
- **坑 14：用 `&` 丟到背景的指令**不會通知跑完，而且收不到結束碼；一律用工具的背景執行，log 用 `>>` 接著寫。
- **坑 15：ComfyUI 輸入檔名有法文重音會當掉**（12/7 année）。檔名只用 ASCII，再加字的 hash 避免兩個字撞名。

### 9.6 檔案大小和牌組

- 321 個 WebP 共 67.5 MB（平均約 210 KB）；含動畫的整副 apkg 約 228 MB。
- 動畫欄位值：`<img src="frtop_anim_<sha1(字)前 12 碼>.webp"><span class="aib">AI</span>`，版型在 `<hr id=answer>` 後面加
  `{{#Animation}}…{{/Animation}}`。
- **坑 16：交付整副 apkg 會蓋掉主人 Anki 裡較新的欄位**（例如 Audio2、後補的例句只在主人的 Anki 裡）。
  - 避免：交付「GUID → Animation 欄位值」清單（`guid_animation.json`）加 media 資料夾，只寫 Animation 欄。
- **坑 17：不做動畫的名單漏了多字詞**（parce que、afin de、quant à），word_check 就把它們算成「缺動畫」。
  名單在 `words200_selection.json`（skipped）和 `words_rest_skipped.json`。
- `anim_registry.py`：後面的批次合格會蓋掉前面的；每批 Claude 推翻 35B 的結果記在 `REVIEW[批次]`（ok／no）。

## 10. 其他不是動畫、但換主角時也會碰到的

- 推廣網站的主角在 `docs/deck_landing/config/site.js`，換動物只改設定。動畫牆改完要重跑 `lexicon/tools/promo/build_landing_samples.py`。
- 發音：第二段錄音不一定都是真人錄音（12/14：611 Wikimedia、339 其他、50 Piper 合成）。對外說明要照實寫。
- 發音檢查（`pron_check.py`）：先用 small 模型聽全部，有疑問的再用 large-v3-turbo 複聽。很短的字（à、en、on、ce）辨識本來就不準，不算錯。

- **收尾（12/22 主人「清掉」）**：每批 delivery 匯入 Anki 之後，out2/<set>/start、clip 和頂層的舊 GIF/PNG 都是可重做的中間檔，可以刪；留 *.json、final/*.webp、delivery/。12/22 一次清了 4,067 檔 10.7 GB（11 GB → 447 MB）。先列清單（out2_cleanup_list 的方式）再刪，別直接刪整個資料夾。

## 抽象字靜態圖（12/25 試作，卡 #1713，`tools/comfy_trial/abstract20.py`）

20 個抽象字只畫 SDXL 靜態圖、不做影片：A 疊字／符號 6/7、B 情境圖 7/9、C 對比圖 3/4，合計 16/20。每張 SDXL 約 14 秒（含 GPU 80 % 的休息），疊字和拼圖用 PIL，不到 1 秒。成品在 `out2/abstract20/`（`review_sheet.jpg`、`stats.json`）。

- **數字、符號、算式一律用 PIL 貼上**（白底圓角牌，放在離倉鼠遠的上角），不讓模型畫字；黑板上模型自己畫的字是亂碼，裁掉或蓋掉。
- **模型不會數數**：「四顆蘋果」畫了 3 次是 3、4、5 顆。小數字（2～9）別畫「剛好 N 個東西」，改成「一堆東西＋數字牌」會矛盾，所以小數字要嘛只放一個東西加數字牌，要嘛不配圖。大數字（20、100、1000）畫「一大堆」就可以。
- **兩個角色「一起做一件事」畫不出來**（aider：並排坐、坐進南瓜、坐進箱子，3 次都失敗）；兩個角色只能「待在一起」（paix：倉鼠和小貓）。寫大型動物時倉鼠會消失（confiance 第一次畫成兩隻小狗）。
- **人的手、打翻的液體會把畫風拉成寫實倉鼠**（confiance、problème）。可用，但和其他卡的 Q 版不一致。
- **情緒字只靠表情不夠**（honte 只有臉紅，像可愛）；情境圖要有一個看得出原因的東西在畫面裡。
- **對比圖每格只有半張寬**：從 4:3 圖中間裁一半，旁邊的道具會被切掉（essentiel 的麵包和水不見了）。對比圖的分鏡要寫「道具在倉鼠正前方或頭上」，或直接用直式（416×624）畫每一格。重點那格加粗框、另一格淡化，勾叉用線條畫。
- 成品 480×360（動畫是 240×180）：數字牌在 240 寬會太小，靜態圖用兩倍尺寸。

## 坑 18：驗收只看第一格和最後一格，會漏掉中途的變形（12/25，主人發現）

主人看短影片時指出「巧克力那支有三隻手」「物理和倉鼠風格都和之前不一樣」。Manager 12/25 把 12/23–24 新寫法
（近景、不縮小、原地小動作）交付的 116 個動畫每支取 6 格重看，38 個有明顯瑕疵（清單和原因在
`out2/audit1225_marked/delivery/audit.json`），已在卡片上標「未過審」。當時的判定是 89/100 可用，實際約三分之二。

- 常見瑕疵：倉鼠中途變成另一隻（Q 版變寫實、毛色變）、走出或飛出畫面、多出手或爪子、手上的東西浮空或變多、身體糊成一團。
- 原因：近景讓倉鼠佔畫面變大，LTX 一動就容易把整隻重畫；審查表和 Manager 抽查都只看頭尾兩格，中間的變形看不到。
- **規則**：判定和 Manager 驗收都要看每支至少 6 格的連續條（`/tmp` 不留；做法見 audit 腳本的作法：每支平均取 6 格拼成一列）。
  多一題「從頭到尾是同一隻倉鼠、手腳數量正確、東西沒有浮空或變多」，不是就不合格。
- **對外素材（短影片、推廣頁、免費版）只用逐格看過的動畫**，不能直接拿「已交付」的來用。
- **主人 12/25 決定「改回之前的」**：之後的動畫回到 12/23 之前的畫法（和前 1000 字同一隻小小的 Q 版倉鼠、不放大成近景）。
  12/23 的「近景＋不縮小＋變化構圖」寫法（坑 15）停用；一致比變化重要。要再改構圖先問主人。

## 抽象字靜態圖放大（12/25，卡 #1717，`tools/comfy_trial/static_batch.py`、`abstract_plan_src.py`）

A 疊字 151 張可用 150；B 情境圖 189 張第一輪約 77 % 過關。新坑：

- **靜態圖也用 12/23 之前的畫法**（`--paw --style chibi`，不加 `--noshrink`；分鏡只寫 scene / action / check，不寫 shot / place / pose）。
  一開始用近景寫法畫，和牌組裡的動畫不是同一隻，全部作廢重畫。審查表第一列放 12/23 之前的動畫起始圖當對照（`REFS`）。
- **毛色跑掉（變白、變粉、花斑、黑耳）**：提示詞寫「a golden orange hamster」、背景寫「plain background」幾乎都救得回來。
  背景越複雜（森林、城堡、足球場）越容易變白。
- **道具把倉鼠吃掉**：大的透明或中空道具（放大鏡、玻璃罐、時鐘、腦模型、首飾盒）會把倉鼠畫進去；寫「next to / standing beside」並把權重降到 1.3。
- **道具取代倉鼠**：絨毛玩具類（搖搖馬、泰迪熊）整張只剩玩具。改成硬質玩具，或讓倉鼠手上拿別的東西。
- **「一排 N 個」「很多個」的提示會多畫一隻倉鼠或畫成全部一樣**（一排青蘋果裡一顆紅的 → 全青）。
- **位置詞畫不準**：「under the table」畫成站在桌子旁邊，「on top of a mushroom」畫成躲在蘑菇下。要寫「the table top right above its head」這類更死的描述，再不行就放掉。
- **尾巴**：行李箱、卷軸、水管旁邊常多一條松鼠尾巴，判圖要看倉鼠身後。
- **只寫情緒或抽象動作的分鏡等於沒畫**（aventure、lourd、bloc、portable 沿用舊動畫分鏡，靜態圖只是一隻倉鼠）：靜態圖一定要有一個看得到的道具。
- 數字、符號一律 PIL 貼上去。字型：Arial Bold；U+2000 以上（分數、≈ ≠ € −）用 Segoe UI Bold；箭頭和 ♪ ⚡ ✓ ✗ 用 Segoe UI Symbol 加描邊，否則變方框。
- 舊批次的起始圖會被清掉，「沿用某批分鏡」要用文字重畫，不能指望檔案還在。
- 要中途停掉正在畫的批次：把該批的 `work` 資料夾改名，`save_still` 丟例外，`with_comfy` 的 finally 會把 ComfyUI 關掉並還原。
- `static_batch.py <set> retry` 只登記重畫（次數、改寫的分鏡），之後還要再跑一次 `draw` 才會真的畫。

## 舊畫法重做未過審動畫（12/25，卡 #1721，`scenes1721_src.py`、`strip6.py`）

38 個字：26 支過（第一版 19、第二版 7），12 個放掉。全部用 6 格連續條判（`python strip6.py <set> <seed>`）。

- **「低頭、聞、往下看、鞠躬」的動作會讓 LTX 在最後兩格把倉鼠重畫成寫實的**（第一版 35 支有 16 支這樣）。
  動作改成「眨眼、歪頭、抬頭看」之後第二版 16 支救回 7 支。baisser（低下）這種意思就是低頭的字，動畫做不出來。
- 倉鼠手上或身上的小東西（領結、聽診器、麵包）動起來常消失；場景裡的東西不會。意思要靠場景，不要靠手上的東西。
- 起始圖沒有道具（車、骨頭、鳥）時，加權重（`(a small red toy car:1.4)`）有時救得回來，但「骨頭」會畫成狗、「鳥」會把倉鼠換成鳥。
- `batch.py` 的構圖檢查（shot / place / pose）只在 `--noshrink` 時才跑；舊畫法分鏡沒有這三個欄位。
- 重做的檔名不能和卡片上的舊檔同名（Anki 用檔名快取）：這批用 `_q2.webp`，`replaces` 填舊的 `_q.webp`。
- `batch.py` 產生的 review_sheet 只有 3 格；交付前用 `python strip6.py <set> review` 換成每支 6 格。
- **判定標準（Manager 12/25 驗收 #1721 後）**：「東西中途消失」（領結、聽診器、麵包）、「畫面裡看不出字義」（boîte 沒有盒子）、
  「毛色中途變深或變淺」都算不過，不能列成「偏弱」放行。26 支裡因此被擋 6 支（`delivery_mgr/held_by_manager.json`）。
  沒有「可用但偏弱」這一級：拿不準就判不過。

## 新字 2001–2007（12/27，卡 #1730：3 動畫＋4 靜態，舊畫法）

- **幽靈這類「角色型」道具會取代倉鼠**：`looking at (a white cartoon ghost:1.4)` 畫成幽靈倉鼠；改 `ghost floating behind it:1.3` 變成倉鼠披床單、沒有幽靈。換成「從魔術帽冒出來」只畫出戴禮帽的倉鼠。apparition 三次都看不出字義，留空。下次遇到幽靈、怪物、機器人這類會長臉的東西，直接判定畫不出來或改別的意象，不要耗三次。
- **插頭＋插座的動作 LTX 做不出來**（brancher）：有動作的種子插頭第二格就消失；只眨眼的種子插頭碎成兩塊、倉鼠變形。起始圖（拿著插頭站在插座旁）字義清楚，改當靜態圖交。手上拿細小帶線的東西一律先當靜態圖。
- 小批新字的靜態圖：把列寫在 `static_rows_<set>.json`（`scenes2001_src.py` 產生），`static_batch.py <set> draw|sheet|retry` 照用；`compose` 讀舊的 notes_dump 找不到新字，交付用 `new2001_deliver.py`（動畫＋靜態合成一個資料夾，總覽圖動畫列 6 格）。

### 喝水看起來像吐水（主人 12/28，boire）
畫面出現一道水柱連著嘴和杯子時，看起來是在吐水，不是喝水：一律不過。喝東西要畫成嘴貼著杯緣或杯子捧在嘴邊，畫面上不能有懸空的水柱。
放到推廣頁的動畫也要先逐格看過 6 格，不能只看卡片已「合格」就用。

## 重做 boire、ouvrir（12/28，卡 #1734）

- **喝**：杯子捧在胸前的起始圖＋「drinks from the cup, tilting it a little, its paws stay on the cup」會把杯子舉到嘴邊，全程沒有水在空中（過）。碗＋「laps」倉鼠整隻泡進碗裡；吸管版紅吸管看起來像嘴到杯子的一道紅水，第二個種子直接放開吸管。要演「喝」只用不透明的杯子。
- **打開**：關著的禮物盒、雙手放在蓋上＋「lifts the lid up, the box is open and the lid stays up」兩個種子都真的掀開並保持開著（蓋上的蝴蝶結會不見）。書一律畫成翻開的（三次），不能當「關→開」的起始圖；小門兩個種子門都沒動、倉鼠走掉或舉手。
- 一個字要試多個分鏡：分鏡檔的鍵寫 `boire_a / boire_b …`（各帶同一個 guid），交付時再把 lemma 改回原字、檔名換新後綴（`redo1734_deliver.py`）。近看單支用 `zoom8.py <set> <clip>`（8 格 384×288）。
- **燒進畫面的字是分鏡鍵，不是單字**（12/28，Manager 驗收 #1734 發現：成片寫著「boire_b」「ouvrir_a」）：`ltx100._encode` 原本把分鏡檔的鍵直接當字燒進去，而我的總覽圖是從沒有字的 `clip/*.gif` 抽格，所以沒看到。現在：分鏡檔一字多分鏡時每筆寫 `lemma`，`ltx100.lemma(w)` 取它來燒字並記在 `<set>/labels.json`；`batch.delivery` 和 `redo1734_deliver.py` 遇到 label ≠ lemma 直接報錯不交付；**總覽圖一律從交付的 `media/*.webp` 抽格**，用眼睛確認畫面上的字。改字只要重新編碼（CPU），不用重算影片。
