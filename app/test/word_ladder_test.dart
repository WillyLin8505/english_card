// #1876: 單字上下游 — group lookup by (lexemeId, senseId), closest level swap.
import 'package:flutter_test/flutter_test.dart';

import 'package:photo_english_app/services/word_ladder.dart';

Map<String, dynamic> _fixture() => {
      'senses': {
        '10:1': 'dog',
        '10:2': 'hot-dog',
        '20:1': 'bread',
      },
      'groups': {
        'dog': [
          {'lemma': 'puppy', 'pos': 'noun', 'cefr': 'A1', 'lexemeId': 11},
          {'lemma': 'dog', 'pos': 'noun', 'cefr': 'A1', 'lexemeId': 10},
          {'lemma': 'canine', 'pos': 'noun', 'cefr': 'C1', 'lexemeId': 12},
        ],
        'hot-dog': [
          {'lemma': 'frankfurter', 'pos': 'noun', 'cefr': 'C1', 'lexemeId': 13},
        ],
        'bread': [
          {'lemma': 'bread', 'pos': 'noun', 'cefr': 'A1', 'lexemeId': 20},
          {'lemma': 'bun', 'pos': 'noun', 'cefr': 'A2', 'lexemeId': 21},
          {'lemma': 'loaf', 'pos': 'noun', 'cefr': 'B1', 'lexemeId': 22},
          {'lemma': 'sourdough', 'pos': 'noun', 'cefr': 'C2', 'lexemeId': 23},
        ],
      },
    };

void main() {
  late WordLadder ladder;
  setUp(() => ladder = WordLadder.fromJson(_fixture()));

  test('group by lexemeId + senseId', () {
    final g = ladder.groupFor(lexemeId: 10, senseId: 2);
    expect(g!.map((w) => w.lemma), ['frankfurter']);
  });

  test('no senseId: a lexeme with one group is used', () {
    final g = ladder.groupFor(lexemeId: 20);
    expect(g!.map((w) => w.lemma), contains('sourdough'));
  });

  test('no senseId: a lexeme with several senses is not guessed', () {
    expect(ladder.groupFor(lexemeId: 10), isNull);
  });

  test('senseId missing from a known lexeme shows no sibling sense', () {
    expect(ladder.groupFor(lexemeId: 10, senseId: 3), isNull);
    expect(ladder.groupFor(lexemeId: 20, senseId: 2), isNull);
  });

  test('senseId without lexemeId has no ladder', () {
    expect(ladder.groupFor(lemma: 'dog', pos: 'noun', senseId: 1), isNull);
  });

  test('no lexemeId falls back to lemma + pos', () {
    final g = ladder.groupFor(lemma: 'bread', pos: 'noun');
    expect(g!.map((w) => w.lemma), contains('sourdough'));
    expect(ladder.groupFor(lemma: 'bread', pos: 'verb'), isNull);
  });

  test('lemma + pos shared by two groups is not guessed', () {
    final both = WordLadder.fromJson({
      'senses': {'30:1': 'a', '31:1': 'b'},
      'groups': {
        'a': [
          {'lemma': 'bun', 'pos': 'noun', 'cefr': 'A2', 'lexemeId': 30},
        ],
        'b': [
          {'lemma': 'bun', 'pos': 'noun', 'cefr': 'B1', 'lexemeId': 31},
        ],
      },
    });
    expect(both.groupFor(lemma: 'bun', pos: 'noun'), isNull);
    expect(both.groupFor(lexemeId: 30, senseId: 1)!.single.cefr, 'A2');
  });

  test('unknown word has no ladder', () {
    expect(ladder.groupFor(lexemeId: 99, senseId: 1), isNull);
    expect(ladder.groupFor(lemma: 'zzz', pos: 'noun'), isNull);
  });

  test('closest level swap: dog → canine going harder', () {
    final g = ladder.groupFor(lexemeId: 10, senseId: 1)!;
    final hard = WordLadder.closestTo(g, 'C1', exclude: {'dog'});
    expect(hard!.lemma, 'canine');
  });

  test('bread → loaf → sourdough across levels', () {
    final g = ladder.groupFor(lexemeId: 20, senseId: 1)!;
    expect(WordLadder.closestTo(g, 'B1', exclude: {'bread'})!.lemma, 'loaf');
    expect(WordLadder.closestTo(g, 'C2', exclude: {'bread'})!.lemma, 'sourdough');
  });

  test('excluded words (already in the cell) are skipped', () {
    final g = ladder.groupFor(lexemeId: 20, senseId: 1)!;
    final pick = WordLadder.closestTo(g, 'B1', exclude: {'bread', 'loaf'});
    expect(pick!.lemma, 'bun');
  });

  test('empty after exclusion and bad level return null', () {
    final g = ladder.groupFor(lexemeId: 10, senseId: 2)!;
    expect(WordLadder.closestTo(g, 'A1', exclude: {'frankfurter'}), isNull);
    expect(WordLadder.closestTo(g, 'D9'), isNull);
  });
}
