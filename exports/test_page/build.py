"""Build the owner's test page (index.html). Every test is one layer in LAYERS, newest first;
add a layer here, run this script, then publish index.html to the same artifact."""
import base64, html, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TTS = HERE.parent / 'en_sentence_tts'
SOURCES = [
    ('human', '.mp3', '真人', 'Tatoeba 錄音'),
    ('azure_us', '.mp3', 'Azure 美式', 'AriaNeural'),
    ('azure_uk', '.mp3', 'Azure 英式', 'SoniaNeural'),
    ('kokoro_us', '.wav', 'Kokoro 美式', 'af_heart'),
    ('kokoro_uk', '.wav', 'Kokoro 英式', 'bf_emma'),
    ('piper_us', '.wav', 'Piper 美式', 'lessac'),
]
NOTES = {'happy': '這句原文少了 be（will happy），是 Tatoeba 原句的錯，詞庫裡也沒有中文。'}


def data_uri(path):
    mime = 'audio/mpeg' if path.suffix == '.mp3' else 'audio/wav'
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()


def sentence_audio_layer():
    rows = []
    for p in json.load(open(TTS / 'picked.json', encoding='utf-8')):
        keys = ''.join(
            f'<button class="key" type="button"><span class="k1">{name}</span><span class="k2">{html.escape(voice)}</span>'
            f'<audio preload="none" src="{data_uri(TTS / folder / (p["word"] + ext))}"></audio></button>'
            for folder, ext, name, voice in SOURCES)
        note = NOTES.get(p['word'])
        rows.append(f'<article class="item"><div class="word">{html.escape(p["word"])}</div>'
                    f'<p class="en">{html.escape(p["text"])}</p>'
                    f'<p class="zh">{html.escape(p.get("zh") or "")}</p>'
                    + (f'<p class="note">{html.escape(note)}</p>' if note else '')
                    + f'<div class="keys">{keys}</div></article>')
    return ('英文例句發音比較', '2026-10-31',
            '同一句英文用不同來源念，按鍵就播放，按另一個會自動換。這 6 句都是英文詞庫現有的例句。'
            '接下來的 50 句試聽（卡 #868）做好後會放在這一層上面。', ''.join(rows))


TRIAL = TTS / 'trial50'
TRIAL_SOURCES = [
    ('human', '真人', 'Tatoeba 錄音'),
    ('kokoro_us', 'Kokoro 美式', 'af_heart'),
    ('kokoro_uk', 'Kokoro 英式', 'bf_emma'),
]
CATS = {'short': '短句', 'q': '問句', 'name': '有人名／地名', 'num': '有數字或縮寫', 'mid': '中等長度', 'long': '長句'}


def trial50_layer():
    picked = json.load(open(TRIAL / 'picked50.json', encoding='utf-8'))
    times = json.load(open(TRIAL / 'timing.json', encoding='utf-8'))
    rows = []
    for p in picked:
        keys = ''.join(
            f'<button class="key" type="button"><span class="k1">{name}</span><span class="k2">{html.escape(voice)}</span>'
            f'<audio preload="none" src="{data_uri(TRIAL / folder / ("%02d.mp3" % p["n"]))}"></audio></button>'
            for folder, name, voice in TRIAL_SOURCES)
        author = p['author'] if p['author'] not in (None, '\\N') else '未標示'
        credit = f'真人錄音：{author}（{p["license"] if p["license"] not in (None, chr(92) + "N") else "Tatoeba 未標示授權"}）· Tatoeba #{p["tatoeba_id"]}'
        rows.append(f'<article class="item"><div class="word">{p["n"]}. {html.escape(CATS[p["cat"]])} · {p["cefr"]} · {html.escape(p["word"])}</div>'
                    f'<p class="en">{html.escape(p["text"])}</p><p class="zh">{html.escape(p["zh"])}</p>'
                    f'<p class="note">{html.escape(credit)}</p><div class="keys">{keys}</div></article>')
    intro = (f'50 句詞庫例句（A1–B2；短句、問句、人名、數字各幾句），每句三種念法：真人、Kokoro 美式、Kokoro 英式。'
             f'50 句中有真人錄音 {len(picked)} 句（全部挑有錄音的）。'
             f'合成時間（本機 CPU）：美式 {times["kokoro_us"]} 秒／句、英式 {times["kokoro_uk"]} 秒／句。（卡 #868）')
    return ('英文例句發音試聽 50 句', '2026-10-31', intro, ''.join(rows))


FR = HERE.parent / 'audio_samples'
FR_SOURCES = [
    ('1_tatoeba_human.mp3', '真人', 'Tatoeba vlecomte（CC BY-SA）'),
    ('2_azure_denise.mp3', 'Azure', 'DeniseNeural（目前用的）'),
    ('3_piper_siwis.wav', 'Piper', 'siwis（本機、免費）'),
    ('4_kokoro_siwis.wav', 'Kokoro', 'ff_siwis（本機、免費）'),
]


def fr_sentence_layer():
    keys = ''.join(
        f'<button class="key" type="button"><span class="k1">{name}</span><span class="k2">{html.escape(voice)}</span>'
        f'<audio preload="none" src="{data_uri(FR / f)}"></audio></button>'
        for f, name, voice in FR_SOURCES if (FR / f).exists())
    item = ('<article class="item"><div class="word">B1 · comporter</div>'
            '<p class="en">Comportez-vous comme quelqu’un de votre âge.</p>'
            '<p class="zh">Act your age.</p>'
            f'<div class="keys">{keys}</div></article>')
    intro = ('同一句法文例句的四種念法。現況：法文例句約 5.8 萬句，已有 Azure 合成 8,975 句（約 15%），其餘沒有音檔；'
             'Tatoeba 真人錄音只有約 1% 的句子有，而且大多是不可商用（CC BY-NC）或沒標授權，能用的極少。'
             'Piper、Kokoro 在這台電腦上免費合成；Azure 每月免費 50 萬字元，超過要付費。'
             'Apple 手機內建法文語音（App 沒音檔時用的）請直接在 iPad 上聽單字發音比較。')
    rows = [
        ('Piper', '0.29 秒', '免費（本機）', '全部 4.95 萬句', '約 4 小時（單核心），晚上多核心約 1 小時'),
        ('Kokoro', '1.33 秒', '免費（本機）', '全部 4.95 萬句', '約 18 小時（單核心）'),
        ('Azure', '約 1 秒（網路，估計）', '每月 50 萬字元免費，超過約 US$15／100 萬字元', '免費額度每月約 9,000 句', '免費約 5–6 個月；付費約 US$40 一次做完'),
        ('Tatoeba 真人', '下載即可', '免費，但大多不可商用', '可商用的只有個位數句', '—'),
        ('Apple 手機語音', '即時', '免費', '每句都能唸（不存檔）', '不用做；音質看 iPad 語音'),
    ]
    table = ('<table class="cmp"><thead><tr><th>方式</th><th>每句合成時間</th><th>費用</th><th>能做的量</th><th>補完剩下 4.95 萬句</th></tr></thead><tbody>'
             + ''.join('<tr>' + ''.join(f'<td>{html.escape(c)}</td>' for c in r) + '</tr>' for r in rows)
             + '</tbody></table><p class="note">本機 20 句法文例句實測（平均 60 字元、音長約 3 秒）。法文例句共 58,494 句，Azure 已做 8,975 句，剩 49,519 句。</p>')
    return ('法文例句發音比較', '2026-11-19', intro, table + item)


PIPER20 = HERE.parent.parent / 'lexicon' / 'raw-data' / 'card1227_piper'


def fr_piper20_layer():
    rows = []
    for n, p in enumerate(json.load(open(PIPER20 / 'preview.json', encoding='utf-8')), 1):
        f = PIPER20 / 'out' / (p['text_hash'] + '.mp3')
        if not f.exists():
            continue
        rows.append(f'<article class="item"><div class="word">{n}. {html.escape(p.get("difficulty") or "")}</div>'
                    f'<p class="en">{html.escape(p["text"])}</p><div class="keys">'
                    f'<button class="key" type="button"><span class="k1">Piper</span><span class="k2">siwis</span>'
                    f'<audio preload="none" src="{data_uri(f)}"></audio></button></div></article>')
    intro = ('卡 #1227（問題回報 #1675）全量補法文例句前的試聽：20 句，特別挑了省略形（l’、d’）、數字、縮寫。'
             '聽完告訴我「都可以」就開始補剩下約 4.95 萬句；有唸錯的請說第幾句。')
    return ('法文 Piper 例句試聽 20 句', '2026-11-20', intro, ''.join(rows))


LADDER = HERE.parent.parent / 'lexicon' / 'raw-data' / 'word_ladder' / 'checked_batch_94_v10.json'
CEFR = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2']
POS = {'noun': '名詞', 'verb': '動詞', 'adjective': '形容詞'}


def ladder_layer():
    e = html.escape
    chip = lambda m: (f'<span class="w{" q" if m.get("doubt") else ""}"><b lang="en">{e(m["w"])}</b> {e(m["zh"])}'
                      + ('<span class="qm" title="待確認">？</span>' if m.get('doubt') else '') + '</span>')
    # synonyms the Sonnet check (cards 3, 9, 10 only) would not keep: shown, but marked
    checked = {(w['word'], w['pos'], k): {m['w'] for m in s['members']}
               for w in json.load(open(LADDER.with_name('checked_batch_94_v10_filtered.json'), encoding='utf-8'))['words']
               for k, s in enumerate(w['senses'])}
    words = {}
    for w in json.load(open(LADDER, encoding='utf-8'))['words']:
        words.setdefault(w['word'], []).append(w)
    out, ns, nm, nr, none, nq = [], 0, 0, 0, 0, 0
    for n, (word, entries) in enumerate(words.items(), 1):
        blocks, syn, rel, sn = [], 0, 0, 0
        for w in entries:
            blocks.append(f'<h3>{POS[w["pos"]]} <span class="lv">{w["level"]}</span></h3>')
            for k, s in enumerate(w['senses']):
                for m in s['members']:
                    m['doubt'] = m['w'] not in checked[(word, w['pos'], k)]
                    nq += m['doubt']
                rows = ''.join(f'<div class="lr"><span class="lv">{lv}</span><span class="ws">'
                               + ''.join(chip(m) for m in s['members'] if m['level'] == lv) + '</span></div>'
                               for lv in CEFR if any(m['level'] == lv for m in s['members']))
                rows = rows or '<p class="note">沒有同義字</p>'
                if s['related']:
                    rows += ('<div class="lr rel"><span class="lv">相關</span><span class="ws">'
                             + ''.join(chip(m) for m in sorted(s['related'], key=lambda m: CEFR.index(m['level']))) + '</span></div>')
                blocks.append(f'<div class="sense"><p class="mean">{e(s["zh"])}</p>{rows}</div>')
                syn += len(s['members'])
                rel += len(s['related'])
                sn += 1
                none += not s['members']
        ns += sn
        nm += syn
        nr += rel
        out.append(f'<details class="lad" data-w="{e(word)}"{" open" if n <= 2 else ""}><summary><span class="hw" lang="en">{e(word)}</span>'
                   f'<span class="cnt">{sn} 個意思 · 同義 {syn} · 相關 {rel}</span></summary>{"".join(blocks)}</details>')
    intro = (f'用 V10（Opus 一次完成）重做的 {len(words)} 個字，共 {ns} 個意思：同義字 {nm} 個（平均每個意思 {nm / ns:.1f} 個），'
             f'相關字 {nr} 個（平均 {nr / ns:.1f} 個），{none} 個意思沒有同義字。'
             '同義字按難度排，之後用在難度條；「相關」是意思較窄或較廣的字，只列出來，不會拿來替換。'
             f'標「？」的 {nq} 個是待確認的字：有 3 組（約三成的意思）找的字特別多、錯也比較多，'
             '另外用 Sonnet 檢查後，它認為這些字不適合當同義字，但裡面也有一些其實可以用，所以先保留給你看。'
             '其他 7 組沒有做這項檢查，沒標「？」不代表一定正確。'
             '中文和分類都由 AI 產生，沒有逐字人工檢查；這份還沒匯入後台。點單字可以展開。')
    tools = ('<div class="ltools"><input id="ladder-q" type="search" placeholder="輸入英文單字" aria-label="輸入英文單字" '
             'autocomplete="off" autocapitalize="off"><button id="ladder-all" type="button" aria-pressed="false">全部展開</button></div>'
             '<p id="ladder-none" class="note" hidden>這 100 個字裡沒有這個字。</p>')
    return ('單字階梯第 1–100 字', '2026-12-01', intro, tools + ''.join(out))


LAYERS = [ladder_layer(), fr_piper20_layer(), fr_sentence_layer(), trial50_layer(), sentence_audio_layer()]

STYLE = '''<title>單字卡測試頁</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700&family=Source+Serif+4:opsz,wght@8..60,500&display=swap">
<style>
/* Layout: one column; each test is a layer divided by a full-width heavy rule, items by hairlines */
:root { --bg:#f5f7f6; --ink:#17201d; --mut:#5c6b66; --line:#d3dcd8; --rule:#17201d; --key:#fff; --on:#0b6e5f; --on-ink:#fff;
  --body:"Noto Sans TC",system-ui,-apple-system,"PingFang TC",sans-serif; --en:"Source Serif 4",Georgia,serif; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) { --bg:#121816; --ink:#e8eeeb; --mut:#9aa8a3; --line:#2c3633; --rule:#e8eeeb; --key:#1b2320; --on:#3fc3ab; --on-ink:#08201b; color-scheme:dark } }
:root[data-theme="dark"] { --bg:#121816; --ink:#e8eeeb; --mut:#9aa8a3; --line:#2c3633; --rule:#e8eeeb; --key:#1b2320; --on:#3fc3ab; --on-ink:#08201b; color-scheme:dark }
body { background:var(--bg); color:var(--ink); font:16px/1.6 var(--body); }
main { max-width:760px; margin:0 auto; padding-block:28px 56px; padding-left:max(16px,env(safe-area-inset-left,0px)); padding-right:max(16px,env(safe-area-inset-right,0px)); }
h1 { font-size:24px; margin:0 0 4px; text-wrap:balance }
.lead { color:var(--mut); margin:0 0 24px; font-size:15px }
.layer { border-top:3px solid var(--rule); padding-block:16px 28px }
.layer-head { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:baseline; gap:4px 16px }
.layer h2 { font-size:20px; margin:0; text-wrap:balance }
.date { color:var(--mut); font-size:13px; font-variant-numeric:tabular-nums }
.intro { color:var(--mut); font-size:14px; margin:6px 0 8px; max-width:62ch }
.item { border-top:1px solid var(--line); padding-block:14px; display:grid; gap:4px }
.word { color:var(--on); font-weight:700; font-size:14px }
.en { font:500 20px/1.35 var(--en); margin:0 }
.zh { color:var(--mut); font-size:14px; margin:0 }
.zh:empty { display:none }
.note { font-size:13px; color:var(--mut); margin:0 }
.keys { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:8px; margin-top:8px }
.key { font:inherit; color:var(--ink); background:var(--key); border:1px solid var(--line); border-radius:8px; padding:8px 10px; text-align:left; cursor:pointer; display:grid; min-width:0 }
.key:focus-visible { outline:2px solid var(--on); outline-offset:2px }
.key.playing { background:var(--on); color:var(--on-ink); border-color:var(--on) }
.k1 { font-weight:500; font-size:14px }
.k2 { font-size:12px; opacity:.72; overflow-wrap:anywhere }
.cmp { width:100%; border-collapse:collapse; font-size:13px; margin:8px 0 4px; display:block; overflow-x:auto }
.cmp th, .cmp td { border-bottom:1px solid var(--line); padding:6px 8px; text-align:left; vertical-align:top }
.cmp th { color:var(--mut); font-weight:500; white-space:nowrap }
.ltools { display:flex; flex-wrap:wrap; gap:8px; margin:12px 0 }
.ltools input, .ltools button { font:inherit; color:var(--ink); background:var(--key); border:1px solid var(--line); border-radius:8px; padding:8px 12px }
.ltools input { flex:1 1 180px; min-width:0 }
.ltools button { cursor:pointer }
.ltools input:focus-visible, .ltools button:focus-visible, .lad summary:focus-visible { outline:2px solid var(--on); outline-offset:2px }
.lad { border-top:1px solid var(--line) }
.lad summary { cursor:pointer; padding-block:10px }
.hw { font:500 20px/1.35 var(--en); margin-right:12px }
.cnt { color:var(--mut); font-size:13px; font-variant-numeric:tabular-nums }
.lad h3 { font-size:15px; margin:12px 0 0; color:var(--on) }
.sense { padding-block:10px 12px; display:grid; gap:4px }
.sense + .sense { border-top:1px dashed var(--line) }
.mean { font-weight:700; margin:0 }
.lr { display:grid; grid-template-columns:40px minmax(0,1fr); gap:8px; align-items:baseline }
.lv { font-size:13px; color:var(--mut); font-variant-numeric:tabular-nums }
.ws { display:flex; flex-wrap:wrap; gap:2px 18px; min-width:0 }
.w { font-size:14px; color:var(--mut); overflow-wrap:anywhere }
.w b { font:500 17px/1.5 var(--en); color:var(--ink) }
.q b { text-decoration:underline dotted; text-underline-offset:4px }
.qm { color:var(--on); font-weight:700 }
.rel { border-top:1px solid var(--line); padding-top:4px; margin-top:2px }
.rel .w b { color:var(--mut) }
@media (max-width:480px) { .keys { grid-template-columns:repeat(2,minmax(0,1fr)) } }
</style>'''

SCRIPT = '''<script>
const keys = [...document.querySelectorAll('.key')];
function stop(k) { const a = k.querySelector('audio'); a.pause(); a.currentTime = 0; k.classList.remove('playing'); }
keys.forEach((k) => {
  const a = k.querySelector('audio');
  a.addEventListener('ended', () => k.classList.remove('playing'));
  k.addEventListener('click', () => {
    const was = k.classList.contains('playing');
    keys.forEach(stop);
    if (!was) { k.classList.add('playing'); a.play().catch(() => k.classList.remove('playing')); }
  });
});
const lads = [...document.querySelectorAll('.lad')];
const q = document.getElementById('ladder-q'), all = document.getElementById('ladder-all');
q.addEventListener('input', () => {
  const t = q.value.trim().toLowerCase();
  let n = 0;
  lads.forEach((d) => { d.hidden = !d.dataset.w.startsWith(t); if (!d.hidden) n++; });
  if (n === 1) lads.find((d) => !d.hidden).open = true;
  document.getElementById('ladder-none').hidden = n > 0;
});
all.addEventListener('click', () => {
  const open = all.getAttribute('aria-pressed') !== 'true';
  lads.forEach((d) => { d.open = open; });
  all.setAttribute('aria-pressed', String(open));
  all.textContent = open ? '全部收合' : '全部展開';
});
</script>'''

body = ''.join(
    f'<section class="layer"><div class="layer-head"><h2>{html.escape(t)}</h2><span class="date">{d}</span></div>'
    f'<p class="intro">{html.escape(i)}</p>{c}</section>' for t, d, i, c in LAYERS)
page = (STYLE + '<main><h1>單字卡測試頁</h1><p class="lead">想看、想試聽、想比較的東西都放這裡，一層一個測試，最新的在最上面。</p>'
        + body + '</main>' + SCRIPT)
(HERE / 'index.html').write_text(page, encoding='utf-8')
print((HERE / 'index.html').stat().st_size // 1024, 'KB')
