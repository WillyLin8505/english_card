"""Owner 12/7 「先做100個」: Qwen (4B, :8790) drafts the picture for each word; Claude reads and fixes all of them.

Each word gets a scene in the 平實 (v1) style the owner picked: the hamster acting out the word's everyday meaning,
action first (SDXL then draws the action), in one simple real place; plus a yes/no check for judge.py.
    python scenes.py            # words100.json (+ the 10 trial words) -> scenes100.json"""
import json, re, sys, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL = ['boire', 'courir', 'ouvrir', 'marcher', 'jouer', 'femme', 'fils', 'heure', 'huit', 'sept']
SYS = """You write one picture idea for a French vocabulary flashcard. The picture is a cute cartoon hamster acting out
the word's most common everyday meaning, in ONE simple real place (kitchen, street, park, classroom, bedroom...).
Rules:
- Start with the meaning in 1-3 English words and a colon, then describe what the hamster is DOING, e.g.
  "drinking: a hamster tilting its head back and drinking from a glass held to its mouth, in a kitchen".
- For abstract words, pick a concrete situation that shows the meaning (e.g. "to have: a hamster proudly holding up a big apple").
- Nouns: show the thing big and clear, with the hamster using or pointing at it.
- No text, letters, numbers or signs in the picture. One sentence, under 35 words.
Also write a short yes/no check of what must be visible, e.g. "a hamster drinking from a glass held to its mouth".
Reply in JSON only: {"scene": "...", "check": "..."}"""


def ask(word, pos, gloss):
    body = {'messages': [{'role': 'system', 'content': SYS},
                         {'role': 'user', 'content': f'French word: {word} ({pos}). Meaning: {gloss}'}],
            'temperature': 0.2, 'max_tokens': 200, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request('http://127.0.0.1:8790/v1/chat/completions', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = json.load(r)['choices'][0]['message']['content']
    return json.loads(re.search(r'\{.*\}', txt, re.S).group(0))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    words = json.load(open(HERE / 'words100.json', encoding='utf-8'))
    have = {w['word'] for w in words}
    allw = json.load(open(sys.argv[1] if len(sys.argv) > 1 else
                          r'C:/Users/USER/AppData/Local/Temp/claude/66e7c373b0193096/cb2a14ff-70e2-45e3-b249-7e64970e88db/scratchpad/deck/words.json',
                          encoding='utf-8'))
    for i, w in enumerate(allw):  # add the trial words that are not among the first 100
        if w['lemma'] in TRIAL and w['lemma'] not in have:
            g = next((f for f in w['data']['fields'] if f['field'] == 'definition'), {'items': []})['items']
            words.append({'rank': i + 1, 'word': w['lemma'], 'pos': w['pos'], 'gloss': '; '.join(x['gloss'] for x in g[:2])})
    out_f = HERE / 'scenes100.json'
    out = json.loads(out_f.read_text(encoding='utf-8')) if out_f.exists() else {}
    for w in words:
        if w['word'] in out:
            continue
        try:
            r = ask(w['word'], w['pos'], w['gloss'])
            out[w['word']] = {'scene': r['scene'], 'check': r['check'], 'gloss': w['gloss'], 'pos': w['pos'], 'by': 'qwen'}
        except Exception as e:
            print('fail', w['word'], e)
            continue
        out_f.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(out), 'scenes')
