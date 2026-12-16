// All interface texts (Turkish). Components keep no text of their own; texts of
// components not reworked yet move here when they are touched.
import type { Screen } from "./app/router";
import type {
  BroadcastNoteCode,
  ConfidenceBand,
  ConfidenceCap,
  Corner,
  CorrectionKind,
  DamageType,
  DecidedBy,
  DecisionType,
  DominanceLevel,
  EdgeStrength,
  EventType,
  ExclusionReason,
  ExclusionSignal,
  FinishMethod,
  FinishSignal,
  Job,
  JobStatus,
  JudgingReason,
  PipelineStage,
  ReasonCode,
  RoundNoteCode,
  RoundSource,
  RoundStatus,
  StrikeOutcome,
  SuggestedFinish,
  TargetZone,
  TimeSource,
} from "./contracts/generated";
import type { Side } from "./model/analysis";

/** Corner names ("Kırmızı köşe", "Mavi köşe" in full). */
export const SIDE_LABEL: Record<Side, string> = { red: "Kırmızı", blue: "Mavi" };

/** Texts drawn on the video overlay (browser canvas). */
export const OVERLAY_LABELS = {
  possibleContact: "olası temas",
  distance: (torsoLengths: string) => `${torsoLengths} gövde boyu`,
} as const;

export const DEMO_LABELS = {
  tag: "DEMO",
  banner: "Tasarım önizlemesi: tüm görüntü, istatistik ve olaylar örnektir; gerçek analiz değildir.",
  watermark: "DEMO · SENTETİK SAHNE",
  /** On every card of the hand-written judging result of the Demo (v2 Bölüm 5). */
  data: "Demo verisi",
  dataHelp: "Bu kartlar Demo için elle yazılmış örnek veridir; gerçek bir analiz ya da AI tahmini değildir.",
} as const;

export const COMMON_LABELS = {
  notFoundTitle: "Sayfa bulunamadı",
  notFoundText: "adresinde bir ekran yok.",
  backToUpload: "Yükleme ekranına dön",
} as const;

/** System status panel in the top bar (API health). */
export const SYSTEM_LABELS = {
  region: "Sistem durumu",
  api: "API",
  apiConnecting: "Bağlanıyor…",
  apiUnreachable: "Ulaşılamıyor",
  apiRunning: "Çalışıyor",
  database: "Veritabanı",
  ready: "Hazır",
  error: "Hata",
  worker: "Analiz işçisi",
  notRunning: "Çalışmıyor",
  device: "İşlem birimi",
  unknown: "Bilinmiyor",
  ffmpeg: "FFmpeg",
  notFound: "Bulunamadı",
  model: "Poz modeli",
  modelReady: "hazır",
  modelMissing: "indirilmedi",
  schema: "Şema",
  schemaBuiltWith: (version: string) => `Arayüz şema v${version} ile derlendi`,
} as const;

/** Texts of the shared ui/ components. */
export const UI_LABELS = {
  notifications: "Bildirimler",
  closeNotification: "Bildirimi kapat",
  uncertain: "belirsiz",
  noValue: "—",
  /** Accessible name of the "?" next to a metric or term. */
  help: (term: string) => `${term}: açıklama`,
} as const;

/** Top bar. */
export const SHELL_LABELS = {
  brand: "Fight Analyzer",
  home: "Fight Analyzer, yükleme ekranı",
  stepsLabel: "Ekranlar",
  steps: { upload: "Yükleme", processing: "İşlem", select: "Seçim", result: "Sonuç" } satisfies Record<Screen, string>,
  stepDisabled: "Önce bir analiz seç veya video yükle",
  // steps before the open screen get a check mark; the shell does not know the job's real state
  stepDone: "önceki adım",
  modeLabel: "Mod",
  modeAnalysis: "Analiz",
  modeDemo: "Demo",
  system: { pending: "Bağlanıyor", bad: "API'ye ulaşılamıyor", ok: "Sistem hazır", warn: "Sistemde sorun var" },
  systemTitle: "Sistem durumu",
  /** Theme menu in the top bar. */
  theme: {
    menu: "Tema",
    button: (current: string) => `Tema: ${current}`,
    light: "Açık",
    dark: "Koyu",
    system: "Sistem",
    /** The computer's own setting, shown next to "Sistem". */
    now: { light: "şu an açık", dark: "şu an koyu" },
  },
} as const;

export const UPLOAD_LABELS = {
  title: "Maç videosunu yükle",
  lead: "Kayıtlı bir maçı yükle, iki dövüşçüyü seç; iskeletler, hareket istatistikleri ve olay zaman çizelgesi videoyla eş zamanlı görünsün.",
  /** The three notes of the intro band. */
  notes: {
    local: "Bilgisayarında işlenir",
    offline: "İnternet gerekmez",
    private: "Video dışarı çıkmaz",
  },
  /** "Nasıl çalışır" strip under the drop area. */
  how: {
    title: "Nasıl çalışır",
    description: "Videodan sonuca dört adım; hepsi bu bilgisayarda.",
    step: (n: number) => `${n}. adım`,
    upload: { title: "Yükle", text: "Kayıtlı maç videosunu seç ya da sürükleyip bırak." },
    process: { title: "İşlenir", text: "Her karede görünen kişilerin iskelet noktaları çıkarılır." },
    select: { title: "Dövüşçüleri seç", text: "Kırmızı ve mavi köşedeki dövüşçüleri işaretle." },
    result: { title: "Sonuç ve hakem kartları", text: "Olaylar, istatistikler ve AI tahmini hakem kartları açılır." },
    // the demo result has no scorecards
    resultDemo: { title: "Sonuç", text: "Olaylar, istatistikler ve zaman çizelgesi açılır." },
  },
  dropLead: "Videoyu buraya sürükleyip bırak",
  chooseFile: "Dosya seç",
  formats: "MP4, MOV, MKV, WEBM, AVI",
  limits: (size: string, minutes: string) => `en fazla ${size} · ${minutes} dk`,
  size: "Boyut",
  duration: "Süre",
  resolution: "Çözünürlük",
  reading: "okunuyor…",
  metaUnreadable: "Tarayıcı bu dosyanın bilgilerini okuyamadı; sunucu FFmpeg ile yine de doğrulayacak.",
  start: "Analizi başlat",
  otherFile: "Başka dosya",
  cancelUpload: "Yüklemeyi iptal et",
  uploadProgress: "Yükleme ilerlemesi",
  verifying: "sunucu doğruluyor…",
  tooLarge: (limit: string) => `Dosya ${limit} sınırını aşıyor.`,
  tooLong: (minutes: string) => `Video çok uzun (sınır ${minutes} dk).`,
  tooShort: (seconds: string) => `Video çok kısa (en az ${seconds} sn).`,
  resolutionTooHigh: (long: number, short: number) => `Çözünürlük çok yüksek (sınır ${long}×${short}).`,
  resolutionTooLow: (short: number) => `Çözünürlük çok düşük (kısa kenar en az ${short} px).`,
  notVideo: (name: string, formats: string) =>
    `“${name}” bir video dosyası gibi görünmüyor. Desteklenen biçimler: ${formats}.`,
  emptyFile: "Dosya boş görünüyor.",
  overMax: "Dosya 20 GB sınırını aşıyor.",
  demoLead: "Demo modunda dosya yüklenmez",
  demoHint: "Sentetik bir örnek sahneyle işlem, seçim ve sonuç ekranlarının tamamını incele.",
  demoStart: "Demo analizini başlat",
} as const;

export const HISTORY_LABELS = {
  title: "Geçmiş analizler",
  description: "Daha önce analiz ettiğin maçlar; yeniden işlemeden açılır.",
  count: (total: string) => `${total} analiz`,
  events: (count: string) => `${count} olay`,
  open: "Aç",
  openNamed: (name: string) => `Aç: ${name}`,
  loading: "Geçmiş analizler yükleniyor",
  errorTitle: "Geçmiş analizler alınamadı",
  errorBefore: "API'ye ulaşılamıyor. Uygulamayı",
  errorAfter: "ile başlattığından emin ol; bağlantı otomatik olarak yeniden denenecek.",
  emptyTitle: "Henüz analiz yok",
  emptyText: "Yukarıdan bir maç videosu yüklediğinde analiz burada listelenir. Tamamlanan analizler yeniden işlenmeden açılır.",
  stale: "Bağlantı kesildi; son bilinen liste gösteriliyor.",
  untitled: (id: string) => `Analiz ${id}`,
  noVideoInfo: "Video bilgisi yok",
  posesReady: (frames: string) => `${frames} kare · pozlar hazır`,
  progress: "İlerleme",
  demoName: "Örnek maç",
  demoMeta: "Sentetik sahne",
  demoRunning: "Demo işleniyor",
  /** The AI result of a completed analysis (v2 Bölüm 5.3): hidden while "Sonucu gizle" is on. */
  resultHidden: "Sonuç gizli",
  resultHiddenTitle: "“Sonucu gizle” açık: sonuç maçı sonuna kadar izleyince ya da “Sonucu göster” ile görünür.",
  resultTitle: (text: string) => `AI tahmini: ${text}`,
  demoResultTitle: (text: string) => `Demo verisi (gerçek sonuç değil): ${text}`,
} as const;

export const PROCESSING_LABELS = {
  previewTitle: "İşlenen kare",
  previewDescription: "Analiz sürerken üzerinde çalışılan kare.",
  previewPoses: "Poz önizleme · tüm kişiler",
  previewPosesDescription: "Bulunan herkesin iskeleti; dövüşçüler henüz seçilmedi.",
  stepsLabel: "Analiz aşamaları",
  panelDescription: "Analiz aşamaları ve toplam ilerleme",
  overall: "Toplam ilerleme",
  overallHelp: "Bütün aşamaların birlikte ne kadar ilerlediğini gösterir; her aşamanın toplamdaki payı farklıdır.",
  eta: "Tahmini kalan süre",
  etaHelp: "Yalnızca şu an süren aşama için, ölçülen hızdan hesaplanır; sonraki aşamaları kapsamaz.",
  etaStage: (stage: string) => `${stage} aşaması için`,
  etaUnknown: "Hesaplanıyor…",
  stale: "Bağlantı kesildi; son bilinen durum gösteriliyor.",
  queued: "Analiz sırada; işçi boşaldığında başlayacak.",
  videoInfo: "Video bilgileri",
  status: { waiting: "Bekliyor", active: "Sürüyor", done: "Tamamlandı", error: "Hata", stopped: "İptal edildi", action: "Seni bekliyor" },
  running: {
    video_prep: "Video analiz kopyasına dönüştürülüyor…",
    pose: "Poz modeli hazırlanıyor…",
    tracking_prep: "Kamera kesimleri ve iz parçaları hazırlanıyor…",
    broadcast: "Scorebug'daki saat ve raunt sınırları okunuyor…",
    tracking: "Dövüşçü kimlikleri video boyunca eşleniyor…",
    events: "Hareketler ve olaylar ölçülüyor…",
    scoring: "Deneysel momentum hesaplanıyor…",
    export: "Dışa aktarılıyor…",
  } satisfies Record<PipelineStage, string>,
  queuedPreview: "Analiz sırada bekliyor.",
  cancelledPreview: "Analiz iptal edildi.",
  failedPreview: "Analiz tamamlanamadı.",
  noPreview: "Önizleme yok.",
  preparing: "Video hazırlanıyor…",
  meta: { status: "Durum", source: "Kaynak", sourceVideo: "Kaynak video", analysisCopy: "Analiz kopyası", model: "Model", video: "Video", duration: "Süre" },
  rotated: (deg: number) => ` · ${deg}° döndürüldü`,
  withAudio: " · sesli",
  silent: " · sessiz",
  constantFps: (num: number | null, den: number | null) => `${num ?? "?"}/${den ?? "?"} fps sabit`,
  frames: (n: string) => `${n} kare`,
  frameOf: (n: string, total: string) => `Kare ${n} / ${total}`,
  untitled: (id: string) => `Analiz ${id}`,
  openResults: "Sonuçları aç",
  selectFighters: "Dövüşçüleri seç",
  prepareCandidates: "Aday kareleri hazırla",
  reselect: "Yeniden seç",
  restart: "Analizi yeniden başlat",
  cancel: "İptal",
  uploadScreen: "Yükleme ekranı",
  newUpload: "Yeni video yükle",
  cancelTitle: "Analiz iptal edilsin mi?",
  cancelBody: "Analiz bu aşamada durdurulur. İstediğinde yeniden başlatabilirsin.",
  cancelKeep: "Vazgeç",
  cancelConfirm: "Analizi iptal et",
  cancelled: "Analiz iptal edildi.",
  restartFailed: (message: string) => `Analiz yeniden başlatılamadı: ${message}`,
  loading: "Analiz bilgisi yükleniyor…",
  notFoundTitle: "Analiz bulunamadı",
  notFoundText: "kimlikli bir analiz kaydı yok.",
  unreachableTitle: "Analiz durumu alınamadı",
  unreachableText: "API'ye ulaşılamıyor; bağlantı otomatik olarak yeniden denenecek.",
  demoNotStartedTitle: "Demo analizi henüz başlatılmadı",
  demoNotStartedText: "Örnek sahne üzerinde işlem adımlarının nasıl ilerlediğini izle.",
  demoStart: "Demo analizini başlat",
  demoRestart: "Demo'yu baştan başlat",
  demoSource: "Sentetik demo sahnesi",
  demoPreview: "İşlenen kare önizlemesi (demo)",
  // pose review player
  framePrev: "‹ Kare",
  frameNext: "Kare ›",
  people: (n: number) => `${n} kişi`,
  loadingShort: "yükleniyor…",
  layers: "Katmanlar",
  skeleton: "İskelet",
  boxes: "Kutular",
  posesFailed: (message: string) => `Poz verisi alınamadı: ${message}`,
  previewFrame: (frame: string, people: number) => `Kare ${frame} · ${people} kişi`,
} as const;

/** Step details on the processing screen (features/processing/steps.ts). */
export const STEP_LABELS = {
  demoPrepDone: "H.264 · sabit 30 fps",
  demoPrepActive: "Video dönüştürülüyor",
  demoPoseFrames: (n: string) => `${n} kare işlendi`,
  demoSelected: "İki dövüşçü seçildi",
  demoSelect: "Kırmızı ve mavi dövüşçüyü seç",
  demoMotion: "Takip, olaylar ve sinyaller",
  demoResults: "Zaman çizelgesi ve istatistikler",
  frames: (done: string, total: string | null) => `${done}${total !== null ? ` / ${total}` : ""} kare`,
  framesPerSecond: (rate: string) => `${rate} kare/sn`,
  seconds: (done: string, total: string | null) => `${done}${total !== null ? ` / ${total}` : ""} sn video`,
  speed: (rate: string) => `${rate}× hız`,
  bytes: (done: string, total: string | null) => `${done}${total !== null ? ` / ${total}` : ""}`,
  fromCache: " · önbellekten",
  prepDone: (w: number, h: number, fps: string, frames: string) => `${w}×${h} · ${fps} fps · ${frames} kare`,
  poseDone: (detections: string, maxPersons: number) => `${detections} kişi tespiti · en fazla ${maxPersons} kişi/kare`,
  prepSummary: (cuts: number, candidates: number) => ` · ${cuts} kamera kesimi · ${candidates} aday kare`,
  roundsSummary: (rounds: number, fromClock: boolean) =>
    rounds === 0 ? " · raunt bulunamadı" : ` · ${rounds} raunt bulundu${fromClock ? " (saatten)" : ""}`,
  autoPartsSummary: (parts: number) => (parts === 0 ? "" : ` · ${parts} dövüş dışı bölüm otomatik dışlandı`),
  anchors: (n: number) => `${n} seçim noktası`,
  trackingDone: (red: string, blue: string, switches: number) =>
    `Kimlik takibi: belirsiz ${red} / ${blue} · olası kimlik değişimi ${switches}`,
  eventsDone: (events: number, cameraPct: number) => ` · ${events} olay · kamera hareketi karelerin %${cameraPct}'inde ölçüldü`,
  momentumReady: (n: number) => `Deneysel momentum hazır · ${n} puan kaydı`,
  trackingReady: "Takip sonuçları hazır",
  awaitingSelection: "Pozlar hazır. Kırmızı ve mavi köşedeki dövüşçüleri seç.",
  stopped: "Analiz bu aşamada durdu.",
  cancelledByUser: "Kullanıcı iptal etti; yeniden başlatılabilir.",
} as const;

export const SELECTION_LABELS = {
  title: "Dövüşçüleri seç",
  /** Numbered guide across the top of the screen. */
  guide: {
    label: "Seçim adımları",
    steps: {
      red: { title: "Kırmızı köşeyi seç", hint: "Karede ya da alttaki kutularda dövüşçüye tıkla." },
      blue: { title: "Mavi köşeyi seç", hint: "Karede ya da alttaki kutularda dövüşçüye tıkla." },
      confirm: { title: "Adları kontrol et ve onayla", hint: "Adı düzeltmek için kalem simgesine tıkla." },
    },
    state: { done: "Tamamlandı", active: "Şimdi", upcoming: "Sırada" },
  },
  candidateLabel: "Aday kare",
  prevCandidate: "Önceki aday kare",
  nextCandidate: "Sonraki aday kare",
  candidateOf: (i: number, n: number, time: string) => `Aday ${i} / ${n} · ${time}`,
  frameAt: (frame: string, time: string) => `Kare ${frame} · ${time}`,
  frameStep: (n: number) => `${n > 0 ? "+" : ""}${n} kare`,
  hint: "Dövüşçülerin net göründüğü bir kare seç. Hakem ve seyirciler seçilmemeli; seçimi kaldırmak için yeniden tıkla.",
  peopleTitle: "Bu karedeki kişiler",
  peopleDescription: "Soldan sağa numaralı. Yüzde, tespit güvenidir.",
  confidenceTerm: "Tespit güveni",
  confidenceHelp: "Poz modelinin bu kutuda bir kişi bulunduğuna duyduğu güven. Kişinin kim olduğunu ya da dövüşçü olup olmadığını göstermez.",
  cornersTitle: "Köşeler",
  cornersDescription: "Kimin hangi köşede olduğunu belirle.",
  person: (n: number) => `Kişi ${n}`,
  personAria: (name: string, confidence: number, side: string | null) =>
    `${name}, tespit güveni yüzde ${confidence}${side ? `, ${side} köşe olarak seçildi; kaldırmak için tıkla` : ""}`,
  cornersLabel: "Köşeler",
  corner: (side: string) => `${side} köşe`,
  stateAbsent: "Bu karede görüntüde yok",
  stateChosen: (person: string) => `Seçildi: ${person}`,
  stateActive: "Karede ya da aşağıda dövüşçüye tıkla",
  stateNext: "Sırada",
  notInView: "Bu karede görünmüyor",
  undo: "Geri al",
  nameLabel: (corner: string) => `${corner} köşe adı`,
  editName: (corner: string, name: string) => `${corner} köşe adı: ${name}. Düzenlemek için tıkla`,
  confirm: "Onayla ve takibi başlat",
  confirmCorrection: "Düzeltmeyi ekle ve yeniden eşle",
  confirmDemo: "Onayla ve devam et",
  sending: "Gönderiliyor…",
  reset: "Seçimi sıfırla",
  keepEarlier: "Önceki seçimleri koru (düzeltme olarak ekle)",
  peopleLoading: "Kişiler yükleniyor…",
  noPeople: "Bu karede kişi tespit edilmedi",
  refereePicked: "Bu demo sahnesinde seçtiğin kişilerden biri hakem. Demo sonuçları yalnızca iki dövüşçü için üretilir; lütfen dövüşçüleri seç.",
  demoStage: "Aday kare (demo)",
  // states of the screen
  loading: "Analiz bilgisi yükleniyor…",
  notFound: "Analiz bulunamadı",
  unreachableTitle: "Analiz durumu alınamadı",
  unreachableText: "API'ye ulaşılamıyor; yeniden deneniyor.",
  processingTitle: "Analiz işleniyor",
  processingText: "Seçim, poz tespiti ve takip hazırlığı bittiğinde yapılabilir.",
  openProcessing: "İşlem ekranını aç",
  noPosesTitle: "Seçim için poz verisi yok",
  noPosesText: "Bu analizde poz tespiti tamamlanmamış.",
  noCandidatesTitle: "Aday kareler hazırlanmamış",
  noCandidatesText: "Bu analiz, takip hazırlığı eklenmeden önce yapılmış. Önbellekteki pozlar kullanılarak hızlıca hazırlanabilir.",
  prepareCandidates: "Aday kareleri hazırla",
  candidatesFailed: "Aday kareler alınamadı",
  candidatesLoading: "Aday kareler yükleniyor…",
  defaultNames: { red: "Dövüşçü 1", blue: "Dövüşçü 2" } satisfies Record<Side, string>,
} as const;

// Record<Union, string> makes the compiler flag any status/stage/event type
// added to the backend contract without a Turkish label.
export const JOB_STATUS_LABELS: Record<JobStatus, string> = {
  queued: "Sırada",
  running: "İşleniyor",
  awaiting_selection: "Seçim bekliyor",
  completed: "Tamamlandı",
  failed: "Başarısız",
  cancelled: "İptal edildi",
};

export const STAGE_LABELS: Record<PipelineStage, string> = {
  video_prep: "Video hazırlama",
  pose: "Poz tespiti",
  tracking_prep: "Takip hazırlığı",
  broadcast: "Raunt tespiti",
  tracking: "Kimlik takibi",
  events: "Olay tespiti",
  scoring: "Puanlama",
  export: "Dışa aktarma",
};

export const EVENT_LABELS: Record<EventType, string> = {
  punch: "Yumruk denemesi",
  kick: "Tekme denemesi",
  knee: "Diz denemesi",
  elbow: "Dirsek denemesi",
  ground_strike: "Yerde vuruş denemesi",
  clinch: "Klinç",
  takedown: "Olası takedown",
  takedown_attempt: "Olası takedown denemesi",
  ground_control: "Yer kontrolü (tahmini)",
  reversal: "Ters çevirme (tahmini)",
  get_up: "Ayağa kalkma",
  submission_attempt: "Olası submission girişimi",
  hidden_grappling: "Görünmeyen grappling (tahmini)",
  knockdown: "Olası knockdown",
  stance_change: "Duruş değişimi",
  other: "Diğer",
};

/**
 * Result screen: fighter card, side panels, momentum card, export tab. The
 * "help" texts are the "?" explanations; each one is written from the
 * computation it describes (backend/fight_analyzer/motion and tracking,
 * model/measured.ts) and says what the number does not show.
 */
export const RESULT_LABELS = {
  header: {
    region: "Dövüşçüler ve momentum",
    corner: (side: string) => `${side} köşe`,
    rename: (side: string) => `${side} köşe adını değiştir`,
    renameTitle: "Adı değiştir",
    nameInput: (side: string) => `${side} köşe dövüşçü adı`,
    swap: "Tarafları değiştir",
    reselect: "Dövüşçüleri yeniden seç",
    export: "Dışa aktar",
  },
  momentum: {
    title: "Momentum",
    help: "Vuruş denemeleri, rakibe doğru ilerleme, tahmini yer kontrolü ve olası büyük olaylardan toplanan, zamanla sönen puanların iki köşe arasındaki payıdır. Deneysel bir göstergedir; kazanma olasılığı ya da hakem puanı değildir.",
    experimental: "Deneysel",
    excluded: "Dışlanan bölüm",
    excludedHelp: "Bu an dışlanan bir bölümde (ör. tekrar): olay sayılmaz, momentum donar.",
    insufficient: "Veri yetersiz",
    insufficientHelp: "Bu anda dövüşçülerden en az biri ölçülemiyor; yeni olay üretilmiyor.",
    meter: "Momentum, kırmızı köşe payı",
    noData: "Veri yok",
    shares: (red: number, blue: number) => `Kırmızı %${red}, mavi %${blue}`,
    caption: "Deneysel momentum — kazanma olasılığı değildir",
  },
  stats: {
    region: (side: string) => `${side} köşe istatistikleri`,
    empty: "Ölçüm verisi yok",
    loading: "Ölçüm verisi yükleniyor…",
    noMotion: "Hareket analizi yapılmadı",
    interval: (from: string, until: string) => `Bu değerler ${from} – ${until} arası içindir`,
    groups: { striking: "Vuruş", movement: "Hareket ve baskı", control: "Kontrol", quality: "Veri kalitesi" },
    outOf100: "/100",
    percent: "%",
    strikeAttempts: {
      label: "Vuruş denemeleri",
      help: "Seçili kapsamda tespit edilen yumruk, diz, dirsek ve yerde (üstten) vuruş denemelerinin sayısı; tekmeler ayrı sayılır. Deneme, vuruşun isabet ettiği anlamına gelmez; tahmini sonuç olay listesinde yazar.",
    },
    kicks: {
      label: "Tekmeler",
      help: "Seçili kapsamda tespit edilen tekme denemelerinin sayısı. Deneme, tekmenin isabet ettiği anlamına gelmez.",
    },
    activity: {
      label: "Aktivite",
      help: "El ve ayak bileklerinin gövdeye göre ortalama hızından türetilen 0–100 arası hareketlilik endeksi; seçili kapsamın ortalamasıdır. İsabet ya da etki ölçmez.",
    },
    pressure: {
      label: "Baskı",
      help: "İki dövüşçü de ayaktayken ölçülebilen sürenin yüzde kaçında bu dövüşçünün rakibine doğru ilerlediğini gösterir.",
    },
    advanceRetreat: {
      label: "İlerleme / geri çekilme",
      help: "Dövüşçünün rakibe yaklaştığı ya da ondan uzaklaştığı sürenin yüzde kaçında ilerlediğini, kaçında geri çekildiğini gösterir. Yerinde durduğu süre sayılmaz.",
    },
    controlTime: {
      label: "Tahmini kontrol süresi",
      help: "Rakip yerdeyken bu dövüşçünün ona yakın ve üstünde göründüğü toplam süre. Yalnızca duruş ve yakınlıktan çıkarılan bir tahmindir; gerçek pozisyon kontrolünü doğrulamaz.",
    },
    majorEvents: {
      label: "Olası büyük olaylar",
      help: "Bu dövüşçüye yazılan olası knockdown ve olası takedown sayısı. Duruş ve konum değişiminden çıkarılır; doğrulanmış değildir ve düşük güvenli olanlar da sayıya dahildir.",
    },
  },
  quality: {
    stateTerm: "Kimlik durumu",
    state: { tracked: "Takipte", occluded: "Örtüşme", uncertain: "Takip belirsiz" },
    stateHelp: "Şu anki kare için. Takipte: kimlik bu karede doğrulandı (örtüşme sırasında karenin kendi görünümüyle). Örtüşme: dövüşçü başka biriyle üst üste ve bu kare görünümle doğrulanamadı ya da kısa süre görünmüyor; kimlik önceki karelerden taşınıyor. Takip belirsiz: kimlik doğrulanamadı; tahmin edilmez ve ölçüm yapılmaz.",
    measurable: {
      label: "Ölçülebilir süre",
      help: "Seçili kapsamdaki dövüş süresinin yüzde kaçında dövüşçünün kimliği doğrulandı ve vücudu yeterince göründü. Bunun dışındaki sürede ölçüm yapılmaz ve olay üretilmez. Dışlanan bölümler dövüş süresi sayılmaz.",
    },
    occluded: {
      label: "Örtüşme",
      help: "Seçili kapsamdaki dövüş süresinin yüzde kaçında dövüşçü başka biriyle üst üsteydi ve kare görünümle doğrulanamadı (ya da 1 saniyeden kısa süre görünmedi). Bu karelerde kimlik önceki karelerden taşınır ve güveni düşer.",
    },
    uncertain: {
      label: "Belirsiz",
      help: "Seçili kapsamda bu dövüşçünün kimliğinin doğrulanamadığı toplam süre. Bu sürede kimlik tahmin edilmez ve ölçüm yapılmaz.",
    },
    longestUncertain: {
      label: "En uzun belirsiz",
      help: "Seçili kapsamda kimliğin kesintisiz olarak doğrulanamadığı en uzun aralığın süresi.",
    },
    identityChanges: {
      label: "Geçici numara değişimi",
      help: "Seçili kapsamda izleyicinin bu dövüşçüye verdiği geçici iz numarasının kaç kez değiştiği (her kamera kesiminde ve iz koptuğunda değişir). Kimliğin değiştiği anlamına gelmez; kimlik her seferinde görünüm ve konumla yeniden eşlenir.",
    },
    tenths: (v: string) => `${v} sn`,
    causesTitle: "Güveni düşüren nedenler",
    causesHelp: "Seçili kapsamdaki dövüş süresinin yüzde kaçında bu neden görüldü. Bir karede birden çok neden olabilir; yüzde 1'in altındakiler gösterilmez.",
    causes: {
      no_footage: "Eksik görüntü (dövüşçü karede bulunamadı)",
      camera: "Uzak ya da kötü kamera açısı",
      overlap: "Örtüşen dövüşçüler",
      image: "Düşük görüntü kalitesi",
    },
    noCauses: "Belirgin bir neden yok",
    noFightTime: "Bu kapsamda dövüş süresi yok",
    outdated: "Bu analiz eski sürümle yapıldı: değerler tüm video içindir, kapsam uygulanmaz. Yeniden işleyince kapsamlı veri kalitesi gelir.",
    legacy: {
      tracked: "Takipte (tüm video)",
      occluded: "Örtüşme (tüm video)",
      uncertain: "Belirsiz (tüm video)",
      longestUncertain: "En uzun belirsiz (tüm video)",
    },
  },
  /** The momentum card of the "Olaylar ve momentum" tab. */
  mpanel: {
    region: "Momentum açıklaması",
    title: "Momentum",
    intro: (halfLife: string) =>
      `Momentum; vuruş denemeleri, ilerleme, tahmini yer kontrolü ve olası büyük olaylardan toplanan, her ${halfLife} saniyede yarıya inen puanların iki köşe arasındaki payını gösteren deneysel bir göstergedir; kazanma olasılığı ya da hakem puanı değildir.`,
    now: "Şu an",
    points: "puan",
    howTitle: "Nasıl hesaplanır?",
    formula: (prior: string, twicePrior: string, halfLife: string) =>
      `Kırmızı payı = 100 × (m₁ + ${prior}) / (m₁ + m₂ + ${twicePrior}), mavi = 100 − kırmızı. m₁ ve m₂ iki köşenin şu anki puan toplamıdır; her puan ${halfLife} saniyede yarıya iner.`,
    paramsTitle: "Model parametreleri (başlangıç tasarım değerleri; doğrulanmış ağırlıklar değildir)",
    params: {
      strike_attempt: "Vuruş denemesi (yumruk, diz, dirsek, yerde vuruş)",
      kick_attempt: "Tekme denemesi (ayrıca yumruk sayılmaz)",
      contact_bonus: "Olası temas eki",
      advance_per_s: "İlerleme (saniye başına)",
      control_per_s: "Tahmini yer kontrolü (saniye başına)",
      knockdown: "Olası knockdown",
      takedown: "Olası takedown",
      min_major_confidence: "Büyük olay için en düşük güven",
      half_life_s: "Yarı ömür",
      prior: "Başlangıç payı (iki tarafa)",
    },
    seconds: "sn",
    noPoints: "Henüz puan yok",
    unattributed: (n: number) =>
      `Kime ait olduğu belirsiz ${n} olay momentuma katılmadı (formül ve ağırlıklar aynı).`,
    unattributedHelp: "Olay anında kimlik güveni eşiğin altındaydı (ör. uzun süre doğrulanamayan bir örtüşme). Yanlış dövüşçüye yazılan puan payı iki kat oynatacağı için bu olaylar momentuma eklenmez; olay listesinde “Kime ait belirsiz” etiketiyle durur.",
    unattributedTerm: "Kime ait belirsiz olaylar",
    source: "Kaynak",
    earned: "Kazanılan",
    current: "Şu an",
    columnsTerm: "Kazanılan ve şu an",
    columnsHelp: "Kazanılan: bu kaynaktan şu ana kadar toplanan puan. Şu an: aynı puanların zamanla sönmüş güncel değeri.",
    pickEvent: "Olay listesinden bir olay seç: bu olayın puanı ve şu anki etkisi burada açıklanır.",
    possibleContact: "Olası temas",
    belowThreshold: (confidence: number, threshold: number) =>
      `Puan yok: kanıt yeterli değil (güven %${confidence}, eşik %${threshold}).`,
    noPointsType: "Bu olay momentum puanı üretmez.",
    // the effect sentence is assembled around bold numbers
    totalFor: (name: string) => `${name} için toplam`,
    atEvent: (name: string) => `puan. Olay anında ${name} payını`,
    raised: "yüzde puan artırdı.",
    nowValue: (time: string) => `Şu an (${time}) değeri`,
    affects: "puan; payı",
    affectsEnd: "yüzde puan etkiliyor.",
    notReached: "Oynatma henüz bu olaya gelmedi.",
    /** Measures the detector stored with an event; unknown keys show as they are. */
    measures: {
      peak_speed: "Tepe hız (gövde boyu/sn)",
      extension: "Rakibe uzanma (uzuv boyu)",
      toward: "Rakibe yönelim (kosinüs)",
      distance: "Mesafe (gövde boyu)",
      duration_s: "Süre (sn)",
      raise: "Ayak yüksekliği (gövde boyu)",
      knee_height: "Diz yüksekliği (gövde boyu)",
      seconds: "Süre (sn)",
      fall_s: "Düşüş süresi (sn)",
      strike_before_s: "Vuruştan sonra (sn)",
      possible_contact: "Öncesinde olası temas",
      close_s: "Yakın temas (sn)",
      on_top_after: "Sonrasında üstte",
      head_jolt: "Rakibin baş hareketi (gövde boyu)",
      impact: "Olası etkili vuruş",
      fold: "Kolun açıklığı (kol boyu)",
      zone_gap: "Hedef bölgeye uzaklık (gövde boyu; 0 ve altı: ulaştı)",
      guard_gap: "Rakibin koruma koluna uzaklık (gövde boyu)",
      head_snap: "Rakibin başının savrulması (gövde boyu)",
      body_push: "Rakibin gövdesinin itilmesi (gövde boyu/sn)",
      leg_buckle: "Vurulan bacağın oynaması (gövde boyu)",
      down_s: "Yerde kalma (sn)",
      hip_share: "Kalça yüksekliği (ayaktaki payı)",
      landed_before: "Öncesinde isabet (tahmini)",
    } as Record<string, string>,
  },
  /** Real-analysis result screen (TrackingResult). */
  screen: {
    majorWarning: { knockdown: "Olası knockdown", takedown: "Olası takedown" } as Record<string, string>,
    posesLoading: "Poz verisi yükleniyor…",
    loading: "Sonuç ekranı yükleniyor…",
    demoStage: "Demo sahnesi ve analiz katmanları",
    recalculating: "Sonuçlar yeniden hesaplanıyor…",
    openProcessing: "İşlem ekranını aç",
    recalcDefault: "Taraflar, seçim ya da dışlanan bölümler değişti.",
    recalcNote: "Pozlar yeniden çıkarılmaz; etkilenen sonuçlar önbellekten birlikte yeniden üretilir, eski sonuç güncelmiş gibi gösterilmez.",
    jobLoading: "Analiz bilgisi yükleniyor…",
    notFound: "Analiz bulunamadı",
    backToUpload: "Yükleme ekranına dön",
    unreachable: "Analiz durumu alınamadı",
    unreachableText: "API'ye ulaşılamıyor; yeniden deneniyor.",
    notYet: "Sonuç henüz yok",
    notYetText: (status: string) => `Bu analizin durumu: ${status}. Sonuçlar analiz tamamlandığında burada görünür.`,
    unreadable: "Sonuç verisi okunamıyor",
    unreadableText: "Analiz tamamlandı ancak sonuç dosyalarını okuma bu sürümde henüz yok.",
    demoTabs: "Demo sonuç ayrıntıları",
    noMotionNote: "Bu analiz hareket ve olay analizi eklenmeden önce tamamlanmış.",
    runMotion: "Hareket analizini çalıştır",
    syncFallback: "Bu tarayıcıda kare geri çağrısı yok; çizimler video zamanından izleniyor (oynarken bir kare sapabilir).",
    others: "Diğer kişiler",
    othersTitle: "Diğer kişiler (O)",
    fullscreen: "Tam ekran",
    fullscreenTitle: "Tam ekran (F)",
    tabsLabel: "Sonuç ayrıntıları",
    tabs: {
      summary: "Özet",
      judging: "Hakem kartları (AI)",
      judgingDemo: "Hakem kartları (Demo)",
      stats: "İstatistikler",
      events: "Olaylar ve momentum",
      quality: "Veri kalitesi",
      export: "Dışa aktar",
    },
    noEvents: "Bu videoda ölçülen olay yok.",
    noMotion: "Hareket analizi yapılmadı.",
  },
  export: {
    region: "Dışa aktarma",
    options: {
      skeleton: { label: "İskeletler", hint: "Kırmızı ve mavi köşenin eklem ve uzuvları" },
      effects: { label: "Olay efektleri", hint: "Vuruş vurgusu, olası temas halkası, olası knockdown/takedown uyarısı" },
      momentum: { label: "Momentum çubuğu", hint: "Üstte isimler ve deneysel momentum yüzdeleri" },
      counters: { label: "Sayaçlar", hint: "İsimlerin altında vuruş ve tekme denemeleri" },
      distance: { label: "Mesafe", hint: "Dövüşçüler arası mesafe çizgisi (gövde boyu)" },
      others: { label: "Diğer kişiler", hint: "Hakem ve seyirciler gri, ince çizgiyle" },
      scoreboard: { label: "Skor şeridi", hint: "Üstte AI hakem kartları: her raunt bittikçe dolar, toplamlar ve bitiş sonucun anında açılır, kararla biten maçta son raundun bitişinde (AI tahmini)" },
    },
    files: { video: "MP4 video", metrics: "Kare metrikleri (CSV)", bundle: "Olaylar ve ayarlar (JSON)" },
    outdated: "Önceki sonuçlardan",
    outdatedHelp: "Bu dosyalar, taraflar ya da seçim değişmeden önceki sonuçlardan üretildi.",
    cancel: "İptal",
    progress: "Dışa aktarma ilerlemesi",
    queued: "Sırada: işçi boşalınca başlar (önceki işler bitince).",
    remaining: (eta: string) => ` · kalan ~${eta}`,
    summary: (frames: number, events: number, redShare: string, hasAudio: boolean) =>
      `${frames} kare · ${events} olay · son karede kırmızı %${redShare} · ${hasAudio ? "ses korundu" : "kaynakta ses yok"}`,
    title: "Paylaşılabilir çıktı",
    lead: "Videonun analiz kopyası, seçilen göstergeler işlenerek MP4 olarak yazılır; ses varsa olduğu gibi korunur. Kare bazlı metrikler (CSV) ile olaylar, momentum kayıtları ve ayarlar (JSON) her zaman eklenir. Sayılar bu ekrandakiyle aynı analiz verisinden hesaplanır. Dosyalar bu bilgisayarda kalır.",
    optionsLegend: "Videoya işlenecekler",
    alwaysShown: "Kimlik örtüşmesi/belirsizliği ve “veri yetersiz” uyarıları seçeneklerden bağımsız olarak videoda gösterilir.",
    queueing: "Kuyruğa alınıyor…",
    start: "Dışa aktarmayı başlat",
    notReady: "Önce hareket analizi ve momentum tamamlanmalı.",
    listTitle: "Dışa aktarmalar",
    listLead: "Dışa aktarma ayrı bir iş olarak arka planda çalışır; bu sırada videoyu izlemeye devam edebilirsin.",
    loading: "Yükleniyor…",
    empty: "Henüz dışa aktarma yok.",
    instant: {
      title: "Hemen indir",
      lead: "Skor kartı ve tablolar bu ekrandaki sonuçtan o anda hazırlanır; video işlenmez. Skor kartı her zaman açık temada, A4 ve baskıya uygundur.",
      scorecardPng: "Skor kartı (PNG)",
      scorecardPdf: "Skor kartı (PDF)",
      roundsCsv: "Raunt istatistikleri (CSV)",
      judgingJson: "Hakem sonucu (JSON)",
      hiddenNote: "Sonuç gizli: indirilen dosyalar maçın sonucunu içerir.",
      notReady: "Hakem sonucu hazır olunca indirilebilir.",
      preview: "Skor kartı önizlemesi",
      previewAlt: "Skor kartının küçük önizlemesi (açık tema)",
      previewHidden: "Sonuç gizli: skor kartı önizlemesi sonucun anına gelince ya da “Sonucu göster” ile açılır.",
      demo: "Demo'da dışa aktarma yok: indirilecek analiz verisi bulunmuyor.",
    },
  },
} as const;

/** Known job error codes shown in plain language; others show the message. */
export const ERROR_LABELS: Record<string, string> = {
  stage_not_implemented: "Bu analiz aşaması bu sürümde henüz uygulanmadı.",
  worker_lost: "Analiz işçisi iş sırasında durdu.",
  internal_error: "Analiz sırasında beklenmeyen bir hata oluştu.",
  unsupported_job_type: "Bu iş türü desteklenmiyor.",
  invalid_job: "Analiz kaydı eksik; kaynak video bulunamadı.",
  source_missing: "Yüklenen kaynak video artık diskte yok.",
  invalid_video: "Dosya çözümlenebilir bir video değil.",
  no_video_stream: "Dosyada video akışı yok.",
  undecodable_video: "Video kareleri çözülemedi; dosya bozuk olabilir.",
  transcode_failed: "Video analiz kopyasına dönüştürülemedi.",
  ffmpeg_unavailable: "FFmpeg bulunamadı.",
  missing_video: "Analiz videosu hazırlanmamış.",
  model_unavailable: "Poz modeli hazırlanamadı.",
  decode_failed: "Analiz videosundan kare okunamadı.",
  pose_failed: "Poz tespiti sırasında hata oluştu.",
  missing_poses: "Takip için poz verisi bulunamadı.",
  missing_tracking_prep: "Takip hazırlığı bulunamadı.",
  missing_tracking: "Kimlik takibi sonucu bulunamadı; dövüşçüleri yeniden seçin.",
  missing_events: "Olay analizi sonucu bulunamadı; hareket analizini yeniden çalıştırın.",
  // model_missing: the server message names the download command, so it is shown as is.
  invalid_selection: "Seçilen kişi bu karede bulunamadı.",
  invalid_export: "Dışa aktarma kaydı eksik ya da bozuk.",
  export_source_missing: "Analiz sonuçları önbellekte bulunamadı; analizi yeniden çalıştırıp tekrar deneyin.",
  encode_failed: "Video dosyası yazılamadı (FFmpeg hatası).",
  export_not_ready: "Dışa aktarmak için analiz tamamlanmış olmalı.",
};

/** Processing steps shown to the user and the backend stages they cover.
 * Fighter selection is a user step between pose detection and tracking. */
export type StepId = "prep" | "pose" | "select" | "motion" | "results";

export const PROCESS_STEPS: readonly { id: StepId; label: string; stages: PipelineStage[] }[] = [
  { id: "prep", label: "Video hazırlama", stages: ["video_prep"] },
  { id: "pose", label: "Poz tespiti", stages: ["pose", "tracking_prep", "broadcast"] },
  { id: "select", label: "Dövüşçü seçimi", stages: [] },
  { id: "motion", label: "Hareket analizi", stages: ["tracking", "events", "scoring"] },
  { id: "results", label: "Sonuç hazırlama", stages: ["export"] },
];

/**
 * What each step does, one line under its name. Written from the pipeline
 * (backend/fight_analyzer/pipeline): "results" has no stage of its own in an
 * analysis, so its line only says what opens; momentum is called experimental
 * and never scoring.
 */
export const PROCESS_STEP_DESCRIPTIONS: Record<StepId, string> = {
  prep: "Video, analiz için sabit kare hızlı bir kopyaya dönüştürülüyor.",
  pose: "Her karede görünen herkesin iskelet noktaları bulunuyor; ardından kamera kesimleri, aday kareler ve scorebug'daki raunt saati hazırlanıyor.",
  select: "Kırmızı ve mavi köşedeki dövüşçüleri sen işaretlersin; analiz bu seçimle sürer.",
  motion: "Seçilen dövüşçüler video boyunca izleniyor; olaylar ve deneysel momentum hesaplanıyor.",
  results: "Zaman çizelgesi, istatistikler ve AI tahmini hakem kartları sonuç ekranında açılır.",
};

/** Demo differs where its synthetic result has less to show (no scorecards). */
export const DEMO_STEP_DESCRIPTIONS: Record<StepId, string> = {
  ...PROCESS_STEP_DESCRIPTIONS,
  results: "Zaman çizelgesi ve istatistikler sonuç ekranında açılır.",
};

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString("tr-TR", { dateStyle: "short", timeStyle: "short" });
}

export function formatBytes(bytes: number): string {
  const units = ["B", "KB", "MB", "GB", "TB"];
  let v = bytes;
  let i = 0;
  while (v >= 1024 && i < units.length - 1) {
    v /= 1024;
    i++;
  }
  return `${v.toLocaleString("tr-TR", { maximumFractionDigits: i === 0 ? 0 : 1 })} ${units[i]}`;
}

/** Screen a job should open on from the history list. */
export function jobScreen(job: Job): "processing" | "result" {
  return job.status === "completed" ? "result" : "processing";
}

const nf = (digits: number) => new Intl.NumberFormat("tr-TR", { maximumFractionDigits: digits });

export function formatNumber(value: number, digits = 0): string {
  return nf(digits).format(value);
}

/** "42 sn", "3 dk 05 sn", "1 sa 02 dk". */
export function formatDuration(seconds: number): string {
  const s = Math.max(0, Math.round(seconds));
  if (s < 60) return `${s} sn`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m} dk ${String(s % 60).padStart(2, "0")} sn`;
  return `${Math.floor(m / 60)} sa ${String(m % 60).padStart(2, "0")} dk`;
}

/**
 * "Maç ayarları" (v2 Bölüm 2): bout format, rounds found on the scorebug and
 * the names read there. Rounds and names are AI estimates from a broadcast
 * graphic; the user's entries always win.
 */
export const MATCH_LABELS = {
  title: "Maç ayarları",
  description: "Raunt sayısı ve videoda bulunan raunt sınırları; puanlama bunlara dayanır.",
  roundsLabel: "Raunt sayısı",
  roundsOption: (n: number) => `${n} raunt`,
  titleFight: "Şampiyonluk maçı",
  titleFightHint: "Açınca raunt sayısı 5 olur; istersen değiştirebilirsin.",
  saving: "Kaydediliyor…",
  found: "Bulunan raunt sınırları",
  none: "Henüz raunt bulunamadı.",
  pending: "Raunt bilgisi bu analizde yok; yeniden işleyince hazırlanır.",
  round: (n: number) => `R${n}`,
  source: {
    ocr: "scorebug saatinden",
    break: "raunt aralarından (düşük güven)",
    manual: "elle girildi",
  } satisfies Record<RoundSource, string>,
  sourceShort: { ocr: "oto", break: "oto", manual: "elle" } satisfies Record<RoundSource, string>,
  confidence: (pct: number) => `güven %${pct}`,
  partial: "kısmi",
  partialHelp: "Raunt videoda tam süresiyle yok: erken bitti (ör. nakavt) ya da kayıt raunt içinde başlıyor veya bitiyor.",
  startExtrapolated: (seconds: string) => `başı saatten geriye hesaplandı (${seconds})`,
  startExtrapolatedHelp: "Raundun ilk saniyelerinde saat okunamadı (bir grafik kapatıyordu ya da scorebug geç geldi). Başlangıç, saatin ilk okunduğu andan geriye hesaplandı; bu yüzden güveni biraz daha düşük. Gerekirse zaman çizelgesinden düzeltebilirsin.",
  clockEnd: (clock: string) => `bitişte kalan süre ${clock}`,
  aiNote: "AI tahmini: raunt sınırları yayın grafiğinden okunur; resmi zamanlama değildir.",
  notes: {
    ocr_unavailable: () => "OCR modeli kurulu değil, saat okunmadı. setup.cmd'yi çalıştır ya da raunt sınırlarını elle gir.",
    clock_not_found: () => "Ekranda saat bulunamadı. Saatin etrafına dikdörtgen çizebilir ya da sınırları elle girebilirsin.",
    roi_unreadable: () => "Çizdiğin alanda saat okunamadı; alanı saatin etrafına daha dar çiz.",
    no_rounds: () => "Saat okundu ama raunt uzunluğunda bir geri sayım bulunamadı.",
    round_number_inferred: (n: number | null) => `R${n ?? "?"}: raunt numarası okunamadı, sırasından çıkarıldı.`,
    rounds_from_breaks: () => "Saat okunamadı; rauntlar pozlardan bulunan raunt aralarından çıkarıldı (düşük güven).",
  } satisfies Record<BroadcastNoteCode, (n: number | null) => string>,
  roundNotes: {
    auto_conflicts_manual: (n: number, other: number | null) =>
      `Otomatik R${n}, elle girdiğin R${other ?? "?"} ile çakıştığı için kullanılmadı.`,
    beyond_scheduled: (n: number) => `Otomatik R${n}, planlanan raunt sayısının dışında kaldı.`,
    out_of_order: (n: number, other: number | null) =>
      `Otomatik R${n}, R${other ?? "?"} ile zaman sırası tutmadığı için kullanılmadı.`,
  } satisfies Record<RoundNoteCode, (n: number, other: number | null) => string>,
  roi: {
    fix: "Saat alanını düzelt",
    auto: "Saat alanı otomatik bulundu.",
    manual: "Saat alanını sen çizdin.",
    hint: "Videodaki saatin etrafına sürükleyerek dar bir dikdörtgen çiz. Klavyeyle: ok tuşları alanı kaydırır (Shift ile daha hızlı), Alt ile boyutunu değiştirir.",
    area: "Saat alanı",
    save: "Kaydet ve saati yeniden oku",
    cancel: "Vazgeç",
    reset: "Otomatiğe dön",
    rereading: "Saat yeniden okunuyor; seçimlerin korunur.",
  },
  names: {
    title: "Scorebug'da okunan adlar",
    read: (left: string | null, right: string | null) => `Sol: ${left ?? "—"} · Sağ: ${right ?? "—"}`,
    apply: "Öneriyi uygula",
    hint: "Yalnızca adı girilmemiş köşeye yazılır; soldaki ad kırmızı köşeye önerilir. Yazdığın bir adın üstüne yazılmaz.",
    nothing: "İki köşenin adı da girilmiş; öneri uygulanmaz.",
  },
  demo: "Demo: örnek raunt verisi; ayarlar kaydedilmez.",
};

/** Result screen: round boundaries on the timeline and the round list. */
export const ROUND_EDIT_LABELS = {
  handle: (n: number, edge: "start" | "end", at: string) =>
    `R${n} ${edge === "start" ? "başlangıcı" : "bitişi"}, ${at}. Ok tuşlarıyla kaydır (Shift ile 5 sn), Delete ile rauntu sil.`,
  add: "Raunt ekle (şu andan)",
  remove: (n: number) => `R${n} rauntunu sil`,
  revert: (n: number) => `R${n}: otomatiğe dön`,
  removed: (n: number) => `Otomatik R${n} kaldırıldı.`,
  noRoom: "Oynatma anında yeni raunt için yer yok (başka bir raunt var ya da raunt sayısı dolu).",
  help: "Sınırları zaman çizelgesinde sürükleyerek ya da tutamacı seçip ok tuşlarıyla düzeltebilirsin; dokunduğun raunt elle girilmiş sayılır ve otomatiği ezer.",
  saving: "Kaydediliyor…",
};

/** Banner on analyses made before the current version (CLAUDE.md: "eski sürümle yapıldı"). */
export const OUTDATED_LABELS = {
  title: "Bu analiz eski sürümle yapıldı — yeniden işle",
  text: "Raunt tespiti, tekrarların otomatik dışlanması, görünüm modeliyle kimlik takibi, veri kalitesi, vuruş sonuçları ve hasar sinyalleri gibi yeni adımların bir kısmı bu analizde yok. Pozlar önbellekten gelir; yeniden işleme birkaç dakika sürer.",
  action: "Yeniden işle",
  busy: "Yeniden işleme başlatılıyor…",
};

/** Uncertainty labels of events added in v2 Bölüm 2c (the older ones are still in model/measured.ts). */
export const EVENT_TAG_LABELS = {
  brief: "Kısa",
  briefHelp: "Rakip hemen ayağa kalktı ya da üste çıktı: saldıran 3 saniyeden kısa üstte kaldı. Tahmindir.",
  inferred: "Kimlik çıkarımı",
  inferredHelp: "Vuruş anında rakibin kimliği doğrulanmadı; vuran dövüşçü yüksek güvenle izlendiği için karşısındaki kişi diğer dövüşçü sayıldı. Listede görünür, ama sayımlara ve momentuma girmez.",
  hidden: "Gizli rakip çıkarımı",
  hiddenHelp: "Dövüşçülerden biri bu sürede ölçülemedi: sarılınca poz modeli iki dövüşçüye çoğunlukla tek iskelet veriyor. Az önce yakın oldukları ya da görünen dövüşçü yerde olduğu için sarılı oldukları tahmin edildi; ayakta mı yerde mi olduğu ayırt edilmez. Ölçüm değildir: sayımlara, kontrol süresine ve momentuma girmez.",
  unattributed: "Kime ait belirsiz",
  unattributedHelp: (pct: number) =>
    `Olay anında dövüşçülerin kimlik güveni düşüktü (%${pct}): olay doğru dövüşçüye yazılmamış olabilir. Hiçbir dövüşçünün sayımına ve momentuma girmez; sahibini “Düzelt” ile belirleyebilirsin.`,
};

/** The user's corrections of the events (v2 Bölüm 3.6). */
export const CORRECTION_LABELS = {
  edit: "Düzelt",
  editAria: (what: string) => `${what} olayını düzelt`,
  editTitle: (what: string, at: string) => `Düzelt: ${what} (${at})`,
  add: "Olay ekle",
  addTitle: (at: string) => `Eksik olay ekle (${at})`,
  injury: "Görünür hasar",
  injuryTitle: (at: string) => `Görünür hasar işareti (${at})`,
  intro: "Düzeltme ayrı saklanır; tespit değişmez. Sayımlar, raunt istatistikleri, hakem kartları ve momentum düzeltilmiş olay listesini kullanır.",
  addIntro: "Olay oynatma anına eklenir. Eklenen olay tespit değildir; listede “Kullanıcı ekledi” etiketiyle durur.",
  injuryIntro: "Kesik, şişlik ya da kanama gibi görünür hasar otomatik tespit edilmez. İşaret, hasar gören dövüşçüye oynatma anında eklenir ve kümülatif hasar sayılır.",
  owner: "Kimin?",
  ownerHelp: "Olayı yapan dövüşçü. “Kime ait belirsiz” bir olayın sahibini belirlemek onu o dövüşçünün sayımına katar.",
  outcome: "Sonuç",
  zone: "Hedef",
  zoneUnknown: "Belirsiz",
  type: "Olay türü",
  who: "Kim yaptı?",
  whoKnockdown: "Knockdown'u yaptıran",
  injured: "Hasar gören",
  duration: "Süre (sn)",
  significant: "Önemli vuruş",
  note: "Not (isteğe bağlı)",
  deleteEvent: "Olay değil (sil)",
  deleteHelp: "Yanlış tespit: listede üstü çizili kalır, hiçbir yere sayılmaz.",
  save: "Kaydet",
  cancel: "Vazgeç",
  saving: "Kaydediliyor…",
  undo: "Geri al",
  undoAria: (what: string) => `${what} düzeltmesini geri al`,
  applied: "Bu olaydaki düzeltmeler",
  kinds: {
    delete: "Silindi",
    owner: "Sahibi düzeltildi",
    outcome: "Sonuç / hedef düzeltildi",
    add: "Kullanıcı ekledi",
    visible_injury: "Görünür hasar",
  } as Record<CorrectionKind, string>,
  tagDeleted: "Silindi",
  tagDeletedHelp: "Kullanıcı bu tespitin olay olmadığını belirtti: hiçbir yere sayılmaz ve efekt gösterilmez. “Düzelt”ten geri alınabilir.",
  tagCorrected: "Düzeltildi",
  tagCorrectedHelp: (was: string) => `Kullanıcı düzeltti. Tespit edilen: ${was}.`,
  tagAdded: "Kullanıcı ekledi",
  tagAddedHelp: "Dedektörün kaçırdığı, kullanıcının eklediği olay; tespit değildir.",
  detectedOwner: (name: string) => `sahibi ${name}`,
  detectedUnattributed: "kime ait belirsiz",
  unmatched: (n: number) => `Karşılığı bulunamayan ${n} düzeltme`,
  unmatchedHelp: "Analiz yeniden işlenince bu düzeltmelerin olayı bulunamadı. Silinmediler ama hiçbir şeyi değiştirmiyorlar; geri alabilirsin.",
  injuryRow: (name: string, at: string) => `Görünür hasar → ${name} (${at})`,
  busy: "Analiz işlenirken düzeltme yapılamaz.",
};

/** The "İstatistikler" tab: round features (v2 Bölüm 3.5), what the judging engine will read. */
export const FEATURE_LABELS = {
  region: "Raunt istatistikleri",
  title: "Raunt istatistikleri",
  estimate: "AI tahmini",
  estimateHelp: "Tek kameradan, 2B iskeletten çıkarılan ölçümler ve kullanıcının düzeltmeleri. Resmi istatistik değildir; güveni düşük değerler öyle işaretlenir.",
  scope: "Kapsam",
  playhead: "Şu ana kadar",
  untilPlayhead: "Oynatma anına kadar",
  bout: "Tüm maç",
  round: (n: number) => `R${n}`,
  loading: "Hesaplanıyor…",
  updating: "Güncelleniyor…",
  failed: "İstatistikler alınamadı.",
  noData: "Bu kapsamda dövüş süresi yok.",
  groups: {
    striking: "Vuruş",
    damage: "Hasar",
    grappling: "Grappling",
    dominance: "Baskınlık ve süre",
    lastResort: "Son çare kriterleri",
    movement: "Hareket ve baskı",
    phases: "Faz dağılımı",
    quality: "Veri kalitesi",
  },
  rows: {
    sigLanded: "Önemli vuruş isabet",
    sigAttempts: "Önemli vuruş deneme",
    head: "Kafaya önemli isabet",
    body: "Gövdeye önemli isabet",
    leg: "Bacağa önemli isabet",
    landed: "Toplam isabet",
    attempts: "Toplam deneme",
    accuracy: "İsabet oranı",
    knockdowns: "Knockdown",
    immediate: "Anlık hasar",
    cumulative: "Kümülatif hasar",
    takedowns: "Takedown",
    takedownAttempts: "Takedown denemesi",
    control: "Yer kontrolü",
    activeControl: "Aktif kontrol",
    clinchControl: "Klinç kontrolü",
    submissions: "Submission girişimi",
    reversals: "Ters çevirme",
    getUps: "Ayağa kalkma",
    oneSided: "Tek taraflı süre",
    pace: "Ofansif tempo (dk)",
    effective: "Etkili süre payı",
    aggressiveness: "Saldırganlık",
    area: "Alan kontrolü",
    measured: "Ölçülebilir süre",
    eventConfidence: "Ortalama olay güveni",
    facingAway: "Sırtı kameraya dönük",
    perMinute: "Dakikada önemli deneme",
    strikeAttempts: "Vuruş denemesi",
    kicks: "Tekme denemesi",
    pressure: "Baskı",
    advance: "İlerleme",
    retreat: "Geri çekilme",
    controlEstimate: "Tahmini kontrol süresi",
    majorEvents: "Olası büyük olay",
  },
  help: {
    striking: "Önemli vuruş: mesafede her vuruş, klinçte ve yerde güçlü vuruşlar. İsabet tahminidir; “sonuç belirsiz” vuruşlar isabet sayılmaz (ıska da sayılmaz).",
    damage: "Bu dövüşçünün rakibine verdiği hasar sinyallerinin şiddet × güven toplamı. Anlık: knockdown, ağır kafa vuruşu, sarsılma, zorunlu geri çekilme, submission tehlikesi. Kümülatif: çıktı düşüşü ve kullanıcının eklediği görünür hasar. Ölçümdür; hakem ağırlığı değildir.",
    grappling: "Yer kontrolü: yerde üstte geçen süre. Aktif kontrol: kontrol sırasında vuruş ya da submission tehdidinin sürdüğü süre. Klinç kontrolü düşük güvenlidir (kafes ölçülmüyor).",
    dominance: "Tek taraflı süre: ölçülen rakip hiçbir şey denemezken ofansta geçen süre. Etkili süre payı: etkili tekniklerin dayatıldığı sürenin dövüş süresine oranı. Güveni düşük değerler işaretlidir.",
    lastResort: "Etkili tekniklerde fark yoksa bakılan kriterler (0–100): saldırganlık (istikrarlı ofansif çaba) ve alan kontrolü (tempoyu, yeri ve pozisyonu belirleme). Oktagon merkezi ölçülmüyor.",
    phases: "Dövüş süresinin grappling durumlarına dağılımı. Ölçülemeyen: bir dövüşçü ölçülemedi; bunun bir kısmı gizli rakip çıkarımıyla “sarılı” tahmin edilir (ölçüm değildir).",
    quality: "Ölçülebilir süre: dövüşçünün doğrulanıp yeterince göründüğü dövüş süresi payı. Sırtı kameraya dönük dövüşçünün vuruşları daha çok kaçar.",
    movement: "Baskı: iki dövüşçü ayaktayken ölçülebilen sürenin yüzde kaçında rakibe doğru ilerlediği. İlerleme ve geri çekilme: rakibe yaklaştığı ya da ondan uzaklaştığı sürenin payı (yerinde durduğu süre sayılmaz). Tarayıcıda kare verisinden hesaplanır; puanlamaya girmez.",
    demo: "Demo: elle yazılmış örnek senaryodan hesaplanır; gerçek analiz değildir.",
  },
  phaseLine: (d: string, c: string, g: string, s: string, u: string, h: string) =>
    `Mesafe ${d} · Klinç ${c} · Yer ${g} · Karmaşa ${s} · Ölçülemeyen ${u} (sarılı tahmini ${h})`,
  unattributed: (n: number, strikes: number) =>
    `Kime ait belirsiz: ${n} olay (${strikes} vuruş) — hiçbir dövüşçünün sayımına girmedi.`,
  corrections: (n: number) => `Bu kapsamda ${n} kullanıcı düzeltmesi uygulandı.`,
  timing: (ms: number, cached: boolean) => `Hesap süresi ${ms.toFixed(0)} ms${cached ? " (önbellekten)" : ""}`,
  seconds: (v: string) => `${v} sn`,
};

/** The event list of the "Olaylar ve momentum" tab (texts moved here in v2 Bölüm 3a). */
export const EVENT_LIST_LABELS = {
  region: "Olay listesi",
  title: "Olaylar",
  bothCorners: "İki köşe",
  cornerFilter: "Köşe filtresi",
  typeFilter: "Olay türü filtresi",
  outcomeFilter: "Vuruş sonucu filtresi",
  emptyTitle: "Olay yok",
  emptyText: "Olay tespiti sonuçları geldiğinde burada zaman sırasıyla listelenir.",
  noneInFilter: "Bu filtrede olay yok.",
  seekTitle: (at: string, preRoll: number) => `${at} anına gider (olaydan ${preRoll} sn önce)`,
  confidenceTitle: "Dedektör güveni; doğruluk garantisi değildir",
  columns: { time: "Zaman", corner: "Köşe", event: "Olay", confidence: "Güven" },
  possible: "Olası",
  /** Short chip names per event type (list rows use EVENT_LABELS). */
  chips: {
    punch: "Yumruk",
    kick: "Tekme",
    knee: "Diz",
    elbow: "Dirsek",
    ground_strike: "Yerde vuruş",
    knockdown: "Olası knockdown",
    takedown: "Olası takedown",
    takedown_attempt: "Takedown denemesi",
    clinch: "Klinç",
    ground_control: "Yer kontrolü",
    reversal: "Ters çevirme",
    get_up: "Ayağa kalkma",
    submission_attempt: "Submission girişimi",
    hidden_grappling: "Görünmeyen grappling",
    stance_change: "Duruş değişimi",
    other: "Diğer",
  } as Record<EventType, string>,
  damageChip: "Hasar sinyalleri",
};

/** What a strike did (v2 Bölüm 3a): estimated from 2D joints, never certain. */
export const STRIKE_LABELS = {
  outcome: { landed: "İsabet", blocked: "Blok", missed: "Iska", unknown: "Sonuç belirsiz" } as Record<StrikeOutcome, string>,
  outcomeHelp: {
    landed: "Vuran uzuv hedef bölgeye ulaştı ve rakip hemen ardından tepki verdi (başın ani savrulması, gövdenin itilmesi ya da bacağın oynaması). Tek kameradan, 2B iskeletten yapılan bir tahmindir.",
    blocked: "Vuran uzuv rakibin ön koluna ya da eldivenine geldi ve hedef bölgede tepki görülmedi. Tahmindir.",
    missed: "Vuran uzuv rakibin hiçbir bölgesine yaklaşmadı. Tahmindir.",
    unknown: "Sonuç ayırt edilemedi: rakip ölçülemedi ya da uzuv 2B görüntüde bölgeyle örtüştü ama net bir tepki yok (önünden geçmiş, sıyırmış ya da hafif isabet etmiş olabilir). Iska anlamına gelmez.",
  } as Record<StrikeOutcome, string>,
  outcomeTitle: (help: string, pct: number | null) => (pct === null ? help : `${help} Sonuç güveni %${pct}.`),
  zone: { head: "Kafa", body: "Gövde", leg: "Bacak" } as Record<TargetZone, string>,
  zoneHelp: "Hedef bölge: vuran uzvun rakibe en çok yaklaştığı bölge.",
  significant: "Önemli",
  significantHelp: "Önemli vuruş: mesafede atılan her vuruş; klinçte ve yerde yalnızca güçlü vuruşlar. İsabet ettiği anlamına gelmez.",
};

/** Damage signals (v2 Bölüm 3a): signs that a fighter was damaged, after the ABC 2025 definition. */
export const DAMAGE_LABELS = {
  types: {
    knockdown: "Olası knockdown",
    heavy_head_strike: "Ağır kafa vuruşu",
    wobble: "Sarsılma",
    forced_retreat: "Zorunlu geri çekilme",
    output_drop: "Çıktı düşüşü",
    submission_danger: "Submission tehlikesi",
    visible_injury: "Görünür hasar",
  } as Record<DamageType, string>,
  help: {
    knockdown: "Rakibin vuruşundan hemen sonra kalçası ya da gövdesi zemine indi (oturma dahil).",
    heavy_head_strike: "Kafaya isabet eden vuruştan sonra baş belirgin biçimde savruldu.",
    wobble: "İsabetten hemen sonra denge kaybı: kalçanın çöküp toparlanması, duruşun ani değişmesi, düzensiz adımlar ya da eldivenin zemine değmesi.",
    forced_retreat: "İsabetten sonraki saniyelerde yalnızca geri çekildi ve hiç vuruş denemedi.",
    output_drop: "Hasardan sonra raundun geri kalanında vuruş temposu ve hareketliliği belirgin biçimde düştü (kümülatif hasar). Yorgunluk ya da taktik de aynı izi bırakabilir.",
    submission_danger: "Tutulan boğma ya da eklem kilidi ve azalan kurtulma hareketleri.",
    visible_injury: "Kullanıcının eklediği görünür hasar işareti.",
  } as Record<DamageType, string>,
  row: (type: string, target: string) => `Hasar: ${type} → ${target}`,
  estimate: "AI tahmini",
  estimateHelp: "Hasar 2B iskeletten doğrudan ölçülemez; bu, dolaylı göstergelerden yapılan bir tahmindir ve kesin değildir.",
  cumulative: "Kümülatif",
  inferred: "Kimlik çıkarımı",
  inferredHelp: "Düşen kişinin kimliği o anda doğrulanamadı; diğer dövüşçü yüksek güvenle ayakta olduğu için düşen kişi o sayıldı. Olası, düşük güvenli.",
  confidenceTitle: "Hasar sinyalinin güveni; doğruluk garantisi değildir",
};

/**
 * Time scope of the side panels (v2 Bölüm 2.5): every metric group shows which
 * stretch of the bout its numbers belong to. The momentum is not scoped: it is
 * the value at the playhead.
 */
export const SCOPE_LABELS = {
  label: "Kapsam",
  group: "Veri kalitesinin kapsamı",
  playhead: "Şu ana kadar",
  round: "Raunt",
  bout: "Tüm maç",
  roundPick: "Raunt seç",
  roundOption: (n: number) => `R${n}`,
  noRounds: "Raunt bulunamadı: önce zaman çizelgesinden raunt ekle.",
  help: "Veri kalitesi bu aralık için hesaplanır. Şu ana kadar: videonun başından oynatma anına. Raunt: seçili rauntun tamamı. Tüm maç: videonun tamamı. Dışlanan bölümler hiçbir kapsamda dövüş süresi sayılmaz.",
  range: (from: string, until: string) => `${from} – ${until}`,
  unattributed: (n: number) => `Kime ait belirsiz: ${n} olay — sayımlara girmedi`,
  unattributedHelp: "Olay anında kimlik güveni eşiğin altındaydı; olay hiçbir dövüşçünün sayımına ve momentuma girmez. Olay listesinde “Düzelt” ile sahibini belirleyebilirsin.",
  /** Shown at the foot of every metric group. */
  note: {
    playhead: (from: string, until: string) => `Şu ana kadar: ${from} – ${until}`,
    round: (n: number, from: string, until: string) => `${n}. raunt: ${from} – ${until}`,
    bout: (from: string, until: string) => `Tüm maç: ${from} – ${until}`,
  },
};

/** The identity summary of the "Takip" tab (texts added in v2 Bölüm 2c). */
export const TRACKING_LABELS = {
  appearance: (red: number, blue: number, third: number) =>
    `Görünüm modeli: kırmızı köşe ${red}, mavi köşe ${blue} örnek; diğer kişiler (hakem vb.) ${third} örnek`,
  appearanceHelp: "Kimlikler, seçiminizden sonra videonun farklı yerlerinden toplanan şort ve gövde görünümü örnekleriyle eşlenir (AI tahmini). Hakem ve köşe ekibi gibi kişiler ayrı sınıftır ve dövüşçü adayı olamaz.",
  appearanceTerm: "Görünüm modeli",
  noAppearance: "Görünüm modeli kurulamadı (yeterli güvenli kesit yok); yalnızca seçim kareleri kullanıldı.",
  extraCuts: (n: number) => `${n} kesim hazırlıkta kaçmış, kimlik katmanında bulundu`,
};

/** The result timeline (texts moved here when it got round editing). */
export const TIMELINE_LABELS = {
  region: "Zaman çizelgesi",
  slider: "Video konumu",
  legend: "Zaman çizelgesi işaretleri",
  punch: "Yumruk",
  handStrikes: "Yumruk, dirsek, yerde vuruş",
  kick: "Tekme",
  knee: "Diz",
  contact: "Olası temas",
  big: "Olası büyük olay",
  span: "Klinç / yer kontrolü",
  hidden: "Görünmeyen grappling (tahmin, sayılmaz)",
  grappling: "Takedown denemesi, ters çevirme, ayağa kalkma, olası submission",
  gap: "Veri yetersiz",
  excluded: "Dışlanan bölüm",
  roundAuto: "Raunt (otomatik)",
  roundManual: "Raunt (elle)",
  curve: "Eğri: deneysel momentum payı (üst kırmızı, alt mavi)",
  noMomentum: "Momentum verisi yok",
  axisTop: "%100 kırmızı",
  axisMid: "%50",
  axisBottom: "%100 mavi",
  roundTitle: (n: number, a: string, b: string, source: string) => `${n}. raunt ${a}–${b} · ${source}`,
  excludedTitle: (a: string, b: string, reason: string | null) =>
    `Dışlanan bölüm ${a}–${b}${reason ? ` · ${reason}` : ""}`,
};

/**
 * "Dışlanan bölümler" (v2 Bölüm 2b): parts that are not live fight time. The
 * automatic ones come from the round boundaries and from broadcast signals
 * (an AI estimate); the user turns them off and on with one click.
 */
export const EXCLUSION_LABELS = {
  title: "Dışlanan bölümler",
  help: "Dışlanan bölüm dövüş süresi sayılmaz: içindeki olaylar listede “Dışlandı” etiketiyle kalır ama sayılmaz ve puan üretmez; ilerleme, kontrol ve ölçülen süre birikmez; momentum bölüm boyunca donar. Otomatik bölümler raunt sınırlarından ve yayın sinyallerinden çıkarılan bir AI tahminidir; yanlış olanı tek tıkla geri alabilirsin.",
  /** Tag of a list row inside an excluded part (the event tags in model/measured.ts use the same word). */
  excludedTag: "Dışlandı",
  none: "Yok",
  auto: "otomatik",
  manual: "elle",
  dismissed: "geri alındı",
  reasons: {
    replay: "Tekrar",
    slow_motion: "Ağır çekim",
    break: "Raunt arası / ara",
    intro: "Giriş",
    post_fight: "Maç sonrası",
    stoppage: "Duraklama",
    timeout: "Mola",
    other: "Diğer",
  } satisfies Record<ExclusionReason, string>,
  signals: {
    outside_rounds: "raunt sınırlarının dışında",
    scorebug_missing: "scorebug ekranda yok",
    replay_label: "tekrar yazısı okundu",
    clock_stopped: "dövüş saati durdu",
    wipe: "logo geçişi",
    slow_motion: "ağır çekim hareket",
  } satisfies Record<ExclusionSignal, string>,
  evidence: (signals: string) => `Dayanak: ${signals}`,
  confidence: (pct: number) => `güven %${pct}`,
  lowConfidence: "düşük güven",
  events: (n: number) => (n === 0 ? "olay yok" : `${n} olay`),
  seek: "Bölümün başına git",
  dismiss: "Geri al",
  dismissTitle: "Otomatik dışlamayı geri al: bölüm yeniden dövüş süresi sayılır",
  restore: "Yeniden dışla",
  restoreTitle: "Bölümü yeniden dışla",
  remove: "Dışlamayı kaldır",
  summary: (total: number, auto: number, manual: number) =>
    total === 0
      ? "Dışlanan bölümlerde olay yok."
      : `Dışlanan bölümlerde ${total} olay sayılmadı (otomatik bölümlerde ${auto}, elle işaretlenenlerde ${manual}).`,
  open: "Bölüm dışla…",
  close: "Kapat",
  formHelp: "Otomatik bulunmayan bir tekrar, ağır çekim ya da ara varsa burada işaretle. Kaydedince momentum hemen yeniden hesaplanır; pozlar ve kimlikler değişmez.",
  startNow: "Başlangıç = şimdiki kare",
  endNow: "Bitiş = şimdiki kare",
  frameValue: (time: string, frame: number) => `${time} (kare ${frame})`,
  reason: "Neden",
  saving: "Kaydediliyor…",
  save: "Dışla",
};

/** Names of the two corners as the judging texts use them. */
export type CornerNames = Record<Corner, string>;
type Param = string | number | null | undefined;
type Params = Record<string, Param>;

const jNum = (v: Param, digits = 2) => (typeof v === "number" ? formatNumber(v, digits) : "—");
const jPct = (v: Param) => (typeof v === "number" ? `%${Math.round(v * 100)}` : "—");
const jHundred = (v: Param) => (typeof v === "number" ? String(Math.round(v * 100)) : "—");
const jSide = (v: Param, n: CornerNames) => (v === "red" ? n.red : v === "blue" ? n.blue : "—");
const jRounds = (v: Param) => (v === null || v === undefined || v === "" ? "—"
  : String(v).split(",").map((x) => `R${x}`).join(", "));
/** "R1'de", "R3'te": the locative suffix after the spoken number. */
const jRoundAt = (v: Param) => {
  const list = v === null || v === undefined || v === "" ? [] : String(v).split(",");
  const last = Number(list[list.length - 1]);
  return list.length === 0 ? "—" : `${jRounds(v)}${[3, 4, 5].includes(last) ? "'te" : "'de"}`;
};
const jClock = (v: Param) => {
  if (typeof v !== "number") return "";
  const s = Math.max(0, Math.floor(v + 1e-6));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};
/** Damage sign names inside a sentence (no case conversion in code: the page is lang="tr"). */
const DAMAGE_INLINE: Record<DamageType, string> = {
  knockdown: "olası knockdown",
  heavy_head_strike: "ağır kafa vuruşu",
  wobble: "sarsılma",
  forced_retreat: "zorunlu geri çekilme",
  output_drop: "çıktı düşüşü",
  submission_danger: "submission tehlikesi",
  visible_injury: "görünür hasar",
};
const jDamageKinds = (p: Params, side: Corner) => Object.entries(p)
  .filter(([k, v]) => k.startsWith(`${side}_`) && typeof v === "number" && v > 0
    && (k.slice(side.length + 1) in DAMAGE_INLINE))
  .map(([k, v]) => `${v} ${DAMAGE_INLINE[k.slice(side.length + 1) as DamageType]}`)
  .join(", ");

const METHOD_TEXT: Record<FinishMethod, string> = {
  unknown: "yöntemi girilmedi",
  decision: "puan kararı",
  ko_tko: "KO/TKO",
  ko: "nakavt (KO)",
  tko: "teknik nakavt (TKO)",
  submission: "submission",
  disqualification: "diskalifiye",
  referee_stoppage: "hakem / doktor durdurması",
  no_contest: "sonuçsuz",
  accidental_foul: "kasıtsız faulle durdurma",
};
const SUGGESTED_TEXT: Record<SuggestedFinish, string> = { ko_tko: "KO/TKO", submission: "Submission", unknown: "yöntemi belirsiz" };
const TIE_BREAK_BY: Record<string, string> = {
  effective: "etkinlik farkı",
  last_resort: "son çare kriterlerinden büyük olanı",
  landed: "önemli isabet sayısı",
  attempts: "önemli deneme sayısı",
};
const NO_DATA_WHY: Record<string, string> = {
  not_recorded: "raunt kayıtta yok",
  excluded: "rauntun tamamı dışlandı",
  no_difference: "veri yok — dövüşçüleri ayıran hiçbir ölçüm yok (tamamlanmış raunda 10-10 verilmez)",
};

/** A reason's text from its code and numbers (the engine gives no text, v2 Bölüm 4.6). */
const REASONS: Record<ReasonCode, (p: Params, n: CornerNames, round: number | null) => string> = {
  effective_techniques: (p, n) =>
    `Etkili teknikler (hasar, baskınlık, süre): etkinlik ${n.red} ${jNum(p.red)} – ${n.blue} ${jNum(p.blue)}, fark ${jPct(typeof p.margin === "number" ? Math.abs(p.margin) : null)}.`,
  aggressiveness: (p, n) =>
    `Etkili tekniklerde fark yok; saldırganlık belirledi (0–100): ${n.red} ${jHundred(p.red)} – ${n.blue} ${jHundred(p.blue)}.`,
  area_control: (p, n) =>
    `Etkili tekniklerde fark yok; alan kontrolü belirledi (0–100): ${n.red} ${jHundred(p.red)} – ${n.blue} ${jHundred(p.blue)}.`,
  tie_break: (p, n) =>
    `Çok yakın: eşitlik ${TIE_BREAK_BY[String(p.by)] ?? "ilk farkla"} bozuldu (${n.red} ${jNum(p.red)} – ${n.blue} ${jNum(p.blue)}). Tamamlanmış raunda 10-10 verilmez.`,
  even_partial: () => "Yarım kalan raunt, kimse üstünlük kuramadı: 10-10.",
  tie_unbroken: () => "Hiçbir ölçüm dövüşçüleri ayırmadı.",
  damage: (p, n) => {
    const side = (c: Corner) => {
      const kinds = jDamageKinds(p, c);
      return `${n[c]} anlık ${jNum(p[`${c}_immediate`])} · kümülatif ${jNum(p[`${c}_cumulative`])}${kinds ? ` (${kinds})` : ""}`;
    };
    return `Hasar: ${side("red")}; ${side("blue")}.`;
  },
  strikes: (p, n) => {
    const side = (c: Corner) => {
      const unknown = p[`${c}_unknown_share`];
      return `${n[c]} beklenen isabet ${jNum(p[`${c}_landed`], 1)} (önemli ${jNum(p[`${c}_significant_landed`], 0)}/${jNum(p[`${c}_significant_attempts`], 0)}${typeof unknown === "number" && unknown > 0 ? `; ${jPct(unknown)} belirsiz sonuçlu vuruşlardan` : ""})`;
    };
    return `Vuruşlar: ${side("red")}; ${side("blue")}.`;
  },
  dominance: (p, n) => {
    const side = (c: Corner) =>
      `${n[c]} aktif kontrol ${jNum(p[`${c}_active_control_s`], 0)} sn, yer kontrolü ${jNum(p[`${c}_control_s`], 0)} sn, tek taraflı ${jNum(p[`${c}_one_sided_s`], 0)} sn, takedown ${jNum(p[`${c}_takedowns`], 0)}, submission girişimi ${jNum(p[`${c}_submission_attempts`], 0)}, etkili süre ${jPct(p[`${c}_time_share`])}`;
    return `Baskınlık ve süre: ${side("red")}; ${side("blue")}.`;
  },
  ten_eight_damage: (p, n) =>
    `10-8: ${jSide(p.side, n)} önemli hasar verdi${p.knockdown ? " (knockdown)" : ""}; raunt farkı ${jPct(p.margin)}.`,
  ten_eight_dominance: (p, n) =>
    `10-8: ${jSide(p.side, n)} ciddi baskınlık (etkili süre ${jPct(p.time_share)}) ve bir miktar hasar; rakibin ofansı neredeyse yok (dakikada ${jNum(p.loser_pace, 1)} deneme).`,
  ten_seven: (p, n) =>
    `10-7: ${jSide(p.side, n)} hasarda ve baskınlıkta ezici (etkili süre ${jPct(p.time_share)}${p.knockdown ? ", knockdown" : ""}).`,
  ten_eight_margin_short: (p, n) =>
    `${jSide(p.side, n)} önemli hasar verdi ama raunt farkı (${jPct(p.margin)}) 10-8 için kısa (en az ${jPct(p.needed)}): 10-9.`,
  no_ten_eight_without_damage: (p, n) =>
    `${jSide(p.side, n)} baskındı ama hasar yok: hasarsız baskınlık 10-8 olmaz.`,
  deduction: (p, n) => {
    const parts = (["red", "blue"] as const).filter((c) => typeof p[c] === "number" && (p[c] as number) > 0)
      .map((c) => `${n[c]} −${p[c]}`);
    return `Hakemin puan kesintisi: ${parts.join(", ") || "—"}${p.rounds ? ` (${jRounds(p.rounds)})` : ""}.`;
  },
  insufficient_data: (p) =>
    `Yetersiz veri: raundun yalnızca ${jPct(p.measured_share)} kadarında iki dövüşçü de ölçülebildi; en olası skor gösteriliyor, güveni düşük.`,
  grappling_unmeasured: (p) =>
    `Grappling ölçülemedi: sürenin ${jPct(p.unknown_share)} kadarında durum bilinmiyor${typeof p.hidden_share === "number" && p.hidden_share > 0 ? ` (${jPct(p.hidden_share)} sarılı tahmini, ölçüm değil)` : ""}. Skor görülen kısma dayanıyor; görülmeyen grappling kimsenin lehine sayılmadı.`,
  round_unmeasured: (p) =>
    `Ölçülemedi: grappling sürenin ${jPct(p.unknown_share)} kadarında görülemedi (eşik ${jPct(p.threshold)}). En olası skor ayrıntıda, güveni düşük.`,
  no_data: (p) => `Puanlanamadı: ${NO_DATA_WHY[String(p.why)] ?? "veri yok"}.`,
  finish: (p, n, round) => p.confirmed
    ? `${jSide(p.side, n)} ${METHOD_TEXT[p.method as FinishMethod] ?? String(p.method)} ile kazandı${round ? `, R${round}${p.time_s != null ? ` ${jClock(p.time_s)}` : ""}` : ""} (kullanıcı girdisi). Bitiş kartlardan önce gelir.`
    : `Kayıtta bitiş bulundu: R${round ?? "?"} ${jClock(p.time_s)}, ${SUGGESTED_TEXT[p.method as SuggestedFinish] ?? String(p.method)}${p.side ? `, ${jSide(p.side, n)}` : ""}. Onaylanana kadar öneridir.`,
  rounds_won: (p, n) =>
    `${jSide(p.side, n)} ${jRounds(p.rounds)} rauntlarını aldı${p.other_rounds ? `, rakibi ${jRounds(p.other_rounds)}` : ""}. Kartlar: ${p.cards}.`,
  round_reason: (p, n, round) => {
    const of = p.of as ReasonCode;
    const text = of in REASONS && of !== "round_reason" ? REASONS[of](p, n, round) : "";
    return `R${round ?? "?"} — ${text}`;
  },
  draw: (p) => `Kartlar berabere: ${p.cards}.`,
  recording_incomplete: (p) =>
    `Kayıt planlanan ${p.scheduled} rauntun sonuna varmıyor${p.through_round ? `; kartlar R${p.through_round} sonuna kadar sayıldı` : ""}. Resmi kazanan gösterilmez.`,
  rounds_unscored: (p) => `Puanlanamayan rauntlar: ${jRounds(p.rounds)}.`,
  unmeasured_pivotal: (p) => `Kesin tahmin yok: ${jRoundAt(p.rounds)} grappling ölçülemedi ve sonucu değiştirebilir.`,
  assumed_decision: () => "Bitiş şekli girilmedi; tüm rauntlar kayıtta olduğu için puan kararı varsayıldı.",
  technical_decision: (p, _n, round) =>
    `Kasıtsız faulle R${round ?? "?"} içinde durdu; ${p.completed} raunt tamamlanmıştı (gereken ${p.needed}): teknik karar, yarım kalan raunt da puanlandı.`,
  no_contest: (p) => p.accidental_foul
    ? `Kasıtsız faulle erken durdu: ${p.completed} raunt tamamlanmıştı, teknik karar için ${p.needed} gerekir. Sonuçsuz.`
    : "Sonuçsuz (kullanıcı girdisi). Kazanan yok.",
  disqualification: (p, n) => `${jSide(p.side, n)} rakibinin diskalifiyesiyle kazandı (kullanıcı girdisi).`,
};

/** The "Hakem kartları (AI)" tab (v2 Bölüm 4c): the ABC 2025 judging engine's result. */
export const JUDGING_LABELS = {
  region: "Hakem kartları",
  estimate: "AI tahmini",
  disclaimer: "Resmi hakem kararı ya da resmi maç sonucu değildir. Momentum puanlamada kullanılmaz.",
  loading: "Hakem kartları hesaplanıyor…",
  failed: "Hakem kartları alınamadı.",
  ruleset: (ruleset: string, weights: string, samples: number) =>
    `Kural seti ${ruleset === "abc_2025" ? "ABC 2025" : ruleset} · ağırlıklar ${weights} · güven ${samples} örnekli Monte Carlo`,
  reason: (r: JudgingReason, n: CornerNames) => REASONS[r.code](r.params, n, r.round ?? null),
  noRounds: "Raunt sınırları yok: her raunt “Puanlanamadı” görünür. Tüm video bir raunt sayılmaz.",
  noRoundsAction: "Raunt sınırlarını girin",
  outcome: {
    title: "Maç sonucu",
    finish: (who: string, method: string, round: number | null, clock: string) =>
      `${who} kazandı — ${method}${round ? `, R${round}${clock ? ` ${clock}` : ""}` : ""}`,
    finishSource: "Kullanıcı girdisi · kartlardan önce gelir",
    suggested: (round: number, clock: string, method: string) => `Bitiş tespit edildi: R${round} ${clock}, ${method}`,
    suggestedWinner: (who: string | null) => (who ? `Önerilen kazanan: ${who}` : "Kazanan videodan çıkarılamadı."),
    suggestedNote: "Onaylanmadan hiçbir şeyi değiştirmez: dışlanan bölümler, momentum ve kayıtlı maç bilgileri aynı kalır.",
    decision: (who: string | null, type: string) => (who ? `${who} — ${type}` : type),
    technical: (who: string | null, type: string) => `Teknik karar: ${who ? `${who} — ${type}` : type}`,
    noContest: "Sonuçsuz (no contest)",
    dq: (who: string) => `${who} diskalifiyeyle kazandı`,
    incomplete: (through: number | null, leader: string | null) =>
      through === null ? "Kayıt tamamlanmadı — puanlanan raunt yok"
        : `Kayıt tamamlanmadı — R${through} sonunda kartlarda ${leader ? `önde: ${leader}` : "eşitlik"}`,
    withheld: (rounds: string) => `Kesin tahmin yok: ${jRoundAt(rounds)} grappling ölçülemedi`,
    cards: "Hakem kartları",
    cardsThrough: (n: number) => `R${n} sonuna kadar`,
  },
  decisionTypes: {
    unanimous: "Oybirliği kararı",
    split: "Bölünmüş karar",
    majority: "Oy çokluğu kararı",
    unanimous_draw: "Oybirliğiyle beraberlik",
    majority_draw: "Oy çokluğuyla beraberlik",
    split_draw: "Bölünmüş beraberlik",
  } satisfies Record<DecisionType, string>,
  method: METHOD_TEXT,
  suggestedMethod: SUGGESTED_TEXT,
  timeSource: {
    clock: "süre scorebug saatinden",
    video: "süre videodaki dövüş süresinden (saat okunamadı)",
    round_end: "raunt sonunda",
    user: "süre kullanıcı girdisi",
  } satisfies Record<TimeSource, string>,
  signals: {
    round_short: "son raunt süresi dolmadan bitti",
    between_rounds: "raunt arasında bitti, sonraki raunt yok",
    clock_stopped: "saat süre varken durdu",
    post_fight: "ardından dövüş görünmüyor",
    recording_continues: "video dövüşsüz sürüyor",
    late_knockdown: "hemen önce olası knockdown",
    late_damage: "hemen önce ağır kafa vuruşu ya da sarsılma",
    late_submission: "hemen önce submission girişimi ya da tehlikesi",
  } satisfies Record<FinishSignal, string>,
  confirm: {
    method: "Yöntem",
    methodHelp: "Video KO ile TKO'yu ayıramaz: knockdown KO demek değildir (ardından yerde vuruşla durdurma çoğu zaman TKO'dur). Biliyorsan KO ya da TKO'yu seç.",
    winner: "Kazanan",
    pickWinner: "Kazananı seç",
    confirm: "Onayla",
    correct: "Düzelt",
    correctHelp: "Öneriyi Maç bilgileri formuna alır; raunt, süre ve yöntemi düzeltip kaydedebilirsin.",
    saving: "Kaydediliyor…",
  },
  table: {
    round: "Raunt",
    judge: (id: string) => `Hakem ${id}`,
    panel: "Raunt sonucu",
    confidence: "Güven",
    details: "Ayrıntı",
    close: "Kapat",
    total: "Toplam",
    totalThrough: (n: number) => `Toplam (R${n} sonuna kadar)`,
    caption: "Üç sanal hakemin raunt skorları (puan kesintileri düşülmüş). Toplamlar kartların saydığı rauntlardan.",
  },
  judges: { A: "Kural metni", B: "Hasar odaklı", C: "Hacim ve kontrol" } as Record<string, string>,
  judgesHelp: "Üç hakem aynı kuralları farklı ağırlıklarla uygular: A kural metni, B hasar odaklı (anlık hasar +%20, kümülatif −%10), C hacim ve kontrol (anlık hasar −%10, kümülatif ve baskınlık +%15).",
  status: {
    complete: "Tamamlandı",
    partial: "Yarım",
    excluded: "Dışlandı",
    no_data: "Puanlanamadı",
  } satisfies Record<RoundStatus, string>,
  notScored: "Puanlanamadı",
  notScoredWhy: {
    not_recorded: "kayıtta yok",
    excluded: "tamamı dışlandı",
    no_difference: "veri yok",
  } as Record<string, string>,
  unmeasured: "Ölçülemedi",
  unmeasuredHelp: "Rauntta grappling çoğunlukla görülemedi (iki dövüşçü sarılınca poz modeli çoğu zaman tek iskelet veriyor). En olası skor ayrıntıda; sonucu değiştirebiliyorsa kazanan açıklanmaz.",
  split: "Hakemler ayrıştı",
  even: "Berabere",
  mostLikely: (score: string) => `en olası ${score}`,
  /** The round a stoppage the user entered ended the bout in: the method and the time, no score. */
  stopMethod: {
    unknown: "Bitiş",
    decision: "Karar",
    ko_tko: "KO/TKO",
    ko: "KO",
    tko: "TKO",
    submission: "Submission",
    disqualification: "Diskalifiye",
    referee_stoppage: "Hakem durdurması",
    no_contest: "Sonuçsuz",
    accidental_foul: "Kasıtsız faul",
  } satisfies Record<FinishMethod, string>,
  stopped: (method: string, clock: string | null) => (clock ? `${method} ${clock}` : method),
  stoppedHelp: "Maç bu rauntta bitti: bitişin olduğu raunt puanlanmaz, toplamlar önceki rauntlardan.",
  stoppedDetails: "Maç bu rauntta bitti; raunt puanlanmadı. Aşağıdakiler bitişe kadar olanlar.",
  stoppedLine: "maç bitti · raunt puanlanmaz",
  /** The rebuilt "Hakem kartları (AI)" tab (v2 Bölüm 5.5). */
  tab: {
    rounds: "Raunt raunt",
    phases: "Faz dağılımı",
    phase: { distance: "Mesafe", clinch: "Klinç", ground: "Yer", scramble: "Geçiş", unknown: "Bilinmiyor" },
    phaseValue: (label: string, time: string, pct: number) => `${label} ${time} (%${pct})`,
    phasesHelp: "Dövüş süresinin mesafe, klinç ve yer durumlarına dağılımı (dışlanan bölümler yok). “Bilinmiyor”: grappling durumu ölçülemedi.",
    phasesNone: "Faz dağılımı bu analizde yok (olay sürümü 5'ten önce işlendi).",
    mirror: "Karşılaştırma",
    mirrorHelp: "Raundun ölçümleri: kırmızı solda, mavi sağda. Sayılar AI tespitidir; resmi istatistik değildir.",
    mirrorLoading: "İstatistikler yükleniyor…",
    mirrorNone: "Bu raunt için istatistik yok.",
    judges: "Üç hakem",
    reasons: "Gerekçeler",
    moments: "Önemli anlar",
    momentsHelp: "Raundu en çok etkileyen saldırılar (Hakem A'nın hesabıyla). Tıklayınca video o ana gider.",
    momentsNone: "Öne çıkan saldırı yok.",
    moment: (label: string, who: string, time: string) => `${label} · ${who} · ${time}`,
    seekMoment: (time: string) => `Videoda ${time} anına git`,
    grade: { good: "İyi", fair: "Orta", poor: "Düşük" } as Record<string, string>,
    gradeLabel: (grade: string) => `Veri kalitesi: ${grade}`,
    gradeHelp: "Raundun ölçümlerine ne kadar güvenilebileceği: iki dövüşçünün de ölçüldüğü süre, takip sorunları ve grappling durumu. Puana girmez; güven düzeyi ayrıca düşer.",
    issue: {
      unmeasured_time: (pct: number) => `ölçülemeyen süre %${pct}`,
      no_footage: (pct: number) => `eksik görüntü %${pct}`,
      camera: (pct: number) => `kamera açısı %${pct}`,
      overlap: (pct: number) => `örtüşme %${pct}`,
      image: (pct: number) => `düşük görüntü kalitesi %${pct}`,
      grappling_unknown: (pct: number) => `grappling ölçülemedi (%${pct})`,
    } as Record<string, (pct: number) => string>,
    noIssues: "belirgin bir sorun yok",
    goTo: (n: number) => `Ayrıntı: R${n}`,
  },
  notFought: "Yapılmadı",
  notFoughtHelp: "Maç daha önce bitti: bu raunt yapılmadı.",
  levels: { very_close: "Çok yakın", low: "Düşük", medium: "Orta", high: "Yüksek" } satisfies Record<ConfidenceBand, string>,
  levelHelp: "Monte Carlo: olaylar kendi güvenleriyle, sahiplik kendi güveniyle örneklenir; olasılık, hakem panelinin aynı sonucu verdiği örneklerin payıdır. Bağımsız doğrulama yapılana kadar düzey en fazla “Orta”.",
  suggestionLevelHelp: "Bitiş önerisinin güveni kayıttaki sinyallerden hesaplanır (raunt erken bitti, saat durdu, ardından dövüş yok, hemen önce knockdown…); Monte Carlo değildir. Doğrulama yapılana kadar düzey en fazla “Orta”.",
  probability: (who: string, pct: number) => `${who} %${pct}`,
  tenEight: (pct: number) => `10-8 ya da daha geniş %${pct}`,
  caps: {
    close: "çok yakın raunt: eşitlik bozularak karar verildi",
    judges_split: "hakemler aynı sonucu vermedi",
    visibility: "kameranın az gördüğü dövüşçünün kaçan vuruşları raundu çevirebilir",
    unknown_outcomes: "sonucu belirsiz vuruşlar raundu çevirebilir",
    unattributed: "kime ait belirsiz olaylar raundu çevirebilir",
    grappling_unmeasured: "grappling ölçülemedi",
    insufficient_data: "yetersiz veri",
    unmeasured: "Ölçülemedi",
    legacy_outcomes: "eski analiz: vuruş sonuçları yok, yeniden işle",
    max_level: "doğrulama yapılmadı: en fazla Orta",
    close_rounds: "çok yakın rauntlar sonucu değiştirebilir",
    low_data_rounds: "verisi zayıf rauntlar sonucu değiştirebilir",
    suggested: "bitiş henüz onaylanmadı",
  } satisfies Record<ConfidenceCap, string>,
  capsTitle: "Güveni düşüren",
  pivotal: (rounds: number[]) => `Sonucu değiştirebilecek rauntlar: ${rounds.map((r) => `R${r}`).join(", ")}`,
  decidedBy: {
    effective_techniques: "Etkili teknikler",
    aggressiveness: "Saldırganlık",
    area_control: "Alan kontrolü",
    tie_break: "Eşitlik bozma (çok yakın)",
    even: "10-10",
  } satisfies Record<DecidedBy, string>,
  details: {
    title: (n: number, status: string) => `R${n} ayrıntısı · ${status}`,
    damageEdge: "Hasar üstünlüğü",
    grapplingEdge: "Güreş ve yer oyunu üstünlüğü",
    edge: (who: string | null, strength: string) => (who ? `${who} (${strength})` : strength),
    strength: { none: "yok", slight: "hafif", clear: "belirgin", large: "büyük", unmeasured: "ölçülemedi" } satisfies Record<EdgeStrength, string>,
    dominance: "Baskınlık düzeyi",
    dominanceLevel: { none: "yok", some: "biraz", serious: "ciddi (10-8 düzeyi)", overwhelming: "ezici (10-7 düzeyi)" } satisfies Record<DominanceLevel, string>,
    significantDamage: "önemli hasar",
    timeShare: "Etkili süre payı",
    topAttacks: "En etkili saldırılar",
    topAttacksHelp: "Hakem A'nın etkinlik hesabına en çok katkı yapan saldırılar; bir vuruş ve yarattığı hasar sinyali tek saldırıdır.",
    evidence: "Kanıt",
    seek: (at: string) => `${at} anına git`,
    unknownEvent: "olay listede yok",
    quality: "Veri kalitesi",
    qualityLine: (measured: string, unknown: string, hidden: string) =>
      `Ölçülebilir süre ${measured} · grappling bilinmiyor ${unknown} (sarılı tahmini ${hidden})`,
    catchLine: (red: string, blue: string) => `Kameranın vuruşları yakalama tahmini: ${red} – ${blue}`,
    countsLine: (unattributed: number, unknownStrikes: number) =>
      `Kime ait belirsiz ${unattributed} olay (kimseye sayılmadı) · sonucu belirsiz ${unknownStrikes} vuruş`,
    legacy: "Bu analiz vuruş sonuçlarından önce yapıldı; yeniden işlenince puanlama daha sağlıklı olur.",
    fightTime: (s: string) => `Dövüş süresi ${s}`,
  },
};

/** "Maç bilgileri": how the bout ended and point deductions (texts moved here in Bölüm 2). */
export const MATCH_EDITOR_LABELS = {
  region: "Maç bilgileri",
  title: "Maç bilgileri",
  userInput: "Kullanıcı girdisi",
  help: "Bitiş şekli ve puan kesintileri videodan güvenilir biçimde çıkarılamaz; buraya girdiğin resmi bilgiler olduğu gibi kullanılır ve kartlardan önce gelir. Raunt sayısı ve raunt sınırları Maç ayarlarından ve zaman çizelgesinden düzenlenir.",
  prefilled: "Bitiş önerisi forma alındı: kontrol et, gerekirse düzelt ve kaydet.",
  changedElsewhere: "Maç bilgileri başka yerden de değişti (ör. raunt kartından kesinti); kaydedersen buradaki hâli geçerli olur. Kontrol et.",
  foulRoundNeeded: "Kasıtsız faulle durdurmada durduğu rauntu seç.",
  pickWinner: "Kazananı seç",
  winnerNeeded: "Bitişte kazananı seç.",
  foulHelp: "Yeterli raunt tamamlandıysa (3 rauntluk maçta 2, 5 rauntlukta 3) teknik karar: yarım raunt da puanlanır ve kartlar karar verir; tamamlanmadıysa sonuçsuz.",
  ending: "Maç nasıl bitti?",
  winner: "Kazanan",
  endRound: "Raunt",
  endTime: "Süre (dk:sn)",
  deductions: "Puan kesintileri",
  noDeductions: "yok",
  deductionRound: "Raunt",
  deductionFighter: "Dövüşçü",
  deductionPoints: "Puan",
  removeDeduction: "Kesintiyi kaldır",
  addDeduction: "Kesinti ekle",
  saving: "Kaydediliyor…",
  save: "Kaydet ve kartları yenile",
  cancel: "Vazgeç",
  finish: {
    unknown: "Bilinmiyor / girilmedi",
    decision: "Puan kararı (maç süresini tamamladı)",
    ko_tko: "KO/TKO",
    ko: "Nakavt (KO)",
    tko: "Teknik nakavt (TKO)",
    submission: "Submission",
    disqualification: "Diskalifiye",
    referee_stoppage: "Hakem / doktor durdurması",
    no_contest: "No contest",
    accidental_foul: "Kasıtsız faulle durdurma",
  } satisfies Record<FinishMethod, string>,
};

/** "Deneysel — kazanma olasılığı değildir": on the momentum curve and on the momentum bar (v2 Bölüm 5.7). */
export const MOMENTUM_NOTE = "Deneysel — kazanma olasılığı değildir";

/** The score strip on top of the result screen (v2 Bölüm 5.1). */
export const STRIP_LABELS = {
  region: "Skor şeridi",
  title: "Hakem kartları",
  estimateHelp: "Üç sanal hakemin ABC 2025 kurallarıyla verdiği raunt skorları (A, B, C sırasıyla). Resmi sonuç değildir.",
  round: (n: number) => `R${n}`,
  total: "Toplam",
  judge: (id: string, score: string) => `Hakem ${id}: ${score}`,
  cellTitle: (n: number, scores: string, panel: string) => `R${n} · ${scores} · ${panel}`,
  winner: (name: string) => `Raundu ${name} aldı`,
  level: "berabere ya da hakemler ayrıştı",
  notFought: "yapılmadı",
  notFoughtSuggested: "bitiş önerisine göre bu raunda gelinmedi",
  current: "oynatılan raunt",
  seekRound: (n: number) => `R${n} başına git`,
  loading: "Kartlar hesaplanıyor…",
  failed: "Kartlar alınamadı",
  actions: "Dövüşçü işlemleri",
  totalsTitle: (through: number | null) => (through ? `Hakem toplamları (R${through} sonuna kadar)` : "Hakem toplamları"),
  through: (n: number) => `R${n} sonuna kadar`,
};

/** The decision line under the score strip (v2 Bölüm 5.1). */
export const DECISION_LABELS = {
  region: "Karar",
  won: (who: string) => `${who} kazandı`,
  suggested: (round: number, clock: string, method: string) => `Bitiş önerisi: R${round} ${clock} · ${method}`,
  suggestedShort: (round: number, clock: string) => `Bitiş önerisi: R${round} ${clock}`,
  awaiting: "onay bekliyor",
  confirm: "Özette onayla",
  technical: "Teknik karar",
  dq: "Diskalifiye",
  through: (n: number) => `R${n} sonuna kadar`,
};

/** The live round card beside the video (v2 Bölüm 5.2). */
export const ROUND_CARD_LABELS = {
  region: "Raunt kartı",
  round: (n: number) => `R${n}`,
  left: (clock: string) => `${clock} kaldı`,
  leftApprox: (clock: string) => `≈${clock} kaldı`,
  clockScorebug: "Kalan süre scorebug saatinden okundu.",
  clockDerived: "Saat okunamadı: kalan süre raunt başından geçen dövüş süresinden hesaplandı (dışlanan bölümler düşüldü).",
  leading: "Şu an önde",
  even: "Henüz fark yok",
  evenHelp: "Oynatma anına kadar iki dövüşçü arasında fark kurulmadı (süren bir raunt 10-10 görünebilir).",
  live: "Oynatma anına kadar olanlardan AI tahmini; raunt sürdükçe değişebilir.",
  liveDemo: "Demo: elle yazılmış örnek eğriler; AI tahmini değildir.",
  bars: { damage: "Hasar", dominance: "Baskınlık", duration: "Süre" },
  barsTitle: "Hasar, baskınlık ve süre",
  barsHelp: "Solda kırmızı, sağda mavi köşe. İnce çizgi 10-8 düzeyidir: hasarda önemli hasar (anlık ya da kümülatif), baskınlıkta ciddi baskınlık, sürede etkili süre payı %50. Çubuk çizgiyi geçmesi tek başına 10-8 demek değildir.",
  barValue: (name: string, pct: number) => `${name}: 10-8 düzeyinin %${pct}'i`,
  ended: (n: number) => `R${n} bitti`,
  cards: "Hakem kartları",
  decidedBy: (text: string) => `Kararı veren: ${text}`,
  why: "Neden?",
  hideWhy: "Gerekçeleri gizle",
  before: (n: number) => `R${n} henüz başlamadı`,
  between: "Raunt arası",
  after: "Maç sonrası",
  noRounds: "Raunt sınırı yok: rauntlar puanlanamaz.",
  noRoundsAction: "Raunt sınırlarını gir",
  loading: "Hesaplanıyor…",
  failed: "Canlı tahmin alınamadı.",
  noData: "Puanlanamadı (veri yok)",
  stopped: (text: string) => `Maç bitti: ${text}`,
  excluded: "Raundun bu kısmı dışlandı: henüz dövüş süresi yok.",
  unmeasured: "Grappling çoğunlukla görülemedi: tahmin zayıf.",
};

/** The "Özet" tab (v2 Bölüm 5.1). */
export const SUMMARY_LABELS = {
  region: "Özet",
  rounds: "Rauntlar",
  roundLine: (n: number) => `R${n}`,
  noResult: "Hakem sonucu henüz yok.",
};

/** "Kendi kartın" next to the AI judges (v2 Bölüm 5.6). */
export const USER_CARD_LABELS = {
  column: "Kendi kartın",
  columnHelp: "Her raundu bir hakem gibi puanla: 10-10, 10-9, 10-8 ya da 10-7. Senin girdin; AI kartlarını değiştirmez. Maç bilgilerine girilen puan kesintileri AI kartlarında olduğu gibi senin kartından da düşülür.",
  none: "—",
  choice: (who: string | null, loser: number) => (who === null ? "10-10 berabere" : `${who} 10-${loser}`),
  select: (round: number) => `R${round}: kendi puanın`,
  saving: "Kaydediliyor…",
  failed: "Kendi kartın kaydedilemedi.",
  deducted: "kesinti düşüldü",
  diff: { same: "Aynı", score: "Farklı skor", winner: "Farklı kazanan" },
  diffHelp: {
    same: "AI paneliyle aynı skor.",
    score: "Kazanan aynı, skor farklı (ör. 10-8 ile 10-9).",
    winner: "AI panelinden farklı kazanan (ya da biriniz berabere verdi).",
  },
  stopped: "Maç bu rauntta bitti: raunt puanlanmaz.",
  total: (who: string | null, score: string, rounds: number) =>
    `Kendi kartın: ${who ? `${who} ` : "berabere "}${score} (${rounds} raunt, kesintiler dahil)`,
  totalNone: "Kendi kartın: henüz puan girmedin.",
  differ: (n: number) => `AI panelinden farklı kazanan: ${n} raunt`,
};

/** "Resmi sonuç" (v2 Bölüm 5.6). */
export const OFFICIAL_LABELS = {
  region: "Resmi sonuç",
  title: "Resmi sonuç",
  userInput: "Kullanıcı girdisi",
  lead: "Resmi kaynaktan (organizasyon, resmi skor kartları) sonucu girersen AI tahminiyle karşılaştırılır. Ayrı bir kayıttır: AI kartlarını değiştirmez. AI tahmininin doğruluğu ölçülürken de kullanılır.",
  hidden: "Sonuç gizli: resmi sonuç ve AI ile uyum, sonucun anına gelince ya da “Sonucu göster” ile açılır.",
  empty: "Resmi sonuç girilmedi.",
  add: "Resmi sonucu gir",
  edit: "Düzenle",
  remove: "Kaldır",
  removeConfirm: "Resmi sonucu kaldır",
  save: "Kaydet",
  cancel: "Vazgeç",
  saving: "Kaydediliyor…",
  method: "Yöntem",
  winner: "Kazanan",
  pickWinner: "Kazananı seç",
  noWinner: "Yok (beraberlik)",
  noWinnerFoul: "Yok (teknik beraberlik ya da sonuçsuz)",
  decisionType: "Karar türü",
  decisionTypeNone: "Belirtilmedi",
  round: "Raunt",
  time: "Süre (dk:sn)",
  judges: "Resmi hakem kartları (isteğe bağlı)",
  judgesHelp: "Raunt skorlarını kırmızı köşe önce, kartta yazdığı gibi yaz: 10-10, 10-9, 10-8, 10-7 ya da mavi kazandıysa 9-10, 8-10, 7-10. Boş bırakılan raunt girilmemiş sayılır.",
  judgeName: (k: number) => `Hakem ${k} adı`,
  judgeLabel: (k: number) => `Hakem ${k}`,
  judgeScore: (k: number, round: number) => `Hakem ${k}, R${round} skoru`,
  methods: {
    decision: "Karar (puanla)",
    ko: "Nakavt (KO)",
    tko: "Teknik nakavt (TKO)",
    ko_tko: "KO/TKO (ayrılmadı)",
    submission: "Submission",
    referee_stoppage: "Hakem / doktor durdurması",
    disqualification: "Diskalifiye",
    accidental_foul: "Teknik karar (kasıtsız faul)",
    no_contest: "Sonuçsuz (no contest)",
    unknown: "—",
  } satisfies Record<FinishMethod, string>,
  problems: {
    winner: "Bitişte kazananı seç.",
    round: "Kasıtsız faulle durdurmada raundu seç.",
    draw: "Beraberlik türünde kazanan olmaz; kazanan varsa beraberlik türü seçme.",
    scores: "Bazı raunt skorları geçersiz: kutuların altındaki uyarıya bak.",
    time: "Süre okunamadı: dk:sn olarak yaz (ör. 3:32).",
  },
  badScore: "Geçersiz skor: 10-10, 10-9, 10-8, 10-7 ya da tersi",
  line: {
    won: (who: string) => `${who} kazandı`,
    draw: "Beraberlik",
    decision: "Karar",
    technical: "Teknik karar",
    technicalNone: "Teknik beraberlik ya da sonuçsuz",
    noContest: "Sonuçsuz",
  },
  judgeLine: (name: string, rounds: string, total: string) => `${name}: ${rounds} = ${total}`,
  apply: "Bitişi resmi sonuçtan uygula",
  applyHelp: "Maç bilgilerine bitiş girilmemiş: resmi sonucun bitişini oraya yazar ve AI kartlarını yeniler (kartlar bitişi kullanıcı girdisi olarak kullanır).",
  applied: "Bitiş Maç bilgilerine yazıldı.",
  agreement: {
    title: "AI ile uyum",
    winner: "Kazanan",
    method: "Yöntem",
    rounds: "Rauntlar",
    totalsOver: (rounds: string) => `Toplamlar (${rounds})`,
    match: {
      same: "aynı",
      different: "farklı",
      none: "AI kesin bir sonuç vermedi",
      input: "senin girdin (AI tahmini değil)",
    },
    roundsLine: (same: number, total: number, differ: string) =>
      `Aynı kazanan: ${same}/${total} raunt${differ ? ` · farklı: ${differ}` : ""}`,
    roundsNone: "Karşılaştırılacak raunt yok (resmi raunt skoru girilmedi ya da AI raundu puanlamadı).",
    officialTotals: (list: string) => `Resmi: ${list}`,
    aiTotals: (list: string) => `AI: ${list}`,
    note: "Toplamlar yalnızca iki tarafın da puanladığı rauntlardan. Tek maçtaki uyum, tahminin doğruluğunu tek başına göstermez: doğruluk birçok maçta ölçülür.",
  },
};

/** "Kesinti ekle" from the round card (v2 Bölüm 5.6). */
export const DEDUCTION_LABELS = {
  add: "Kesinti ekle",
  addTitle: (round: number | null) => (round ? `R${round} için puan kesintisi gir` : "Önce bir raunda git"),
  injury: "Görünür hasar ekle",
  injuryTitle: "Oynatma anına görünür hasar (kesik, şişlik, kanama) bayrağı ekle",
  title: (round: number) => `Puan kesintisi · R${round}`,
  intro: "Hakemin aldığı puanı gir: dövüşçü, puan ve not. Faul videodan tespit edilemez; bu bilgi Maç bilgilerine eklenir ve AI kartlarından ve kendi kartından düşülür.",
  round: "Raunt",
  fighter: "Dövüşçü",
  points: "Puan",
  note: "Not (isteğe bağlı)",
  notePlaceholder: "ör. kasık darbesi",
  save: "Kesintiyi ekle",
  cancel: "Vazgeç",
  saving: "Kaydediliyor…",
  full: "En çok 20 kesinti girilebilir.",
};

/** "Sonucu gizle" (v2 Bölüm 5.3). */
export const REVEAL_LABELS = {
  hidden: "Sonuç gizli",
  hiddenHelp: "Raunt kartları raunt bittikçe, maçın sonucu sonuna gelince açılır.",
  show: "Sonucu göster",
  hide: "Sonucu gizle",
  hideTitle: "Sonucu yeniden gizle: izlenen kısım sıfırlanır, kartlar oynattıkça yeniden açılır. Sonucun ötesindeysen video sonucun açıldığı raundun başına döner.",
  cell: "Sonuç gizli: raundun sonunu izleyince görünür.",
  totals: "Sonuç gizli: toplamlar maçın sonunda görünür.",
  round: "İzleyince görünür",
  ending: "Maçın nasıl bittiği sonuç gizliyken gösterilmez.",
  tab: "Sonuç gizli: izlediğin rauntların kartları görünür; maçın sonucu ve toplamlar sonuna gelince ya da “Sonucu göster” ile açılır.",
  /** Browser tab title on the result screen: at most the names, never the result. */
  title: (red: string, blue: string) => `${red} – ${blue} · Fight Analyzer`,
  appTitle: "Fight Analyzer",
};

/** The decision card over the video (v2 Bölüm 5.4). */
export const VERDICT_LABELS = {
  region: "Karar kartı",
  kicker: "KAZANAN",
  result: "SONUÇ",
  suggestion: "Bitiş önerisi",
  draw: "Beraberlik",
  noContest: "Sonuçsuz",
  dq: "Diskalifiye",
  technical: "Teknik karar",
  at: (round: number, clock: string | null) => (clock ? `R${round} ${clock}` : `R${round}`),
  cards: "Hakem kartları",
  cardsThrough: (n: number) => `Hakem kartları (R${n} sonuna kadar)`,
  why: "Neden kazandı?",
  whyNeutral: "Neden?",
  confidence: (level: string, pct: number) => `Güven: ${level} · %${pct}`,
  estimate: "AI tahmini — resmi sonuç değildir",
  demo: "Demo verisi — gerçek bir sonuç değildir",
  review: "Kartları incele",
  replay: "Tekrar izle",
  replayTitle: (stop: boolean) => (stop ? "Bitişi biraz öncesinden yeniden oynat" : "Maçı ilk rauntun başından yeniden oynat"),
  export: "Dışa aktar",
  close: "Kapat",
  closeAria: "Karar kartını kapat (Esc)",
  open: "Karar kartı",
  openTitle: "Karar kartını videonun üstünde aç",
  confirm: "Özette onayla",
};

/** The "Veri kalitesi" tab (the identity tracking of the earlier "Kimlik takibi" tab, v2 Bölüm 5.7). */
export const QUALITY_TAB_LABELS = {
  region: "Veri kalitesi",
  title: "Veri kalitesi",
  lead: "Kimliklerin seçili kapsamda ne kadar iyi takip edildiği ve güveni düşüren nedenler. Puanlamanın ön koşuludur: yanlış dövüşçüye yazılan olay skoru bozar.",
  noTracking: "Bu analizde kimlik takibi verisi yok.",
};

/** The playback bar under the video. */
export const PLAYBACK_LABELS = {
  region: "Oynatma kontrolleri",
  back: "5 saniye geri",
  backTitle: "5 sn geri (←, Shift+← 1 sn)",
  forward: "5 saniye ileri",
  forwardTitle: "5 sn ileri (→, Shift+→ 1 sn)",
  prevFrame: "Bir kare geri",
  prevFrameTitle: "Bir kare geri (,)",
  nextFrame: "Bir kare ileri",
  nextFrameTitle: "Bir kare ileri (.)",
  play: "Oynat",
  pause: "Duraklat",
  playTitle: "Oynat/duraklat (Boşluk)",
  frame: "Kare",
  fallbackSync: "Yedek senkron",
  rate: "Oynatma hızı",
  layers: "Görüntü katmanları",
  layer: { skeleton: "İskelet", strikes: "Olay efektleri", distance: "Mesafe" },
  layerTitle: (label: string, key: string) => `${label} katmanı (${key})`,
};
