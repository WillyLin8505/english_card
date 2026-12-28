"""Fill the copy-button page lexicon/exports/patreon_sheet/index.html from docs/promo/patreon_copy_en.md.
Usage: python lexicon/tools/promo/build_patreon_sheet.py   (then republish the 「Patreon 照貼內容」 artifact)"""
import html, re
from pathlib import Path
L = Path(__file__).resolve().parents[2]
PAGE = L / 'exports/patreon_sheet/index.html'
s = (L / 'docs/promo/patreon_copy_en.md').read_text(encoding='utf-8').replace('\r\n', '\n')
sec = dict(re.findall(r'^## (\d)\. [^\n]*\n(.*?)(?=^## |^---)', s, re.S | re.M))
plain = lambda t: re.sub(r'\*(\w+)\*', r'\1', re.sub(r'\*\*(.+?)\*\*', r'\1', t)).strip()
tier = lambda k: re.search(r'\*\*%s:\*\* (.*)' % k, sec['4']).group(1).strip()
title, post = plain(sec['6']).split('\n\n', 1)
mtitle, mpost = plain(sec['7']).split('\n\n', 1)
rows = [('Page name', '頁面名稱', plain(sec['1'])), ('What are you creating', '一句話介紹', plain(sec['2'])),
        ('About', '關於頁，貼上後自己把標題加粗', plain(sec['3'])), ('Tier name', '會員等級名稱', tier('Name')),
        ('Tier price', '會員等級價格（美元／月）', re.search(r'\d+', tier('Price')).group()),
        ('Tier description', '會員等級說明', plain(re.search(r'\*\*Description:\*\*\n(.*)', sec['4'], re.S).group(1))),
        ('Welcome note', '貼到「編輯頁面」設定裡的 Welcome Notes（歡迎訊息）', plain(sec['5'])),
        ('Free post title', '公開貼文的標題，觀看對象選 Public', title), ('Free post', '公開貼文的內容，發布後釘選', post),
        ('Members post title', '會員貼文的標題，觀看對象選付費會員', mtitle), ('Members post', '會員貼文的內容，記得附上完整版牌組檔', mpost)]
assert not any('{' in c or not c for *_, c in rows)
h = ''.join(f'<section><header><div><h2>{a}</h2><p>{b}</p></div><button type="button">複製</button></header>'
            f'<pre tabindex="0">{html.escape(c)}</pre></section>' for a, b, c in rows)
p = PAGE.read_text(encoding='utf-8')
i, j = p.index('<section>'), p.rindex('</section>') + len('</section>')
PAGE.write_text(p[:i] + h + p[j:], encoding='utf-8')
print(len(rows), 'blocks:', [(a, len(c)) for a, _, c in rows])
