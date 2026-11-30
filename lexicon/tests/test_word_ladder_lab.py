"""Card #1497: word-ladder lab answers must land on the right question even when a model renumbers them."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'word_ladder_proto'))
lab = pytest.importorskip('lab')


def _files(tmp_path, out_text):
    qs = {'63': {'word': 'time', 'pos': 'noun', 'zh': '時間', 'gloss': ''},
          '64': {'word': 'open', 'pos': 'verb', 'zh': '打開', 'gloss': ''}}
    inp, out = str(tmp_path / 'x.in.txt'), str(tmp_path / 'x.out.tsv')
    lab.write_input(inp, ['63', '64'], qs, {'63': ['period'], '64': ['unlock', 'start']})
    open(out, 'w', encoding='utf-8').write(out_text)
    return inp, out


def test_cards_number_from_one_and_map_back(tmp_path):
    inp, out = _files(tmp_path, '1\tperiod:A\n2\tunlock:B start:X\n')
    assert open(inp, encoding='utf-8').read().startswith('1\ttime')
    assert json.load(open(inp.replace('.in.txt', '.map.json'))) == {'1': '63', '2': '64'}
    rows = lab.to_ids(lab.parse_shown(inp, out), out)
    assert [w for w, _, _ in rows['63']] == ['period'] and rows['64'][1] == ('start', '', 'X')


def test_unknown_numbers_are_an_error(tmp_path):
    _, out = _files(tmp_path, '1\tperiod:A\n9\tunlock:B\n')
    with pytest.raises(RuntimeError):
        lab.to_ids(lab.parse(out), out)


def test_renumbered_rows_are_mapped_only_when_every_word_matches(tmp_path):
    inp, out = _files(tmp_path, '7\tperiod:A\n8\tunlock:B start:X\n')
    assert set(lab.parse_shown(inp, out)) == {'1', '2'}
    inp, out = _files(tmp_path, '7\tunlock:B start:X\n8\tperiod:A\n')
    assert lab.parse_shown(inp, out) == {}
