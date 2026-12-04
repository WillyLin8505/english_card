// 問題回報 #1876 / 卡 #1452: moving the level bar swaps a label for a word
// of the same meaning at the bar's level, at the same spot; sliding back
// brings the label's own word back. The ladder words are worked out on the
// spot (never written into the photo's candidates) and the AI is not asked.
import 'package:flutter_test/flutter_test.dart';
import 'package:photo_english_app/models/learning_card.dart';
import 'package:photo_english_app/models/photo.dart';
import 'package:photo_english_app/models/vocabulary_profile.dart';
import 'package:photo_english_app/models/word_candidate.dart';
import 'package:photo_english_app/services/photo_word_session.dart';
import 'package:photo_english_app/services/word_database_repository.dart';
import 'package:photo_english_app/services/word_ladder.dart';

import 'helpers.dart';

Map<String, Object?> _w(String lemma, String cefr, String pos,
        {int? id, String? zh}) =>
    {'lemma': lemma, 'pos': pos, 'cefr': cefr, 'lexemeId': id, 'zh': zh,
     'how': 'synonym'};

WordLadder _ladder() => WordLadder.fromJson({
      'senses': {},
      'heads': {
        'car|noun': ['car-1'],
        'run|verb': ['run-1', 'run-2'],
        'big|adjective': ['big-1'],
      },
      'meanings': {
        'car-1': {'zh': '汽車', 'en': 'a motor vehicle'},
        'run-1': {'zh': '跑', 'en': 'move fast on foot'},
        'run-2': {'zh': '經營', 'en': 'manage a business'},
        'big-1': {'zh': '大的', 'en': 'of great size'},
      },
      'groups': {
        'car-1': [
          _w('car', 'A1', 'noun', id: 1, zh: '汽車'),
          _w('vehicle', 'B1', 'noun', id: 2, zh: '車輛'),
          _w('automobile', 'B2', 'noun', id: 3, zh: '汽車'),
        ],
        'run-1': [
          _w('run', 'A1', 'verb'),
          _w('sprint', 'B2', 'verb', id: 5, zh: '衝刺'),
          _w('dash', 'C1', 'verb', id: 6, zh: '猛衝'),
        ],
        'run-2': [
          _w('run', 'A1', 'verb'),
          _w('operate', 'B1', 'verb', zh: '經營'),
        ],
        'big-1': [
          _w('big', 'A1', 'adjective'),
          _w('large', 'A2', 'adjective', zh: '大的'),
          _w('enormous', 'B1', 'adjective', zh: '巨大的'),
          _w('colossal', 'C2', 'adjective', zh: '龐大的'),
        ],
      },
    });

WordCandidate _c(String w, String pos, String level, String meaning, double x,
        {String evidence = 'street scene'}) =>
    WordCandidate(
        word: w,
        pos: pos,
        meaning: meaning,
        level: level,
        levelSource: 'cefr-j',
        evidence: evidence,
        point: LabelPoint(x, .5),
        visualConfidence: .9,
        usefulness: .8);

final _labels = [
  _c('car', 'noun', 'A1', '汽車', .1),
  // A verb or adjective is only swapped when the evidence supports it.
  _c('run', 'verb', 'A1', '跑', .3, evidence: 'man going fast'),
  _c('big', 'adj.', 'A1', '大的', .5, evidence: 'truck of great size'),
  _c('lamp', 'noun', 'A1', '燈', .7),
  _c('table', 'noun', 'A1', '桌子', .9),
];

/// The label each shown word stands for.
const _labelOf = {
  'car': 'car', 'vehicle': 'car', 'automobile': 'car',
  'run': 'run', 'sprint': 'run', 'dash': 'run', 'operate': 'run',
  'big': 'big', 'large': 'big', 'enormous': 'big', 'colossal': 'big',
  'lamp': 'lamp', 'table': 'table',
};

WordDatabaseRepository _repo() {
  final r = WordDatabaseRepository(
      clock: () => testNow,
      profile: UserVocabularyProfile.start('A1', now: testNow));
  r.addPhoto(Photo(
      id: 'p1876',
      title: 'p1876',
      takenAt: testNow,
      createdAt: testNow,
      networkUrl: 'http://127.0.0.1:1/x.jpg',
      width: 800,
      height: 600,
      taggingStatus: TaggingStatus.done,
      candidates: _labels));
  return r;
}

void main() {
  final points = {for (final c in _labels) c.word: c.point};

  Map<String, String> shown(PhotoWordSession s) =>
      {for (final w in s.words) _labelOf[w.word]!: w.word};

  void checkSpots(PhotoWordSession s) {
    for (final w in s.words) {
      final p = points[_labelOf[w.word]]!;
      expect((w.anchor.x, w.anchor.y), (p.x, p.y), reason: w.word);
    }
  }

  test('A1 → C2 → A1: one word per label, at its spot, and back again', () {
    final r = _repo();
    final s = PhotoWordSession(repo: r, photoId: 'p1876', ladder: _ladder());
    expect(s.target, 0);
    final up = <Map<String, String>>[];
    for (var t = 0; t < 6; t++) {
      s.setTarget(t);
      final words = [for (final w in s.words) w.word];
      expect(words, hasLength(5), reason: 'level $t: $words');
      expect(words.toSet(), hasLength(5), reason: 'no word twice');
      expect({for (final w in words) _labelOf[w]}, hasLength(5),
          reason: 'one word per label');
      checkSpots(s);
      up.add(shown(s));
    }
    expect(up[0], {
      'car': 'car', 'run': 'run', 'big': 'big', 'lamp': 'lamp',
      'table': 'table'
    });
    expect(up[1]['big'], 'large');
    expect(up[2]['car'], 'vehicle');
    expect(up[2]['big'], 'enormous');
    expect(up[3]['car'], 'automobile');
    expect(up[3]['run'], 'sprint');
    expect(up[4]['run'], 'dash');
    expect(up[5]['big'], 'colossal');
    // run 「跑」 never becomes operate 「經營」.
    expect(up.every((m) => m['run'] != 'operate'), isTrue);
    // The main subject (the recognizer's first word) keeps its place.
    for (final m in up) {
      expect(m.containsKey('car'), isTrue);
    }
    for (var t = 5; t >= 0; t--) {
      s.setTarget(t);
      expect(shown(s), up[t], reason: 'level $t sliding back');
      checkSpots(s);
    }
    // Nothing is written into the photo.
    expect(r.photo('p1876')!.candidates.map((c) => c.word),
        ['car', 'run', 'big', 'lamp', 'table']);
    s.dispose();
  });

  test('a starred label keeps its word', () {
    final s = PhotoWordSession(repo: _repo(), photoId: 'p1876', ladder: _ladder());
    s.toggleStar(s.words.firstWhere((w) => w.word == 'car'));
    s.setTarget(5);
    expect(shown(s)['car'], 'car');
    expect(shown(s)['big'], 'colossal');
    s.dispose();
  });

  test('a starred ladder word stays when the bar moves back', () {
    final s = PhotoWordSession(repo: _repo(), photoId: 'p1876', ladder: _ladder());
    s.setTarget(3);
    s.toggleStar(s.words.firstWhere((w) => w.word == 'automobile'));
    s.setTarget(0);
    expect(shown(s)['car'], 'automobile');
    expect(s.words.where((w) => _labelOf[w.word] == 'car'), hasLength(1));
    s.dispose();
  });

  test('a saved ladder word: lexeme, Chinese and spot; reopened the same', () {
    final r = _repo();
    final s = PhotoWordSession(repo: r, photoId: 'p1876', ladder: _ladder());
    s.setTarget(3);
    s.save();
    s.dispose();
    final e = r.entryByWord('automobile')!;
    expect(e.meaning, '汽車');
    expect(e.lexemeId, 3);
    expect(e.level, 'B2');
    final occ = r.occurrencesInPhoto('p1876')
        .singleWhere((o) => o.wordEntryId == e.id);
    expect((occ.anchor.x, occ.anchor.y), (.1, .5));
    expect(r.entryByWord('car'), isNull);

    final again =
        PhotoWordSession(repo: r, photoId: 'p1876', ladder: _ladder());
    expect(again.target, 3);
    expect(shown(again)['car'], 'automobile');
    expect(again.words, hasLength(5));
    again.setTarget(0);
    expect(shown(again)['car'], 'car');
    expect(again.words.where((w) => _labelOf[w.word] == 'car'), hasLength(1));
    again.setTarget(3);
    expect(shown(again)['car'], 'automobile');
    checkSpots(again);
    again.dispose();
  });

  test('a dragged label: its other words sit where it was dragged', () {
    final s = PhotoWordSession(repo: _repo(), photoId: 'p1876', ladder: _ladder());
    s.move(s.words.firstWhere((w) => w.word == 'car'), const LabelPoint(.2, .8));
    s.setTarget(3);
    final auto = s.words.firstWhere((w) => w.word == 'automobile');
    expect((auto.anchor.x, auto.anchor.y), (.2, .8));
    s.dispose();
  });

  test('a ladder word deleted as wrong takes its label with it', () {
    final s = PhotoWordSession(repo: _repo(), photoId: 'p1876', ladder: _ladder());
    s.setTarget(3);
    s.delete(s.words.firstWhere((w) => w.word == 'automobile'));
    for (final t in [0, 2, 3, 5]) {
      s.setTarget(t);
      expect(shown(s).containsKey('car'), isFalse, reason: 'level $t');
    }
    s.dispose();
  });

  test('without a ladder the labels stay as recognized', () {
    final s = PhotoWordSession(repo: _repo(), photoId: 'p1876');
    s.setTarget(5);
    expect(shown(s)['car'], 'car');
    s.dispose();
  });
}
