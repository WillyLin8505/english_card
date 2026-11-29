/// 單字上下游（#1876）：同一個意思在 A1–C2 各級的字，來自 `app/assets/word_ladder_en.json`
/// （#1875 的離線檔）。格式：
/// `{"senses": {"<lexemeId>:<senseId>": "<groupId>"},
///   "groups": {"<groupId>": [{"lemma", "pos", "cefr", "lexemeId"}]}}`
library;

/// CEFR levels from easiest to hardest; a level's index is its distance.
const List<String> cefrOrder = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];

class LadderWord {
  const LadderWord({
    required this.lemma,
    required this.pos,
    required this.cefr,
    this.lexemeId,
  });

  final String lemma;
  final String pos;
  final String cefr;
  final int? lexemeId;

  factory LadderWord.fromJson(Map<String, dynamic> j) => LadderWord(
        lemma: j['lemma'] as String,
        pos: j['pos'] as String,
        cefr: j['cefr'] as String,
        lexemeId: j['lexemeId'] as int?,
      );
}

class WordLadder {
  WordLadder._(this._groups, this._senseToGroup, this._soleGroupByLexeme, this._soleGroupByLemmaPos);

  /// groupId → members in file order.
  final Map<String, List<LadderWord>> _groups;

  /// "lexemeId:senseId" → groupId.
  final Map<String, String> _senseToGroup;

  /// lexemeId → groupId, only for lexemes whose senses all sit in one group.
  final Map<int, String> _soleGroupByLexeme;

  /// "lemma|pos" → groupId, only when exactly one group has that lemma + pos.
  final Map<String, String> _soleGroupByLemmaPos;

  factory WordLadder.fromJson(Map<String, dynamic> j) {
    final groups = <String, List<LadderWord>>{};
    for (final e in (j['groups'] as Map<String, dynamic>).entries) {
      groups[e.key] = [
        for (final w in e.value as List) LadderWord.fromJson(w as Map<String, dynamic>),
      ];
    }
    final senses = Map<String, String>.from(j['senses'] as Map);
    final groupsByLexeme = <int, Set<String>>{};
    for (final entry in senses.entries) {
      final lexeme = int.tryParse(entry.key.split(':').first);
      if (lexeme != null) groupsByLexeme.putIfAbsent(lexeme, () => {}).add(entry.value);
    }
    final groupsByLemmaPos = <String, Set<String>>{};
    for (final e in groups.entries) {
      for (final w in e.value) {
        groupsByLemmaPos.putIfAbsent('${w.lemma}|${w.pos}', () => {}).add(e.key);
      }
    }
    return WordLadder._(
      groups,
      senses,
      _soleIds(groupsByLexeme),
      _soleIds(groupsByLemmaPos),
    );
  }

  /// Keeps only the keys that point at exactly one group; a key with several
  /// groups is ambiguous and must not pick one of them.
  static Map<K, String> _soleIds<K>(Map<K, Set<String>> groupsByKey) => {
        for (final e in groupsByKey.entries)
          if (e.value.length == 1) e.key: e.value.single,
      };

  /// The ladder group for a candidate. With a senseId only the exact
  /// (lexemeId, senseId) link counts; a missing link means no ladder, never a
  /// sibling sense's. Without a senseId, a lexeme or lemma + pos is used only
  /// when it maps to one group. Null when the word has no ladder.
  List<LadderWord>? groupFor({
    int? lexemeId,
    int? senseId,
    String? lemma,
    String? pos,
  }) {
    final String? id;
    if (senseId != null) {
      id = lexemeId == null ? null : _senseToGroup['$lexemeId:$senseId'];
    } else if (lexemeId != null) {
      id = _soleGroupByLexeme[lexemeId];
    } else {
      id = lemma == null || pos == null ? null : _soleGroupByLemmaPos['$lemma|$pos'];
    }
    return id == null ? null : _groups[id];
  }

  /// The member of [group] closest to [targetCefr] that is not in [exclude]
  /// (the label's own word and words already shown in this grid cell).
  /// Ties go to the earlier entry in the file. Null when nothing is left.
  static LadderWord? closestTo(
    List<LadderWord> group,
    String targetCefr, {
    Set<String> exclude = const {},
  }) {
    final target = cefrOrder.indexOf(targetCefr);
    if (target < 0) return null;
    LadderWord? best;
    var bestDistance = 1 << 30;
    for (final w in group) {
      final level = cefrOrder.indexOf(w.cefr);
      if (level < 0 || exclude.contains(w.lemma)) continue;
      final distance = (level - target).abs();
      if (distance < bestDistance) {
        best = w;
        bestDistance = distance;
      }
    }
    return best;
  }
}
