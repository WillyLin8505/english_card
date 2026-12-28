/* English interface text. {mascot} = the mascot's name; {words} {animations} {examples} {sample} come from config/site.js. */
(window.SITE_LANG = window.SITE_LANG || {}).en = {
  htmlLang: "en",
  metaDescription: "French Anki deck: two recordings per word, 10 examples with audio, etymology and synonyms, and a {mascot} who acts out the meaning. Updated monthly; re-importing keeps your progress.",
  nav: { features: "What's inside", demo: "Try a card", decks: "Decks", mascot: "Animations", pricing: "Get the deck", faq: "FAQ" },
  langLabel: "Language",

  hero: {
    eyebrow: "Anki deck · French Top {words}",
    title: "Watch the {mascot} act it out.<br>Remember the word.",
    sub: "The {words} most common French words. Every word has two recordings, {examples} example sentences with audio, etymology and synonyms — and the common ones come with a short {mascot} animation that shows what the word means.",
    ctaSample: "Get {sample} words free",
    ctaMore: "See a real card",
    chipAudio: "2 voices per word",
    chipEx: "{examples} examples",
    stats: [["{words}", "common words"], ["{examples}", "examples per word"], ["{animations}", "{mascot} animations"]]
  },

  features: {
    title: "What's on every card",
    sub: "Three cards per word: English → French, spelling, and listening. The front asks; the back always shows the full entry. Each item below is taken from the real cards.",
    items: [
      { icon: "audio", title: "Two recordings of every word",
        body: "Two different speakers — different voices, different speeds — so your ear gets used to real French. For about 1 word in 25 one of the two is a synthetic voice." },
      { icon: "examples", title: "10 example sentences, all with audio",
        body: "Real sentences with English translations and a play button on each. The sentence audio is synthetic speech." },
      { icon: "tree", title: "Etymology, synonyms, antonyms, homophones, derived words",
        body: "See where a word comes from and which words look alike or mean the opposite — learn one, pick up several. Verbs include a conjugation table." },
      { icon: "mascot", title: "The {mascot} acts out the meaning",
        body: "Many common words come with a short {mascot} animation: for manger, the {mascot} is eating. A picture sticks better than a translation." },
      { icon: "update", title: "Monthly updates that keep your progress",
        body: "New animations and fixes every month. Import the new version over the old one; your reviews and schedule stay as they are." }
    ]
  },

  demo: {
    title: "Flip a real card",
    sub: "These are real cards from the deck. Press play to hear them, tap the card to see the back.",
    front: "Front",
    back: "Back",
    flip: "Flip",
    flipBack: "Back to front",
    rec: "Speaker",
    playBoth: "Play both",
    tapHint: "Tap to flip",
    autoNote: "In Anki you also get a spelling card and a listening card for this word",
    moreExamples: "More examples ({n})",
    noAnim: "No animation for this word yet"
  },

  decks: {
    title: "Pick your combination",
    sub: "Each deck is made for one language you learn and one language it's explained in. One is ready now; more will follow.",
    learnLabel: "I want to learn",
    nativeLabel: "My native language",
    available: "Available",
    soon: "Not available yet",
    soonName: "{learn} (explained in {native})",
    soonBody: "This combination is still being made. You can try the deck that's ready to see if the cards suit you.",
    deckName: "{learn} Top {words} (explained in {native})",
    facts: ["{words} words, most frequent first", "2 recordings and {examples} examples per word", "{animations} {mascot} animations, more every month", "{sample} words free, each with an animation"],
    allTitle: "All combinations",
    get: "Get this deck"
  },

  mascot: {
    title: "Today on the {mascot} stage",
    sub: "These animations are in the deck: one per word, about 3 seconds, playing as soon as you flip the card.",
    countNote: "{animations} words have an animation so far; more are added every month."
  },

  pricing: {
    title: "Get the deck",
    sub: "Start with the free sample, use it in Anki for a few days, and subscribe if you like it. Subscribers get a new version every month.",
    stores: {
      sample: { name: "Free sample", body: "{sample} common words, each with an animation. Same content as the full deck.", cta: "Download (.apkg, 76 MB)" },
      vocus: { name: "Vocus (Taiwan)", body: "For readers in Taiwan, paid in NT$. Monthly links are posted in the salon.", cta: "Subscribe on Vocus" },
      patreon: { name: "Patreon", body: "Pay with PayPal or a credit card, from anywhere.", cta: "Subscribe on Patreon" }
    },
    soon: "The subscription page isn't open yet — coming soon. Try the free sample in the meantime!"
  },

  faq: {
    title: "Questions",
    items: [
      ["What is Anki?", "Anki is a free flashcard app that schedules each review based on how well you remember. It's free on desktop and Android; the iPhone app is a one-time purchase. Download the deck file (.apkg) and double-click it to import."],
      ["Will an update erase my progress?", "No. Every card keeps a fixed ID, so importing a new version only updates the content; your review history and schedule stay."],
      ["What language are the explanations in?", "The deck available now explains French in English: meanings and example translations are in English. Other explanation languages are on the way."],
      ["Are all recordings by real people?", "Word audio comes from volunteers on Wikimedia Commons and Lingua Libre; for about 1 word in 25 a synthetic voice fills in one of the two. The example sentences are read by synthetic voices."],
      ["Is any of it made with AI?", "Some translations, the English etymologies and the {mascot} animations are AI-made and spot-checked by hand; cards mark them with “AI”."]
    ]
  },

  footer: {
    license: "Definitions and etymology from Wiktionary / Wiktionnaire contributors, examples from Tatoeba, recordings from Wikimedia Commons; deck text is licensed CC BY-SA 4.0.",
    credits: "Full credits for the free deck",
    made: "Independent study material, not affiliated with Anki or its developers."
  },

  langNames: { fr: "French", en: "English", es: "Spanish", de: "German", it: "Italian", ja: "Japanese", ko: "Korean", "zh-Hant": "Chinese (Traditional)" }
};
