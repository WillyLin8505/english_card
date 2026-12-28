/* 繁體中文（台灣）介面文字。{mascot} = 主角名字，{words} {animations} {examples} {sample} = 牌組數字（config/site.js）。 */
(window.SITE_LANG = window.SITE_LANG || {})["zh-Hant"] = {
  htmlLang: "zh-Hant-TW",
  metaDescription: "法文 Anki 單字卡：每個字兩段發音、10 句有發音的例句、詞源和同義詞，還有{mascot}演出字義的短動畫。每月更新，重新匯入不會洗掉進度。",
  nav: { features: "卡片內容", demo: "試翻一張", decks: "牌組", mascot: "{mascot}動畫", pricing: "取得牌組", faq: "常見問題" },
  langLabel: "介面語言",

  hero: {
    eyebrow: "Anki 單字卡 · 法文 Top {words}",
    title: "看{mascot}演一次，<br>這個字就記住了",
    sub: "最常用的 {words} 個法文字，每個字有兩段發音、{examples} 句有發音的例句、詞源和同義詞。常用字還有{mascot}的短動畫，把字義演給你看。",
    ctaSample: "免費試用 {sample} 字",
    ctaMore: "看看卡片長怎樣",
    chipAudio: "每字 2 段發音",
    chipEx: "{examples} 句例句",
    stats: [["{words}", "個常用字"], ["{examples}", "句例句／字"], ["{animations}", "支{mascot}動畫"]]
  },

  features: {
    title: "一張卡裡有什麼",
    sub: "每個字三張卡：英文→法文、拼字、聽力。正面出題，背面一律是完整的解說。下面每一項都是真的卡片內容。",
    items: [
      { icon: "audio", title: "每個字兩段發音",
        body: "兩段不同人的錄音，口音、速度都不一樣，耳朵比較快習慣真實的法文。大約每 25 個字有 1 個，其中一段是合成語音。" },
      { icon: "examples", title: "10 句例句，每句都能聽",
        body: "例句來自真實語料，附英文翻譯，每句旁邊都有播放鍵。例句發音是合成語音。" },
      { icon: "tree", title: "詞源、同義詞、反義詞、同音字、衍生詞",
        body: "知道一個字從哪裡來、跟哪些字長得像或意思相反，記一個等於順便記好幾個。動詞還附變位表。" },
      { icon: "mascot", title: "{mascot}把字義演出來",
        body: "常用的動作和名詞有{mascot}的短動畫：manger 就是{mascot}在吃東西。畫面比翻譯更容易留在腦袋裡。" },
      { icon: "update", title: "每月更新，進度不會不見",
        body: "每個月補新動畫、修正錯字。下載新版重新匯入就好，複習紀錄和排程都會留著。" }
    ]
  },

  demo: {
    title: "直接翻一張看看",
    sub: "這是牌組裡真的卡片，按播放鍵可以聽發音。點卡片翻到背面。",
    front: "正面",
    back: "背面",
    flip: "翻面",
    flipBack: "翻回正面",
    rec: "錄音",
    playBoth: "連續播放兩段",
    tapHint: "點一下翻面",
    autoNote: "在 Anki 裡，這個字還有拼字卡和聽力卡",
    moreExamples: "展開其他例句（{n}）",
    noAnim: "這個字還沒有動畫"
  },

  decks: {
    title: "選你的組合",
    sub: "牌組依「學什麼語言 × 用什麼語言解釋」分開做。目前先做好一副，其他組合會陸續推出。",
    learnLabel: "我想學",
    nativeLabel: "我的母語",
    available: "已推出",
    soon: "尚未提供",
    soonName: "{learn}（{native}解說）",
    soonBody: "這個組合還在準備中。可以先試用已推出的牌組，看看卡片是不是你要的樣子。",
    deckName: "{learn}常用 {words} 字（{native}解說）",
    facts: ["{words} 個字，依使用頻率排序", "每字 2 段發音、{examples} 句例句", "{animations} 支{mascot}動畫，每月增加", "{sample} 字免費試用，每個字都有動畫"],
    allTitle: "全部組合",
    get: "取得這副牌組"
  },

  mascot: {
    title: "{mascot}今天演什麼",
    sub: "這些都是牌組裡的動畫，一個字一段，大約 3 秒，背面一翻開就會播。",
    countNote: "目前 {animations} 個字有動畫，每個月會再增加。"
  },

  pricing: {
    title: "取得牌組",
    sub: "先下載免費試用版，在 Anki 裡用幾天，喜歡再訂閱完整版。訂閱期間每個月都會收到新版下載連結。",
    stores: {
      sample: { name: "免費試用版", body: "{sample} 個常用字，每個都有動畫，內容和完整版一樣。", cta: "下載（.apkg，76 MB）" },
      vocus: { name: "方格子訂閱", body: "台灣讀者，用台幣付款。每月新版連結會發在沙龍。", cta: "到方格子訂閱" },
      patreon: { name: "Patreon 訂閱", body: "海外讀者，可用 PayPal 或信用卡。", cta: "到 Patreon 訂閱" }
    },
    soon: "訂閱頁面還在準備中，很快就開放。先下載免費試用版看看吧！"
  },

  faq: {
    title: "常見問題",
    items: [
      ["Anki 是什麼？", "Anki 是免費的單字卡 App，會依你記得好不好安排複習時間。電腦、Android 免費，iPhone 版要付費一次。下載牌組檔（.apkg）後點兩下就能匯入。"],
      ["更新牌組會洗掉我的複習進度嗎？", "不會。每張卡都有固定的編號，重新匯入只會更新內容，複習紀錄和排程都保留。"],
      ["解說是什麼語言？", "目前推出的是「英文解說學法文」：字義、例句翻譯都是英文。中文等其他解說語言還在準備中。"],
      ["發音都是真人嗎？", "單字發音來自 Wikimedia Commons 和 Lingua Libre 的志工錄音，大約每 25 個字有 1 個，其中一段用合成語音補上。例句是合成語音。"],
      ["內容有用 AI 嗎？", "部分翻譯、詞源英譯和{mascot}動畫是 AI 產生、人工抽查的，卡上會標「AI」。"]
    ]
  },

  footer: {
    license: "釋義與詞源取自 Wiktionary／Wiktionnaire 貢獻者，例句取自 Tatoeba，錄音取自 Wikimedia Commons；牌組文字內容以 CC BY-SA 4.0 授權。",
    credits: "免費版的完整授權與作者名單",
    made: "自製學習教材，與 Anki 及其開發者無關。"
  },

  langNames: { fr: "法文", en: "英文", es: "西班牙文", de: "德文", it: "義大利文", ja: "日文", ko: "韓文", "zh-Hant": "繁體中文" }
};
