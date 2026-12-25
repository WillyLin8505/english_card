"""Free deck step 1: dump the French rows of audio_assets (licence data) to a json file.
    python dump_audio_assets.py <out.json>       (a python that has sqlalchemy + the lexicon backend config)
Key = sha1(path)[:16], the hash the deck builders use in media names (frtop_<h>, frtop2_<h>, frtop2_lx_<h>)."""
import sys, json, hashlib
sys.path.insert(0, 'D:/vibe_coding/english_card/lexicon/backend')
from sqlalchemy import select
from app import db, models as m
A = m.AudioAsset
out = {}
with db.session_scope() as s:
    q = select(A.id, A.path, A.language, A.source, A.source_page, A.source_url, A.license, A.attribution, A.speaker, A.accent).where(A.language.like('fr%'), A.path.is_not(None))
    for r in s.execute(q):
        out[hashlib.sha1(r.path.encode()).hexdigest()[:16]] = {'id': r.id, 'path': r.path, 'source': r.source, 'source_page': r.source_page,
            'source_url': r.source_url, 'license': r.license, 'attribution': r.attribution, 'speaker': r.speaker, 'accent': r.accent}
json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
print(len(out))
