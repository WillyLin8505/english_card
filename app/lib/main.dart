import 'dart:async';
import 'package:google_fonts/google_fonts.dart';
import 'l10n/ui_text.dart';
import 'services/deck_library.dart';
import 'services/dictionary_sync.dart';
import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:hive_flutter/hive_flutter.dart';

import 'app/app_scope.dart';
import 'app/app_shell.dart';
import 'models/vocabulary_profile.dart';
import 'screens/onboarding_screen.dart';
import 'services/event_report.dart';
import 'screens/recommended_decks_screen.dart';
import 'services/app_settings.dart';
import 'services/rating_prompt.dart';
import 'services/background_errors.dart';
import 'services/cefr_lexicon.dart';
import 'services/lexicon_pack.dart';
import 'services/photo_intake.dart';
import 'services/photo_store.dart';
import 'services/speaker.dart';
import 'services/tagging_queue.dart';
import 'services/web_fonts.dart';
import 'services/word_database_repository.dart';
import 'services/word_database_store.dart';
import 'services/cloud_sync.dart';
import 'services/word_detail_service.dart';
import 'services/local_vision.dart';
import 'services/text_scan.dart';
import 'services/word_enricher.dart';
import 'services/word_ladder.dart';
import 'theme/mobile_theme.dart';
import 'widgets/background_error_banner.dart';
import 'widgets/tagging_progress.dart';
import 'services/analytics.dart';
import 'services/crash_reporting.dart';
import 'services/card_report.dart';
import 'services/compact_dictionary_stub.dart'
    if (dart.library.ffi) 'services/compact_dictionary.dart';
import 'services/feedback_context.dart';
import 'services/memory_monitor.dart';
import 'widgets/feedback_button.dart';

/// MaterialApp can call its builder with no child during route/bootstrap
/// transitions on Flutter web. Keep the app renderable instead of throwing
/// from a null assertion on a learner's first launch. On wide screens the app
/// fills the window: no fake phone frame or status bar (問題回報 #1771).
Widget appRootBuilder(BuildContext context, Widget? child) =>
    child ?? const SizedBox.shrink();

/// Crash reports (Sentry) only exist when a SENTRY_DSN was compiled in.
Future<void> main() => CrashReporting.instance.run(_start);

Future<void> _start() async {
  WidgetsFlutterBinding.ensureInitialized();
  // 問題回報 #1873: 照片詳情 hit iOS memory warnings at 1.8 GB. Flutter's
  // default decoded-image cache is 100 MB / 1000 images; keep it smaller
  // (images are decoded at display size, so 48 MB holds the screens in use).
  PaintingBinding.instance.imageCache
    ..maximumSizeBytes = 48 << 20
    ..maximumSize = 120;
  // Web only: the Chinese font loads in the background, never blocking the
  // first frame (問題回報 #357); text re-lays out when it arrives.
  unawaited(loadWebCjkFont());
  await Hive.initFlutter();
  await WordDetailService.instance.load();
  final lexicon = await CefrLexicon.load();
  final settings = await AppSettings.open();
  unawaited(RatingPrompt.open().then((p) => p.noteUse()));
  // Photos are recognized on the phone when it can (Apple Vision); only a
  // developer build with a server address uploads them (問題回報 #265).
  AppSettings.localRecognition = await LocalVision.probe();
  TextScan.available = await TextScan.probe();
  // Usage analytics (PostHog). Nothing is sent until 分享使用統計 is on,
  // and nothing is sent without POSTHOG_API_KEY.
  Analytics.instance.sharing = settings.shareUsageStats;
  CrashReporting.instance.sharing = settings.shareUsageStats;
  await Analytics.instance.start();
  // Card #914: anonymous install / retention events (設定 → 隱私 can switch off).
  EventReport.instance.attach(settings);

  final photoStore = await PhotoStore.open();

  Future<WordDatabaseRepository> open(String language) async {
    // The downloaded language pack for this direction (assets/lexicon/).
    // The web page doesn't wait for it (30 MB, 問題回報 #357): DictionarySync
    // fills it from the cached or online dictionary once the app is up.
    if (!kIsWeb) {
      await LexiconPack.instance
          .load(target: language, native: settings.nativeLanguage);
    }
    // 問題回報 #1876: same-meaning words for the level bar, read in the
    // background (English for Traditional Chinese speakers only).
    unawaited(WordLadder.load(target: language, native: settings.nativeLanguage));
    final store = await HiveWordDatabaseStore.open(language: language);
    // Downloaded 卡片集 for this language: 複習 lists the word decks as
    // tiles (問題回報 #648), so they must be known from the start.
    await DeckLibrary.instance.load(language);
    // Database content is shown by the live catalog. Personal collections
    // start empty; existing saved photos and review records stay intact.
    if (store.needsSeed) {
      await store.seed(const WordDatabaseData());
    }
    return WordDatabaseRepository.fromData(
      store.load(),
      language: language,
      store: store,
      // The downloaded language pack first, then the older bundled data.
      lookupDetail: (w) =>
          LexiconPack.instance.detail(w) ??
          // Card #1075: nothing in the pack → the compact offline dictionary.
          CompactDictionary.instance
              .lookup(w, settings.learningLanguage, settings.nativeLanguage)
              ?.toDetail(CompactDictionary.sourceLabel) ??
          // Card #957: the bundled word_db.json is Traditional Chinese only;
          // for any other native language it would show Chinese examples.
          (settings.nativeLanguage == 'zh-TW'
              ? WordDetailService.instance.lookup(w)
              : null),
      profile: UserVocabularyProfile.start(settings.legacyLevel ?? 'A1'),
    )
      ..linkLexicon(LexiconPack.instance, fold: false, refreshWords: false)
      ..onPhotoRemoved = ((p) =>
          photoStore.remove(filePath: p.filePath, storedKey: p.storedKey))
      // 問題回報 #1732: stock 範例照片 added by older builds are not the
      // learner's own pictures.
      ..removeBundledSamplePhotos();
  }

  await CompactDictionary.instance
      .open(settings.learningLanguage, settings.nativeLanguage);
  final repository = await open(settings.learningLanguage);
  GoogleFonts.config.allowRuntimeFetching = false;
  runApp(PhotoEnglishApp(
    repository: repository,
    settings: settings,
    photoStore: photoStore,
    lexicon: lexicon,
    openRepository: open,
  ));
}

class PhotoEnglishApp extends StatefulWidget {
  final WordDatabaseRepository repository;
  final AppSettings settings;
  final PhotoStore photoStore;
  final CefrLexicon lexicon;

  /// Opens the word database of another learning language.
  final Future<WordDatabaseRepository> Function(String language)?
      openRepository;
  final Speaker? speaker;

  /// Background workers (tagging queue, word data); off in widget tests.
  final bool runWorkers;
  final DateTime Function() clock;

  const PhotoEnglishApp({
    super.key,
    required this.repository,
    required this.settings,
    required this.photoStore,
    required this.lexicon,
    this.openRepository,
    this.speaker,
    this.runWorkers = true,
    this.clock = DateTime.now,
  });

  @override
  State<PhotoEnglishApp> createState() => _PhotoEnglishAppState();
}

class _PhotoEnglishAppState extends State<PhotoEnglishApp>
    with WidgetsBindingObserver {
  final _rootNavigator = GlobalKey<NavigatorState>();
  final _navigator = AppNavigatorProxy();
  late WordDatabaseRepository _repository = widget.repository;
  late final _intake =
      PhotoIntake(repository: () => _repository, photoStore: widget.photoStore);
  late final _queue = TaggingQueue(
    repository: () => _repository,
    settings: widget.settings,
    intake: _intake,
    lexicon: () => widget.lexicon,
  );
  late final _enricher = WordEnricher(
    repository: () => _repository,
    settings: widget.settings,
    intake: _intake,
    lexicon: () => widget.lexicon,
    queue: _queue,
  );
  late final Speaker _speaker = widget.speaker ?? DeviceSpeaker();
  late final _cloudSync = CloudSync(
    widget.settings,
    widget.photoStore,
    reload: _reloadData,
    canApply: () => !_navigator.reviewing,
  );

  @override
  void initState() {
    super.initState();
    // 問題回報 #587: queued 意見回饋／卡片回報 are re-sent at start-up and
    // whenever the app comes back to the foreground.
    WidgetsBinding.instance.addObserver(this);
    if (widget.runWorkers) _flushReports();
    _applyRetention();
    widget.settings.addListener(_applyRetention);
    if (widget.runWorkers) {
      _queue.start();
      unawaited(
          DictionarySync.instance.start(widget.settings, () => _repository));
      _enricher.start();
      _cloudSync.start();
      unawaited(widget.photoStore
          .sweepOrphansOnce(HiveWordDatabaseStore.savedPhotoPaths));
      // 問題回報 #824: report when iOS memory runs low; iOS only.
      MemoryMonitor.instance.addReleaser(_releaseSpeakerMemory);
      unawaited(
          MemoryMonitor.instance.start(apiKey: () => widget.settings.apiKey));
    }
  }

  void _releaseSpeakerMemory() {
    if (_speaker case final DeviceSpeaker s) s.releaseMemory();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && widget.runWorkers) {
      _flushReports();
    }
    if (widget.runWorkers &&
        (state == AppLifecycleState.resumed ||
            state == AppLifecycleState.paused)) {
      _cloudSync.syncSoon(Duration.zero);
    }
  }

  void _flushReports() => unawaited(
      CardReportService.instance.flush(apiKey: widget.settings.apiKey));

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    widget.settings.removeListener(_applyRetention);
    if (widget.runWorkers) {
      MemoryMonitor.instance
        ..removeReleaser(_releaseSpeakerMemory)
        ..stop();
    }
    _queue.dispose();
    _enricher.dispose();
    _cloudSync.dispose();
    super.dispose();
  }

  void _applyRetention() =>
      _repository.setDesiredRetention(widget.settings.desiredRetention);

  Future<void> _switchLanguage(String language) async {
    final open = widget.openRepository;
    if (open == null || language == _repository.language) return;
    final next = await open(language);
    widget.settings.learningLanguage = language;
    setState(() => _repository = next);
    _applyRetention();
    unawaited(DictionarySync.instance.refresh());
    _queue.process();
    _enricher.process();
  }

  /// After 從備份還原: the store holds new data (and maybe another
  /// learning language), so open it again.
  Future<void> _reloadData() async {
    final open = widget.openRepository;
    if (open == null) return;
    await _repository.flush();
    final next = await open(widget.settings.learningLanguage);
    setState(() => _repository = next);
    _applyRetention();
    _queue.process();
    _enricher.process();
  }

  Future<void> _finishOnboarding(OnboardingResult r) async {
    final settings = widget.settings;
    settings.nativeLanguage = r.nativeLanguage;
    settings.learningGoals = r.goals;
    settings.interests = r.interests;
    await _switchLanguage(r.learningLanguage);
    _repository.setLevel(r.level, source: r.source);
    settings.onboarded = true;
    // 卡 #891: recommended card sets right after the questions.
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _rootNavigator.currentState?.push(MaterialPageRoute<void>(
          builder: (_) => RecommendedDecksScreen(
              interests: r.interests, goals: r.goals, level: r.level)));
    });
    EventReport.instance.once('onboarded');
    Analytics.instance.capture('onboarding_completed', {
      'learning_language': r.learningLanguage,
      'native_language': r.nativeLanguage,
      'level': r.level.toString(),
      'level_source': r.source.toString(),
      'goals': r.goals.join(','),
      'interests': r.interests.join(','),
    });
  }

  /// 問題回報 #1549: the strip sits above the navigator, outside the
  /// onboarding page's own language preview, so before a native language is
  /// chosen it showed the 中文 source. Use the device language until then.
  Widget _bannerLanguage(Widget child) => widget.settings.onboarded
      ? child
      : UiLanguageScope(
          language: deviceLanguage(
              WidgetsBinding.instance.platformDispatcher.locale),
          child: child);

  @override
  Widget build(BuildContext context) {
    return AppScope(
      repository: _repository,
      settings: widget.settings,
      photoStore: widget.photoStore,
      intake: _intake,
      queue: _queue,
      enricher: _enricher,
      speaker: _speaker,
      lexicon: widget.lexicon,
      navigator: _navigator,
      switchLanguage: _switchLanguage,
      reloadData: _reloadData,
      cloudSync: widget.runWorkers ? _cloudSync : null,
      clock: widget.clock,
      child: ListenableBuilder(
        listenable: widget.settings,
        builder: (context, _) => MaterialApp(
          title: ui(context, '拍照學單字'),
          locale: widget.settings.nativeLanguage == 'zh-TW'
              ? const Locale('zh', 'TW')
              : Locale(widget.settings.nativeLanguage),
          supportedLocales: const [
            Locale('zh', 'TW'),
            Locale('en'),
            Locale('fr')
          ],
          localizationsDelegates: GlobalMaterialLocalizations.delegates,
          debugShowCheckedModeBanner: false,
          theme: MobileTheme.light(),
          navigatorKey: _rootNavigator,
          navigatorObservers: [FeedbackObserver(null)],
          builder: (context, child) => appRootBuilder(
              context,
              FeedbackOverlay(
                navigatorKey: _rootNavigator,
                child: _bannerLanguage(
                  BackgroundErrorBanner(
                    errors: BackgroundErrors.instance,
                    child: TaggingProgress(
                        queue: _queue, child: child ?? const SizedBox.shrink()),
                  ),
                ),
              )),
          home: ListenableBuilder(
            listenable: widget.settings,
            builder: (context, _) => widget.settings.onboarded
                ? AppShell(onNavigatorReady: (n) => _navigator.target = n)
                : OnboardingScreen(
                    lexicon: widget.lexicon,
                    onDone: _finishOnboarding,
                    settings: widget.settings,
                    uiLanguage: deviceLanguage(
                        WidgetsBinding.instance.platformDispatcher.locale)),
          ),
        ),
      ),
    );
  }
}
