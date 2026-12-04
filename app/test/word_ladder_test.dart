// 問題回報 #1876: which ladder group a photo label belongs to (rules a–e of
// card #1452) and how the bar swaps a label for its group's nearest word.
// Rather no ladder than a ladder of another meaning.
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:photo_english_app/models/learning_card.dart' show LabelPoint;
import 'package:photo_english_app/models/word_candidate.dart';
import 'package:photo_english_app/services/word_ladder.dart';

Map<String, Object?> _w(String lemma, String cefr,
        {String pos = 'noun', int? id, String? zh, String how = 'synonym'}) =>
    {
      'lemma': lemma,
      'pos': pos,
      'cefr': cefr,
      'lexemeId': id,
      'zh': zh,
      'how': how,
      'needs_photo_check': false,
    };

Map<String, dynamic> _fixture() => {
      'senses': {'1:11': 'car-1', '5:52': 'hand-2'},
      'heads': {
        'car|noun': ['car-1'],
        'hand|noun': ['hand-1', 'hand-2'],
        'course|noun': ['course-1', 'course-2'],
        'big|adjective': ['big-1'],
        'run|verb': ['run-1', 'run-2'],
      },
      'meanings': {
        'car-1': {'zh': '汽車', 'en': 'a motor vehicle with four wheels'},
        'hand-1': {'zh': '手', 'en': 'the end part of the arm with fingers'},
        'hand-2': {'zh': '指針', 'en': 'a pointer on a clock or watch dial'},
        'course-1': {'zh': '一道菜', 'en': 'a part of a meal served at one time'},
        'course-2': {'zh': '課程', 'en': 'a series of lessons in a subject'},
        'big-1': {'zh': null, 'en': ''},
        'run-1': {'zh': '跑', 'en': 'move fast on foot'},
        'run-2': {'zh': '經營', 'en': 'manage a business or shop'},
      },
      'groups': {
        'car-1': [
          _w('car', 'A1', id: 1, zh: '汽車'),
          _w('automobile', 'B2', id: 2, zh: '汽車'),
          _w('vehicle', 'B1', id: 3, zh: '車輛'),
          _w('motorcar', 'C2', zh: '汽車', how: 'kind'),
        ],
        'hand-1': [_w('hand', 'A1', id: 5), _w('mitt', 'C1', zh: '手')],
        'hand-2': [_w('hand', 'A1', id: 5), _w('pointer', 'B2', zh: '指針')],
        'course-1': [_w('course', 'A2'), _w('dish', 'A2', zh: '一道菜')],
        'course-2': [_w('course', 'A2'), _w('programme', 'B1', zh: '課程')],
        'big-1': [
          _w('big', 'A1', pos: 'adjective'),
          _w('enormous', 'B1', pos: 'adjective'),
        ],
        'run-1': [_w('run', 'A1', pos: 'verb'), _w('sprint', 'B2', pos: 'verb')],
        'run-2': [_w('run', 'A1', pos: 'verb'), _w('operate', 'B1', pos: 'verb')],
      },
    };

void main() {
  late WordLadder ladder;
  setUp(() => ladder = WordLadder.fromJson(_fixture()));

  String? gid(String lemma,
          {String pos = 'noun',
          int? lexemeId,
          int? senseId,
          String meaning = '',
          String evidence = ''}) =>
      ladder
          .groupFor(
              lemma: lemma,
              pos: pos,
              lexemeId: lexemeId,
              senseId: senseId,
              meaning: meaning,
              evidence: evidence)
          ?.id;

  group('a. (lexemeId, senseId) link', () {
    test('a linked sense wins over a meaning that says otherwise', () {
      expect(gid('hand', lexemeId: 5, senseId: 52, meaning: '手'), 'hand-2');
    });

    test('a link to a group without the word is not used', () {
      expect(gid('car', lexemeId: 99, senseId: 52), isNull);
    });

    test('a senseId with no link may still match, but never rule c', () {
      expect(gid('hand', lexemeId: 5, senseId: 77, meaning: '指針'), 'hand-2');
      expect(gid('car', lexemeId: 1, senseId: 77), isNull);
    });
  });

  group('b. headword groups compared', () {
    test('hand 「手」 and 「指針」 never swap into each other', () {
      expect(gid('hand', meaning: '手'), 'hand-1');
      expect(gid('hand', meaning: '指針'), 'hand-2');
      expect(gid('hand', evidence: 'clock face with a pointer'), 'hand-2');
    });

    test('course 「一道菜」 and 「課程」', () {
      expect(gid('course', meaning: '一道菜（餐點）'), 'course-1');
      expect(gid('course', meaning: '課程'), 'course-2');
      expect(gid('course', evidence: 'main part of the meal on a plate'),
          'course-1');
    });

    test('a meaning naming both senses is a tie: no ladder', () {
      expect(gid('hand', meaning: '手、指針'), isNull);
      expect(gid('hand', meaning: '手；指針'), isNull);
      // Only the later sense fits: the default says it is something else.
      expect(gid('hand', meaning: '工人；指針'), isNull);
      expect(gid('run', pos: 'verb', meaning: '跑、經營', evidence: 'fast shop'),
          isNull);
    });

    test('nothing in common: no ladder', () {
      expect(gid('course', meaning: '路線', evidence: 'golf field'), isNull);
    });

    test('app part of speech matches the file’s', () {
      expect(
          gid('run', pos: 'verb', meaning: '跑', evidence: 'dog going fast'),
          'run-1');
      expect(gid('run', pos: 'noun', meaning: '跑', evidence: 'dog going fast'),
          isNull);
    });
  });

  group('c. one group, nothing to compare', () {
    test('used when the label has no meaning and no evidence', () {
      expect(gid('car'), 'car-1');
      // An adjective needs evidence: its default meaning is a guess.
      expect(gid('big', pos: 'adj.'), isNull);
    });

    test('a meaning that does not match keeps the label', () {
      expect(gid('car', meaning: '車廂'), isNull);
      expect(gid('big', pos: 'adj.', meaning: '大的'), isNull);
    });

    test('several groups: never', () {
      expect(gid('hand'), isNull);
    });
  });

  group('d. a label that is not the headword', () {
    test('compared through its own Chinese', () {
      expect(gid('automobile', meaning: '汽車'), 'car-1');
      expect(gid('pointer', meaning: '指針'), 'hand-2');
    });

    test('no meaning or another one: no ladder', () {
      expect(gid('automobile'), isNull);
      expect(gid('pointer', meaning: '雷射筆'), isNull);
    });
  });

  // 15 real photos on 12/1: no label had evidence, so its Chinese was only
  // the dictionary's default.
  group('a guessed meaning', () {
    final real = WordLadder.fromJson({
      'senses': {'7:70': 'green-5'},
      'heads': {
        'green|adjective': ['green-1', 'green-5'],
        'meet|verb': ['meet-5'],
        'cover|noun': ['cover-4'],
        'school|noun': ['school-1', 'school-2'],
      },
      'meanings': {
        'green-1': {'zh': '綠色的', 'en': 'of the color of growing grass'},
        'green-5': {'zh': '（臉色）發青的；不舒服的', 'en': 'looking pale and unhealthy'},
        'meet-5': {'zh': '相交；交會', 'en': 'come together at a point'},
        'cover-4': {'zh': '被子', 'en': 'bedding that keeps a person warm'},
        'school-1': {'zh': '學校', 'en': 'an educational institution'},
        'school-2': {'zh': '校舍', 'en': 'a building where young people learn'},
      },
      'groups': {
        'green-1': [_w('green', 'A1', pos: 'adjective', zh: '綠色的')],
        'green-5': [
          _w('green', 'A1', pos: 'adjective', id: 7, zh: '不舒服的'),
          _w('queasy', 'C2', pos: 'adjective', zh: '反胃的'),
        ],
        'meet-5': [
          _w('meet', 'A1', pos: 'verb', zh: '相交'),
          _w('cross', 'A2', pos: 'verb', zh: '交叉'),
          _w('intersect', 'B2', pos: 'verb', zh: '相交'),
        ],
        'cover-4': [
          _w('cover', 'A1', zh: '被子'),
          _w('blanket', 'A2', zh: '毯子'),
          _w('quilt', 'B2', zh: '棉被'),
        ],
        'school-1': [_w('school', 'A1', zh: '學校')],
        'school-2': [
          _w('school', 'A1', zh: '校舍'),
          _w('schoolhouse', 'C2', zh: '校舍'),
        ],
      },
    });

    test('grass "green" never becomes queasy; a known sense may', () {
      const zh = '呈綠色；（病態）蒼白、不舒服的';
      expect(real.groupFor(lemma: 'green', pos: 'adj.', meaning: zh), isNull);
      expect(
          real
              .groupFor(
                  lemma: 'green',
                  pos: 'adj.',
                  lexemeId: 7,
                  senseId: 70,
                  meaning: zh)
              ?.id,
          'green-5');
    });

    test('crossing a street never becomes meet or intersect', () {
      expect(real.groupFor(lemma: 'cross', pos: 'verb', meaning: '交叉'), isNull);
      expect(
          real.groupFor(
              lemma: 'cross',
              pos: 'verb',
              meaning: '交叉',
              evidence: 'person walking over the street'),
          isNull);
    });

    test('a label that is a member is only swapped for the headword', () {
      final g = real.groupFor(lemma: 'blanket', pos: 'noun', meaning: '毯子')!;
      expect(g.words.map((w) => w.lemma), ['cover', 'blanket']);
    });

    test('a meaning without synonyms is chosen over another one', () {
      final g = real.groupFor(
          lemma: 'school',
          pos: 'noun',
          meaning: '學校',
          evidence: 'school building')!;
      expect(g.id, 'school-1');
      expect(g.words, hasLength(1));
    });
  });

  group('e. and the file', () {
    test('unknown words have no ladder', () {
      expect(gid('zzz', meaning: '汽車'), isNull);
    });

    test('only synonyms are swapped in', () {
      final g = ladder.groupFor(lemma: 'car', pos: 'noun')!;
      expect(g.words.map((w) => w.lemma), ['car', 'automobile', 'vehicle']);
      expect(g.zh, '汽車');
    });

    test('an old file (no heads, no meanings) only uses its links', () {
      final old = WordLadder.fromJson({
        'senses': {'10:1': 'g1'},
        'groups': {
          'g1': [
            {'lemma': 'dog', 'pos': 'noun', 'cefr': 'A1', 'lexemeId': 10},
            {'lemma': 'hound', 'pos': 'noun', 'cefr': 'C1', 'lexemeId': 11},
            {'lemma': 'pooch', 'pos': 'noun', 'cefr': 'C2', 'how': 'kind'},
          ],
        },
      });
      expect(old.groupFor(lemma: 'dog', pos: 'noun', lexemeId: 10, senseId: 1)!
          .words
          .map((w) => w.lemma), ['dog', 'hound']);
      expect(old.groupFor(lemma: 'dog', pos: 'noun'), isNull);
      expect(old.groupFor(lemma: 'hound', pos: 'noun', meaning: '獵犬'), isNull);
    });

    test('an empty or odd file is no ladder and does not throw', () {
      expect(WordLadder.fromJson({}).isEmpty, isTrue);
      final odd = WordLadder.fromJson({
        'senses': 3,
        'heads': {'bad': 'x', 'car|noun': 'car-1'},
        'groups': {
          'g': 'x',
          'h': [1, {'pos': 'noun'}]
        },
      });
      expect(odd.groupFor(lemma: 'car', pos: 'noun'), isNull);
    });

    test('a missing asset loads as no ladder', () async {
      WordLadder.setActive(null);
      await WordLadder.load(
          target: 'en', native: 'zh-TW', bundle: _EmptyBundle());
      expect(WordLadder.active('en'), isNull);
    });

    test('only English for Traditional Chinese speakers', () async {
      WordLadder.setActive(null);
      await WordLadder.load(
          target: 'fr', native: 'en', bundle: _EmptyBundle());
      expect(WordLadder.active('fr'), isNull);
      WordLadder.setActive(ladder);
      expect(WordLadder.active('fr'), isNull);
      expect(WordLadder.active('en'), same(ladder));
      WordLadder.setActive(null);
    });
  });

  group('ladderPool', () {
    WordCandidate label(String w, String level,
            {String meaning = '', String pos = 'noun', double x = .5}) =>
        WordCandidate(
            word: w,
            pos: pos,
            meaning: meaning,
            level: level,
            levelSource: 'cefr-j',
            evidence: '',
            point: LabelPoint(x, .5));

    WordCandidate build(WordCandidate l, LadderWord w, LadderGroup g) =>
        WordCandidate(
            word: w.lemma,
            pos: l.pos,
            meaning: w.zh ?? g.zh ?? '',
            level: w.cefr,
            levelSource: 'cefr-j',
            point: l.point,
            focus: 'ladder',
            lexemeId: w.lexemeId);

    List<String> at(int target, List<WordCandidate> pool,
            {Set<String> own = const {},
            Set<String> gone = const {},
            Set<String> rejected = const {}}) =>
        ladderPool(
          pool: pool,
          candidates: {for (final c in pool) c.word},
          target: target,
          ladder: ladder,
          own: own,
          gone: gone,
          rejected: rejected,
          build: build,
        ).pool.map((c) => c.word).toList();

    final pool = [
      label('car', 'A1', meaning: '汽車', x: .1),
      label('hand', 'A1', meaning: '指針', x: .3),
      label('lamp', 'A2', x: .5),
    ];

    test('each label becomes its word nearest to the bar, in place', () {
      expect(at(0, pool), ['car', 'hand', 'lamp']);
      expect(at(2, pool), ['vehicle', 'pointer', 'lamp']);
      expect(at(3, pool), ['automobile', 'pointer', 'lamp']);
      expect(at(5, pool), ['automobile', 'pointer', 'lamp']);
    });

    test('a tie goes to the label itself', () {
      // A1 car and B1 vehicle are both one step from A2.
      expect(at(1, pool), ['car', 'hand', 'lamp']);
    });

    test('the swapped word keeps the label’s place, level and Chinese', () {
      final r = ladderPool(
          pool: pool,
          candidates: {for (final c in pool) c.word},
          target: 3,
          ladder: ladder,
          build: build);
      final auto = r.pool.first;
      expect(auto.point, pool.first.point);
      expect(auto.level, 'B2');
      expect(auto.meaning, '汽車');
      expect(auto.lexemeId, 2);
      expect(r.sourceOf, {'automobile': 'car', 'pointer': 'hand'});
    });

    test('own, rejected and gone words', () {
      expect(at(3, pool, own: {'car'}).first, 'car');
      expect(at(3, pool, rejected: {'car'}).first, 'car');
      expect(at(3, pool, gone: {'automobile'}).first, 'vehicle');
      // The label itself learned: the ladder word nearest still shows.
      expect(at(0, pool, gone: {'car'}).first, 'vehicle');
    });

    test('a word of another label is not taken twice', () {
      final both = [
        label('car', 'A1', meaning: '汽車'),
        label('automobile', 'B2', meaning: '汽車'),
      ];
      // automobile is no headword: it may only become car, which is taken.
      expect(at(0, both), ['car', 'automobile']);
      expect(at(2, both), ['vehicle', 'automobile']);
      expect(at(5, both), ['vehicle', 'automobile']);
    });

    test('a listed stand-in folds into its label', () {
      final listed = [
        ...pool,
        label('automobile', 'B2', meaning: '汽車'),
      ];
      final r = ladderPool(
          pool: listed,
          candidates: {for (final c in pool) c.word},
          target: 0,
          ladder: ladder,
          build: build);
      expect(r.pool.map((c) => c.word), ['car', 'hand', 'lamp']);
      expect(
          ladderPool(
                  pool: listed,
                  candidates: {for (final c in pool) c.word},
                  target: 0,
                  ladder: ladder,
                  own: {'automobile'},
                  build: build)
              .pool
              .map((c) => c.word),
          ['automobile', 'hand', 'lamp']);
    });
  });
}

class _EmptyBundle extends CachingAssetBundle {
  @override
  Future<ByteData> load(String key) => throw StateError('no $key');
}
