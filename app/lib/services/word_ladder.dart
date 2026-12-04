/// 單字上下游（#1876）：同一個意思在 A1–C2 各級的字，來自 `app/assets/compact/word_ladder_en.json`
/// （#1875 的離線檔）。格式：
/// `{"senses":   {"<lexemeId>:<senseId>": "<gid>"},
///   "heads":    {"car|noun": ["<gid>", …]},           // most common first
///   "meanings": {"<gid>": {"zh": "汽車", "en": "a motor vehicle …"}},
///   "groups":   {"<gid>": [{"lemma", "pos", "cefr", "lexemeId", "zh", "how"}]}}`
/// An older file has no heads / meanings: they read as empty. Only members
/// whose `how` is synonym (or missing) are ever swapped in.
library;

import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart' show AssetBundle, rootBundle;

import '../models/word_candidate.dart';
import 'lexicon_pack.dart';

/// CEFR levels from easiest to hardest; a level's index is its distance.
const List<String> cefrOrder = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];

class LadderWord {
  const LadderWord({
    required this.lemma,
    required this.pos,
    required this.cefr,
    this.lexemeId,
    this.zh,
  });

  final String lemma;

  /// Pack part of speech: noun / verb / adj / adv.
  final String pos;
  final String cefr;
  final int? lexemeId;
  final String? zh;

  factory LadderWord.fromJson(Map<String, dynamic> j) => LadderWord(
        lemma: LexiconPack.normalize(j['lemma'] as String),
        pos: LexiconPack.packPos(j['pos'] as String? ?? ''),
        cefr: (j['cefr'] as String? ?? '').toUpperCase(),
        lexemeId: (j['lexemeId'] as num?)?.toInt(),
        zh: _blankToNull(j['zh']),
      );
}

/// One meaning: its words (synonyms only, file order) and gloss.
class LadderGroup {
  const LadderGroup(this.id, this.words, {this.zh, this.en});

  final String id;
  final List<LadderWord> words;
  final String? zh;
  final String? en;

  bool has(String lemma, String pos) =>
      words.any((w) => w.lemma == lemma && w.pos == pos);
}

String? _blankToNull(Object? v) {
  final s = v is String ? v.trim() : '';
  return s.isEmpty ? null : s;
}

class WordLadder {
  WordLadder._(this._groups, this._senseToGroup, this._heads, this._byMember);

  /// The ladder for the open language, once loaded (英文 → 繁體中文 only).
  static WordLadder? _current;
  static String? _currentTarget;
  static Future<void>? _loading;

  /// The ladder for photos in [target], or null (not loaded, another language).
  static WordLadder? active(String target) =>
      _currentTarget == target ? _current : null;

  /// Loads the bundled file once, off the UI thread. A missing or broken
  /// file means no ladder; it never throws.
  static Future<void> load({
    required String target,
    required String native,
    AssetBundle? bundle,
  }) {
    if (target != 'en' || native != 'zh-TW') return Future.value();
    return _loading ??= () async {
      try {
        final text = await (bundle ?? rootBundle)
            .loadString('assets/compact/word_ladder_en.json');
        _current = await compute(_parse, text);
        _currentTarget = target;
      } catch (e) {
        debugPrint('Word ladder not loaded: $e');
      }
    }();
  }

  @visibleForTesting
  static void setActive(WordLadder? ladder, {String target = 'en'}) {
    _current = ladder;
    _currentTarget = ladder == null ? null : target;
    _loading = null;
  }

  static WordLadder _parse(String text) =>
      WordLadder.fromJson(jsonDecode(text) as Map<String, dynamic>);

  final Map<String, LadderGroup> _groups;

  /// "lexemeId:senseId" → group id.
  final Map<String, String> _senseToGroup;

  /// "lemma|pos" → the group ids of that headword, most common first.
  final Map<String, List<String>> _heads;

  /// "lemma|pos" → the groups the word is a member of.
  final Map<String, List<String>> _byMember;

  /// Group id → its headword.
  late final Map<String, String> _headOf = {
    for (final e in _heads.entries)
      for (final id in e.value) id: e.key.split('|').first,
  };

  factory WordLadder.fromJson(Map<String, dynamic> j) {
    Map<String, dynamic> map(String k) =>
        j[k] is Map ? Map<String, dynamic>.from(j[k] as Map) : const {};
    final meanings = map('meanings');
    final groups = <String, LadderGroup>{};
    final byMember = <String, List<String>>{};
    for (final e in map('groups').entries) {
      if (e.value is! List) continue;
      final words = <LadderWord>[];
      for (final w in e.value as List) {
        if (w is! Map) continue;
        final how = w['how'];
        if (how != null && how != 'synonym') continue;
        if (w['lemma'] is! String) continue;
        words.add(LadderWord.fromJson(Map<String, dynamic>.from(w)));
      }
      final m = meanings[e.key];
      groups[e.key] = LadderGroup(e.key, words,
          zh: m is Map ? _blankToNull(m['zh']) : null,
          en: m is Map ? _blankToNull(m['en']) : null);
      for (final w in words) {
        (byMember['${w.lemma}|${w.pos}'] ??= []).add(e.key);
      }
    }
    final heads = <String, List<String>>{};
    for (final e in map('heads').entries) {
      final parts = e.key.split('|');
      if (parts.length != 2 || e.value is! List) continue;
      heads['${LexiconPack.normalize(parts[0])}|${LexiconPack.packPos(parts[1])}'] =
          [for (final id in e.value as List) '$id'];
    }
    return WordLadder._(
      groups,
      {for (final e in map('senses').entries) e.key: '${e.value}'},
      heads,
      byMember,
    );
  }

  bool get isEmpty => _groups.isEmpty;

  /// The ladder group for a photo label, or null — rather no ladder than a
  /// ladder of another meaning (#1876, Manager 12/1):
  /// a. the label's (lexemeId, senseId) is linked in the file;
  /// b. else among the headword's groups, the one whose Chinese shares a
  ///    gloss with [meaning] or whose English shares words with
  ///    [evidence] — only a unique best score;
  /// c. a headword with one group, and nothing to compare (no meaning, no
  ///    evidence, no senseId);
  /// d. a label that is no headword (automobile): the groups holding it,
  ///    compared through that word's own Chinese, as in b;
  /// e. else null.
  ///
  /// Without a senseId the Chinese is only the dictionary's default, a guess
  /// (15 photos, 12/1: no label came with evidence; grass "green" became
  /// queasy 「不舒服的」, crossing a street became meet 「相交」). Then
  /// - its first sense (before ；) must match, and no other group may match
  ///   a later one (light 「光；燈」 could be either: no ladder), and
  /// - a verb, adjective or adverb also needs a word shared by [evidence]
  ///   and the group's English.
  /// In d only the headword is offered: the other members can replace the
  /// headword, not each other (blanket and quilt are both a cover).
  LadderGroup? groupFor({
    required String lemma,
    required String pos,
    int? lexemeId,
    int? senseId,
    String meaning = '',
    String evidence = '',
  }) {
    final word = LexiconPack.normalize(lemma);
    final p = LexiconPack.packPos(pos);
    if (lexemeId != null && senseId != null) {
      final g = _groups[_senseToGroup['$lexemeId:$senseId']];
      if (g != null &&
          g.words.any((w) => w.lexemeId == lexemeId || w.lemma == word)) {
        return g;
      }
    }
    final sure = senseId != null;
    final glosses = zhParts(meaning);
    final first = zhParts(meaning.split(RegExp('[；;]')).first);
    final wanted = contentWords(evidence)..remove(word);
    final key = '$word|$p';
    final heads = [
      for (final id in _heads[key] ?? const <String>[])
        if (_groups[id] case final g?) g,
    ];
    bool safe(LadderGroup g) =>
        sure ||
        p == 'noun' ||
        contentWords(g.en ?? '').any(wanted.contains);
    LadderGroup? pick(
        List<LadderGroup> groups, String? Function(LadderGroup) zhOf) {
      final best = _uniqueBest(groups, glosses, wanted, zhOf);
      if (sure || best == null) return best;
      return identical(_uniqueBest(groups, first, wanted, zhOf), best)
          ? best
          : null;
    }

    if (heads.isNotEmpty) {
      final best = pick(heads, (g) => g.zh);
      if (best != null) return safe(best) ? best : null;
      if (heads.length == 1 &&
          !sure &&
          p == 'noun' &&
          glosses.isEmpty &&
          wanted.isEmpty) {
        return heads.single;
      }
      return null;
    }
    final holding = [
      for (final id in _byMember[key] ?? const <String>[])
        if (_groups[id] case final g?) g,
    ];
    final best = pick(holding, (g) {
      for (final w in g.words) {
        if (w.lemma == word && w.pos == p) return w.zh;
      }
      return null;
    });
    final head = _headOf[best?.id];
    if (best == null || head == null || !safe(best)) return null;
    return LadderGroup(
        best.id,
        [
          for (final w in best.words)
            if (w.lemma == word || w.lemma == head) w,
        ],
        zh: best.zh,
        en: best.en);
  }

  /// The group with the highest score, when it is above zero and no other
  /// group has it. A shared Chinese gloss counts more than English words.
  static LadderGroup? _uniqueBest(List<LadderGroup> groups, Set<String> glosses,
      Set<String> wanted, String? Function(LadderGroup) zhOf) {
    LadderGroup? best;
    var bestScore = 0;
    var tied = false;
    for (final g in groups) {
      var score = 0;
      if (glosses.isNotEmpty && zhParts(zhOf(g) ?? '').any(glosses.contains)) {
        score += 100;
      }
      if (wanted.isNotEmpty) {
        score += contentWords(g.en ?? '').where(wanted.contains).length;
      }
      if (score > bestScore) {
        best = g;
        bestScore = score;
        tied = false;
      } else if (score == bestScore && score > 0) {
        tied = true;
      }
    }
    return tied ? null : best;
  }

  static final _brackets = RegExp(r'（[^）]*）|\([^)]*\)|【[^】]*】|\[[^\]]*\]');
  static final _zhBreak = RegExp(r'[、；;，,/／]+');

  /// A Chinese gloss cut into its parts: bracketed notes dropped, split at
  /// 、；，/ (「汽車（口語）、轎車」 → {汽車, 轎車}).
  static Set<String> zhParts(String text) => {
        for (final part in text.replaceAll(_brackets, '').split(_zhBreak))
          if (part.trim().isNotEmpty) part.trim(),
      };

  static const _stopWords = {
    'a', 'an', 'the', 'of', 'or', 'and', 'to', 'in', 'on', 'at', 'for', 'by',
    'with', 'is', 'are', 'be', 'it', 'its', 'one', 'who', 'that', 'which',
    'someone', 'something', 'from', 'as',
  };

  /// English content words: lower case, no stop words, a plural s dropped.
  static Set<String> contentWords(String text) => {
        for (final w in text.toLowerCase().split(RegExp(r'[^a-z]+')))
          if (w.length > 2 && !_stopWords.contains(w))
            w.endsWith('s') && w.length > 3 ? w.substring(0, w.length - 1) : w
      };
}

/// The pool the difficulty bar picks from, with each laddered label
/// standing as the word of its group nearest to the bar (#1876).
class LadderPool {
  const LadderPool(this.pool, this.sourceOf);

  final List<WordCandidate> pool;

  /// Shown word → the recognizer's word it stands for (laddered words only).
  final Map<String, String> sourceOf;
}

/// Swaps each label of [pool] for its ladder word nearest to [target] (an
/// index into [cefrOrder]); the pool keeps its order, so the main subject
/// stays first. Rules (#1876):
/// - one word per label: the nearest level, then the label itself, then
///   file order; [candidates] (the recognizer's own words) never merge, but
///   a stand-in of the pool (a saved or listed ladder word) is the same
///   label and is folded into it;
/// - a word on another label, or [gone] (learned, removed, studied
///   elsewhere), is skipped for the next nearest; none left → the label;
/// - labels in [own] (starred, added, corrected) and [rejected] ones are
///   never swapped; a stand-in in [own] stands for its label;
/// - [build] makes the shown candidate of a ladder word.
LadderPool ladderPool({
  required List<WordCandidate> pool,
  required Set<String> candidates,
  required int target,
  required WordLadder ladder,
  Set<String> own = const {},
  Set<String> gone = const {},
  Set<String> rejected = const {},
  required WordCandidate Function(
          WordCandidate label, LadderWord word, LadderGroup group)
      build,
}) {
  final inPool = {for (final c in pool) c.word};
  final byWord = {for (final c in pool) c.word: c};
  final folded = <String>{};
  final taken = <String>{};
  final sourceOf = <String, String>{};
  final out = <WordCandidate>[];
  for (final c in pool) {
    if (folded.contains(c.word)) continue;
    final group = own.contains(c.word) ||
            rejected.contains(c.word) ||
            c.focus == 'ladder'
        ? null
        : ladder.groupFor(
            lemma: c.lemma,
            pos: c.pos,
            lexemeId: c.lexemeId,
            senseId: c.senseId,
            meaning: c.meaning,
            evidence: c.evidence);
    final members = [
      for (final w in group?.words ?? const <LadderWord>[])
        if (w.lemma != c.word && cefrOrder.contains(w.cefr)) w,
    ];
    if (members.isEmpty) {
      out.add(c);
      continue;
    }
    // Stand-ins of this label's other words (a ladder word saved or listed).
    final standIns = [
      for (final w in members)
        if (inPool.contains(w.lemma) &&
            !candidates.contains(w.lemma) &&
            !folded.contains(w.lemma))
          w.lemma,
    ];
    folded.addAll(standIns);
    final ownStandIn = standIns.where(own.contains).firstOrNull;
    if (ownStandIn != null) {
      out.add(byWord[ownStandIn]!);
      sourceOf[ownStandIn] = c.word;
      taken.add(ownStandIn);
      continue;
    }
    final level = cefrOrder.indexOf(c.level);
    var pick = c;
    var pickDistance = level < 0 ? 1 << 20 : (level - target).abs();
    for (final w in members) {
      if (gone.contains(w.lemma) || taken.contains(w.lemma)) continue;
      if (inPool.contains(w.lemma) && !standIns.contains(w.lemma)) continue;
      final d = (cefrOrder.indexOf(w.cefr) - target).abs();
      // Ties go to the label itself, then to the earlier word in the file.
      if (d < pickDistance) {
        pick = byWord[w.lemma] ?? build(c, w, group!);
        pickDistance = d;
      }
    }
    // The label itself when it is gone and a ladder word is not.
    if (pick == c && gone.contains(c.word)) {
      for (final w in [...members]..sort((a, b) =>
          (cefrOrder.indexOf(a.cefr) - target)
              .abs()
              .compareTo((cefrOrder.indexOf(b.cefr) - target).abs()))) {
        if (gone.contains(w.lemma) || taken.contains(w.lemma)) continue;
        if (inPool.contains(w.lemma) && !standIns.contains(w.lemma)) continue;
        pick = byWord[w.lemma] ?? build(c, w, group!);
        break;
      }
    }
    out.add(pick);
    if (pick != c) {
      sourceOf[pick.word] = c.word;
      taken.add(pick.word);
    }
  }
  return LadderPool(out, sourceOf);
}
