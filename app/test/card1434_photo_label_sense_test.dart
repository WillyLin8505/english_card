// Card #1434 / 問題回報 #1866: a photo label shows the sense the photo shows
// (counter 「流理台」, not the first sense 「計算者」), chosen by the
// recognizer's English evidence.
import 'package:flutter_test/flutter_test.dart';
import 'package:photo_english_app/models/learning_card.dart' show LabelPoint;
import 'package:photo_english_app/models/word_candidate.dart';
import 'package:photo_english_app/services/lexicon_pack.dart';

Map<String, dynamic> _lex(int id, String lemma, String pos,
        List<Map<String, dynamic>> senses) =>
    {
      'id': id,
      'lemma': lemma,
      'normalized': lemma,
      'pos': pos,
      'zipf': 5,
      'usage_rank': 0,
      'rare_usage': false,
      'senses': senses,
    };

WordCandidate _c(String w, String pos, String evidence) => WordCandidate(
    word: w,
    pos: pos,
    meaning: '',
    level: 'A2',
    levelSource: 'cefr-j',
    evidence: evidence,
    point: const LabelPoint(.5, .5));

void main() {
  setUp(() {
    LexiconPack.instance.loadJson({
      'schema_version': 3,
      'target_language': 'en',
      'native_language': 'zh-TW',
      'lexemes': [
        _lex(1, 'counter', 'noun', [
          {'id': 11, 'definition': 'one who counts', 'native': '計算者'},
          {
            'id': 12,
            'definition': 'a flat surface in a kitchen, a countertop',
            'native': '流理台'
          },
        ]),
        _lex(2, 'dirt', 'noun', [
          {'id': 21, 'definition': 'filth, grime', 'native': '污垢'},
          {'id': 22, 'definition': 'loose soil or earth', 'native': '泥土'},
        ]),
        _lex(3, 'grain', 'noun', [
          {'id': 31, 'definition': 'a small hard seed', 'native': '穀粒'},
          {
            'id': 32,
            'definition': 'the pattern of fibres in wood',
            'native': '木紋'
          },
        ]),
        _lex(4, 'phone', 'noun', [
          {'id': 41, 'definition': 'a telephone device', 'native': '電話'},
        ]),
        // Round 2 (real tagger senses, 15 fixture photos).
        _lex(5, 'green', 'adj', [
          {'id': 51, 'definition': 'Of a green hue.', 'native': '呈綠色'},
          {
            'id': 52,
            'definition': 'Unripe, said of fruits that change colour.',
            'native': '未成熟的'
          },
          {'id': 53, 'definition': 'Fresh and vigorous.', 'native': '新鮮的'},
        ]),
        _lex(6, 'lime', 'noun', [
          {'id': 61, 'definition': 'Calcium oxide.', 'native': '石灰'},
          {
            'id': 62,
            'definition': 'A small green citrus fruit.',
            'native': '萊姆',
            'labels': ['etymology-3', 'low_priority']
          },
          {
            'id': 63,
            'definition': 'A green citrus fruit, slang.',
            'native': '俚語',
            'labels': ['slang', 'etymology-3']
          },
        ]),
        _lex(7, 'hand', 'noun', [
          {'id': 71, 'definition': 'The end of the arm.', 'native': '手'},
          {
            'id': 72,
            'definition': 'A bunch of bananas (fingers).',
            'native': '香蕉一串',
            'labels': ['low_priority']
          },
        ]),
        _lex(8, 'orange', 'noun', [
          {'id': 81, 'definition': 'A citrus tree.', 'native': '橙樹'},
          {'id': 82, 'definition': 'The colour orange.', 'native': '橙色'},
        ]),
      ],
    });
  });

  test('counter takes the sense of the photo, not the first one', () {
    final c = LexiconPack.instance
        .link(_c('counter', 'noun', 'kitchen countertop'));
    expect(c.meaning, '流理台');
  });

  test('without evidence the usual first sense is kept', () {
    final c = LexiconPack.instance.link(_c('counter', 'noun', ''));
    expect(c.meaning, '計算者；流理台');
  });

  test('a plural in the evidence still matches the singular definition', () {
    final c = LexiconPack.instance
        .link(_c('grain', 'noun', 'wood grain pattern'));
    expect(c.meaning, '木紋');
  });

  test('dirt on a road is the soil sense', () {
    final c =
        LexiconPack.instance.link(_c('dirt', 'noun', 'dirt road soil'));
    expect(c.meaning, '泥土');
  });

  test('evidence sharing no word keeps the usual meaning', () {
    final c =
        LexiconPack.instance.link(_c('phone', 'noun', 'black smartphone'));
    expect(c.meaning, '電話');
  });

  group('round 2 matcher', () {
    String? m(String w, String pos, String e) =>
        LexiconPack.instance.link(_c(w, pos, e)).meaning;

    test('hue and colour count as color; a tie keeps the earlier sense', () {
      expect(m('green', 'adj.', 'color of grass; fresh and vibrant'), '呈綠色');
    });

    test('a hidden sense wins with two shared words, never a slang one', () {
      expect(m('lime', 'noun', 'small green citrus fruit'), '萊姆');
    });

    test('a hidden sense with one shared word is not taken', () {
      expect(m('hand', 'noun', 'body part with fingers'), '手');
      expect(
          LexiconPack.instance
              .link(_c('hand', 'noun', 'body part with fingers'))
              .senseId,
          isNull);
    });

    test('the label word itself is not evidence', () {
      expect(m('orange', 'noun', 'orange citrus fruit'), '橙樹');
    });
  });

  group('#1876 senseId', () {
    test('a matched sense is recorded', () {
      final c = LexiconPack.instance
          .link(_c('counter', 'noun', 'kitchen countertop'));
      expect(c.senseId, 12);
    });

    test('a guessed meaning records no sense', () {
      expect(LexiconPack.instance.link(_c('counter', 'noun', '')).senseId,
          isNull);
      expect(
          LexiconPack.instance
              .link(_c('phone', 'noun', 'black smartphone'))
              .senseId,
          isNull);
    });

    test('kept through toJson / fromJson; old saves read without it', () {
      final c = LexiconPack.instance
          .link(_c('counter', 'noun', 'kitchen countertop'));
      expect(WordCandidate.fromJson(c.toJson()).senseId, 12);
      final old = c.toJson()..remove('senseId');
      expect(WordCandidate.fromJson(old).senseId, isNull);
      expect(_c('a', 'noun', '').toJson().containsKey('senseId'), isFalse);
      expect(c.copyWith(meaning: 'x').senseId, 12);
      expect(c.copyWith(senseId: () => null).senseId, isNull);
    });
  });
}
