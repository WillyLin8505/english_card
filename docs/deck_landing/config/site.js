/* Landing page settings (board card #1681). Everything that changes without touching the page code lives here:
 *   - mascot      → swap the character: name, hero picture, animations (files under mascots/<id>/)
 *   - ui          → interface languages: add a file under lang/ and one line here
 *   - decks       → learn-language × native-language combos; a combo not listed in `available` shows 尚未提供
 *   - stores      → buttons (sample / 方格子 / Patreon); under /deck they go through /go/<src>/<id> so clicks are counted
 * Text shown on the page is in lang/<code>.js; {mascot} in that text becomes the mascot's name.
 */
window.SITE_CONFIG = {
  ui: {
    default: "en",                       // used when the browser's language has no file
    languages: [
      { code: "zh-Hant", label: "繁體中文", file: "lang/zh-Hant.js?v=9eb9737fb5", match: ["zh-TW", "zh-HK", "zh-Hant", "zh-MO"] },
      { code: "en", label: "English", file: "lang/en.js?v=60926ba02a", match: ["en"] }
    ]
  },

  mascot: {
    id: "hamster",
    name: { "zh-Hant": "倉鼠", en: "Hamster" },
    // umbrella brand (owner 12/28), shown in the header and the browser tab; same as the Patreon page name
    brand: { "zh-Hant": "Little Animal Flashcards", en: "Little Animal Flashcards" },
    hero: { word: "manger", file: "mascots/hamster/manger.webp" },
    // gloss = the meaning shown under each animation in the gallery
    animations: [
      { word: "manger", file: "mascots/hamster/manger.webp", gloss: { en: "to eat", "zh-Hant": "吃" } },
      { word: "aimer", file: "mascots/hamster/aimer.webp", gloss: { en: "to love", "zh-Hant": "愛" } },
      { word: "porter", file: "mascots/hamster/porter.webp", gloss: { en: "to carry", "zh-Hant": "搬、拿" } },
      { word: "lire", file: "mascots/hamster/lire.webp", gloss: { en: "to read", "zh-Hant": "閱讀" } },
      { word: "ouvrir", file: "mascots/hamster/ouvrir.webp", gloss: { en: "to open", "zh-Hant": "打開" } },
      { word: "écouter", file: "mascots/hamster/ecouter.webp", gloss: { en: "to listen", "zh-Hant": "聽" } },
      { word: "soleil", file: "mascots/hamster/soleil.webp", gloss: { en: "sun", "zh-Hant": "太陽" } },
      { word: "chercher", file: "mascots/hamster/chercher.webp", gloss: { en: "to look for", "zh-Hant": "找" } },
      { word: "courir", file: "mascots/hamster/courir.webp", gloss: { en: "to run", "zh-Hant": "跑" } },
      { word: "fraise", file: "mascots/hamster/fraise.webp", gloss: { en: "strawberry", "zh-Hant": "草莓" } },
      { word: "heureux", file: "mascots/hamster/heureux.webp", gloss: { en: "happy", "zh-Hant": "快樂的" } },
      { word: "acheter", file: "mascots/hamster/acheter.webp", gloss: { en: "to buy", "zh-Hant": "買" } }
    ]
  },

  decks: {
    // order of the two pickers; names come from lang/<code>.js → langNames
    learn: ["fr", "es", "de", "it", "ja", "ko", "en"],
    native: ["en", "zh-Hant", "ja", "ko", "es"],
    available: [
      {
        id: "fr-en-top1000",
        learn: "fr",
        native: "en",
        words: 2000,
        examplesPerWord: 10,
        animations: 445,          // words that already have a mascot animation (more every month)
        sampleWords: 200,
        demoWords: ["manger", "porter", "lire"],   // real cards in samples/cards.js
        stores: ["sample", "patreon"]   // owner 12/25: English platforms first, Patreon only (vocus waits for a Chinese-gloss deck)
      }
    ],
    // first combo the pickers show
    start: { learn: "fr", native: "en" }
  },

  stores: {
    sample: { price: { "zh-Hant": "免費", en: "Free" }, primary: true },
    vocus: { price: { "zh-Hant": "NT$60／月", en: "NT$60 / month" } },
    patreon: { price: { "zh-Hant": "US$3／月", en: "US$3 / month" } }
  },

  // Under /deck (serve_app) the buttons go through /go/<src>/<store>; elsewhere (local preview) these direct
  // links are used, and an empty one shows "coming soon".
  directLinks: { sample: "https://api.willylinai.com/deck/files/hamster_french_free200.apkg", vocus: "", patreon: "https://www.patreon.com/c/willylin360" },

  social: { ogImage: "mascots/hamster/manger.webp" }
};
