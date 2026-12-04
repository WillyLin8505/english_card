// Owner 11/27: an ice cream photo opened with sit / soft / wooden / thumb /
// finger. The recognizer lists the main subject first; it keeps a place when
// its level is one below to two above the position.
import 'package:flutter_test/flutter_test.dart';
import 'package:photo_english_app/models/learning_card.dart';
import 'package:photo_english_app/models/vocabulary_profile.dart';
import 'package:photo_english_app/models/word_candidate.dart';
import 'package:photo_english_app/services/word_selector.dart';

import 'helpers.dart';

WordCandidate _c(String word, {String pos = 'noun', String level = 'A2'}) =>
    WordCandidate(
      word: word,
      pos: pos,
      meaning: '$word 義',
      level: level,
      levelSource: 'cefr-j',
      evidence: 'seen',
      point: const LabelPoint(0.5, 0.5),
      visualConfidence: 0.9,
      usefulness: 0.8,
    );

void main() {
  final profile = UserVocabularyProfile.start('A2', now: testNow);
  final pool = [
    _c('ice cream cone', level: 'B2'),
    _c('hand', level: 'A1'),
    _c('thumb', level: 'A2'),
    _c('finger', level: 'A2'),
    _c('table', level: 'A1'),
    _c('sit', pos: 'verb', level: 'A1'),
    _c('soft', pos: 'adj.', level: 'A2'),
    _c('wooden', pos: 'adj.', level: 'A2'),
    _c('wafer', level: 'C1'),
  ];

  test('the main subject is among the first five', () {
    final sel = const WordSelector()
        .select(pool: pool, target: 1, profile: profile, now: testNow);
    expect(sel.words.map((w) => w.word), contains('ice cream cone'));
    expect(sel.words, hasLength(WordSelector.maxWords));
  });

  test('an easy main subject does not come back at a hard position', () {
    final easy = [_c('puppy', level: 'A1'), ...pool.skip(1)];
    final sel = const WordSelector()
        .select(pool: easy, target: 4, profile: profile, now: testNow);
    expect(sel.words.map((w) => w.word), isNot(contains('puppy')));
  });
}
