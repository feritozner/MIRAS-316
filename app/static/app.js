const API = "/__waf__/api";
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const esc = value => String(value ?? "").replace(/[&<>"']/g, ch => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[ch]));

/* ===== Çoklu Dil (TR / EN) Sözlüğü ===== */
const I18N = {
  tr: {
    pageTitle: "MIRAS[316] | Güvenlik Operasyon Merkezi",
    "sb.env": "Birincil ortam",
    "sb.workspace": "ÇALIŞMA ALANI",
    "sb.operations": "OPERASYONLAR",
    "sb.sensor": "Sensör durumu",
    "sb.running": "● Çalışıyor",
    "sb.connected": "● Bağlı",
    "sb.lastCheck": "Son kontrol",
    "sb.pinTitle": "Menüyü sabitle / otomatik gizle",
    "sb.logoutTitle": "Çıkış yap",
    "top.workspace": "Çalışma Alanı",
    "nav.dash": "Genel Bakış",
    "nav.events": "Tüm İstekler",
    "nav.pins": "İnceleme Listesi",
    "nav.conf": "WAF Yapılandırması",
    "nav.threats": "Tehdit İzleme",
    "nav.audit": "Denetim Kayıtları",
    "common.live": "Canlı güncelleme",
    "common.refresh": "Yenile",
    "common.searchPh": "IP, path veya etiket ara…",
    "common.loading": "Yükleniyor…",
    "common.eventsUnit": "olay",
    "common.fieldsUnit": "alan",
    "common.noLabel": "etiket yok",
    "status.blocked": "Engellendi",
    "status.detected": "Şüpheli",
    "status.allowed": "İzin verildi",
    "status.banned": "Banlı",
    "badge.blocked": "ENGELLENDİ",
    "badge.detected": "ŞÜPHELİ",
    "badge.allowed": "İZİN VERİLDİ",
    "badge.banned": "BANLI",
    "badge.attacker": "SALDIRGAN (BANSIZ)",
    "badge.former": "BANI KALKTI",
    "th.time": "ZAMAN",
    "th.client": "İSTEMCİ",
    "th.request": "HTTP İSTEĞİ",
    "th.decision": "KARAR",
    "th.scan": "TARAMA",
    "th.labels": "TESPİT ETİKETLERİ",
    "dash.title": "Güvenlik Genel Bakışı",
    "dash.sub": "WAF trafiği, tehdit sinyalleri ve koruma durumunu tek noktadan izleyin.",
    "dash.notice": "Gösterilen metrikler bağlı WAF API'sinden alınır. Olaylar yaklaşık 3 saniyede bir yenilenir.",
    "dash.telemetryCaption": "TELEMETRİ ÖZETİ",
    "dash.telemetrySub": "Son API yanıtına göre",
    "dash.tableTitle": "Şüpheli ve engellenen istekler",
    "dash.tableSub": "Yalnızca saldırı sinyali içeren istekler. Detay için satıra tıklayın.",
    "dash.clearBtn": "Kayıtları temizle",
    "dash.viewAll": "Tüm saldırıları gör",
    "dash.distTitle": "Etiket dağılımı",
    "dash.distFoot": "Tespit edilen kategoriler",
    "dash.distEmpty": "Henüz etiket verisi yok.",
    "dash.postureTitle": "Koruma durumu",
    "dash.modeLabel": "Çalışma modu",
    "dash.confLabel": "Güven eşiği",
    "dash.confLink": "WAF ayarlarını görüntüle",
    "stat.total": "Toplam istek",
    "stat.totalFoot": "İşlenen HTTP trafiği",
    "stat.totalHint": "WAF telemetrisi",
    "stat.blocked": "Engellenen istek",
    "stat.blockedFoot": "Politika tarafından durduruldu",
    "stat.blockedHint": "Block aksiyonu",
    "stat.detected": "Şüpheli istek",
    "stat.detectedFoot": "İnceleme gerektiren sinyaller",
    "stat.detectedHint": "Detection sinyali",
    "stat.params": "Taranan parametre",
    "stat.paramsFoot": "İnceleme kapsamındaki alanlar",
    "stat.paramsHint": "Request inspection",
    "events.title": "Tüm İstekler",
    "events.sub": "WAF'tan geçen tüm istekleri arayın ve inceleyin.",
    "events.clickHint": "Bir satıra tıklayarak detayları açın",
    "filter.from": "Başlangıç",
    "filter.to": "Bitiş",
    "filter.ipPh": "örn. 10.0.",
    "filter.decision": "Karar",
    "filter.all": "Tümü",
    "filter.flagged": "Şüpheli + Engellendi",
    "filter.label": "Saldırı etiketi",
    "filter.reset": "Temizle",
    "det.heading": "Olay analizi",
    "det.findingsCount": "bulgu",
    "det.srcIp": "Kaynak IP",
    "det.method": "Yöntem",
    "det.time": "Zaman",
    "det.scanned": "İncelenen değer",
    "det.colWhere": "KONUM",
    "det.colField": "ALAN",
    "det.colVal": "DEĞER",
    "det.colLabel": "ETİKET",
    "det.colConf": "GÜVEN",
    "det.noFindings": "Bu olay için bulgu yok.",
    "det.reqLine": "İstek satırı",
    "det.reqHeaders": "İstek header'ları",
    "det.reqBody": "İstek gövdesi",
    "det.first16k": " (ilk 16 KB)",
    "det.noBody": "Gövde yok",
    "det.pinTitle": "İnceleme listesine ekle/çıkar",
    "pg.prev": "‹ Önceki",
    "pg.next": "Sonraki ›",
    "pg.page": "Sayfa",
    "pg.records": "kayıt",
    "empty.noMatch": "Filtrelerle eşleşen olay bulunamadı.",
    "empty.noSuspicious": "Şüpheli istek yok.",
    "empty.noEvents": "Gösterilecek istek yok.",
    "empty.noPins": "Henüz işaretli istek yok. Bir satırdaki ☆ simgesine tıklayın.",
    "sys.active": "Aktif",
    "sys.offline": "Bağlantı yok",
    "sys.operational": "Sistem operasyonel",
    "sys.unreachable": "API erişilemiyor",
    "sys.updated": "Güncellendi",
    "sys.apiFailed": "API bağlantısı başarısız",
    "sys.apiActiveSus": "API bağlantısı aktif · {n} şüpheli kayıt",
    "sys.apiActiveAll": "API bağlantısı aktif · {n} kayıt · {p} sayfa",
    "threats.title": "Tehdit İzleme & IP Ban",
    "threats.sub": "Saldırı yapan tüm kaynakları canlı ağ grafiği üzerinde izleyin, bir IP düğümüne tıklayarak saldırı detaylarını inceleyin ve banlayın.",
    "threats.w15": "Son 15 dakika",
    "threats.w60": "Son 1 saat",
    "threats.w1440": "Son 24 saat",
    "threats.w0": "Tümü",
    "threats.activeBansLabel": "Aktif Banlı IP:",
    "threats.viewAllAudit": "Tümünü gör (Denetim Kayıtları)",
    "threats.quickIpPh": "IP adresi (örn. 10.0.0.5)",
    "threats.minHint": "dk (0=kalıcı)",
    "threats.quickBanBtn": "⊘ IP Banla",
    "threats.searchPh": "Grafikte IP veya saldırı etiketi filtrele…",
    "threats.resetView": "Sıfırla",
    "threats.gateway": "Güvenlik ağ geçidi",
    "threats.protectedApp": "Korunan uygulama",
    "threats.legBanned": "Banlı IP",
    "threats.legBlocked": "Engellenen kaynak",
    "threats.legDetected": "Şüpheli kaynak",
    "threats.legForwarded": "Uygulamaya iletilen trafik",
    "threats.graphHint": "Düğüme tıklayın · Sürükleyerek gezin · Tekerlek ile yakınlaştırın",
    "threats.sourcesUnit": "kaynak",
    "threats.attacksUnit": "saldırı",
    "threats.kpiAttackers": "Saldırgan kaynak",
    "threats.kpiEvents": "Toplam saldırı",
    "threats.kpiBlocked": "Engellenen",
    "threats.kpiDetected": "Şüpheli",
    "threats.kpiBanned": "Aktif Banlı IP",
    "threats.kpiTop": "En sık saldırı",
    "threats.emptyTitle": "Saldırı kaynağı yok",
    "threats.emptyFilter": "Arama filtresiyle eşleşen IP bulunamadı.",
    "threats.emptyWindow": "Seçili zaman aralığında saldırı tespit edilmedi.",
    "threats.inspEmptyTitle": "Bir IP düğümü seçin",
    "threats.inspEmptySub": "Yaptığı saldırıların detaylarını görmek ve IP'yi banlamak için grafikteki herhangi bir IP düğümüne tıklayın.",
    "threats.lastSeen": "Son görülme:",
    "threats.openInEvents": "Tüm İstekler'de aç →",
    "threats.currentlyBanned": "⊘ Bu IP şu an banlı",
    "threats.permBan": "Kalıcı ban",
    "threats.left": "kaldı",
    "threats.reason": "Neden:",
    "threats.unbanBtn": "Banı Kaldır",
    "threats.banTitle": "⊘ IP Adresini Banla",
    "threats.p15m": "15 dk",
    "threats.p1h": "1 saat",
    "threats.p24h": "24 saat",
    "threats.pPerm": "Kalıcı",
    "threats.minInputPh": "Dakika (0=kalıcı)",
    "threats.banBtn": "⊘ Banla",
    "threats.rebanBtn": "⊘ Tekrar Banla",
    "threats.statTotal": "Toplam",
    "threats.statBlocked": "Engellenen",
    "threats.statDetected": "Şüpheli",
    "threats.triedLabels": "Denenen saldırı türleri",
    "threats.noLabels": "Kayıtlı saldırı etiketi yok.",
    "threats.attackHistory": "Yaptığı saldırılar ve payload detayları",
    "threats.noIpEvents": "Bu IP için kayıtlı olay bulunamadı.",
    "threats.loc": "Konum:",
    "threats.conf": "Güven:",
    "audit.title": "Denetim Kayıtları",
    "audit.sub": "Aktif banlı IP'leri, saldırı yapan fakat banlı olmayan IP'leri ve banı kalkmış IP geçmişini tek ekrandan filtreleyin ve yönetin.",
    "audit.statusFilter": "IP Durumu",
    "audit.stBanned": "Aktif Banlı IP'ler",
    "audit.stAttacker": "Saldırı Yapan (Banlı Olmayan)",
    "audit.stFormer": "Banı Kalkan IP'ler",
    "audit.searchLabel": "IP veya Neden Ara",
    "audit.searchPh": "örn. 192.0.2. veya sqli…",
    "audit.colIp": "IP ADRESİ",
    "audit.colStatus": "DURUM",
    "audit.colAttacks": "SALDIRI ÖZETİ",
    "audit.colLabels": "TESPİT ETİKETLERİ",
    "audit.colBanInfo": "BAN BİLGİSİ / GEÇMİŞİ",
    "audit.colLastSeen": "SON GÖRÜLME",
    "audit.colActions": "İŞLEM",
    "audit.kpiTotal": "Toplam Kayıtlı IP",
    "audit.kpiBanned": "Aktif Banlı IP",
    "audit.kpiAttacker": "Saldırı Yapan (Bansız)",
    "audit.kpiFormer": "Banı Kalkan IP",
    "audit.noBanRecord": "Hiç banlanmadı",
    "audit.unbannedManual": "Manuel kaldırıldı",
    "audit.unbannedExpired": "Süresi doldu",
    "audit.viewRequests": "İstekler",
    "audit.empty": "Filtrelerle eşleşen IP kaydı bulunamadı.",
    "pins.title": "İnceleme Listesi",
    "pins.sub": "İşaretlediğiniz istekler burada saklanır. Ayrıntıları açmak için satıra tıklayın.",
    "conf.title": "WAF Yapılandırması",
    "conf.sub": "Korunan uygulamayı, inceleme kapsamını ve engelleme politikalarını yönetin.",
    "conf.guideTitle": "Yapılandırma rehberi",
    "conf.guideText": "Üretim ortamında engelleme moduna geçmeden önce izleme modunda yeterli süre gözlem yapın.",
    "conf.guide1": "Önce tespit kurallarını doğrulayın.",
    "conf.guide2": "Gürültülü etiketleri kontrollü biçimde değerlendirin.",
    "conf.guide3": "Loglarda hassas header'ları maskeleyin.",
    "conf.noteTitle": "Canlıya alma notu",
    "conf.noteText": "Kaydedilen ayarlar sunucu tarafından doğrulanır ve bir sonraki istekten itibaren uygulanır. Değişiklik sonrası olay akışını ve uygulama sağlığını kontrol edin.",
    "conf.wafDisabled": "WAF devre dışı",
    "conf.wafActive": "WAF koruması aktif",
    "conf.modeBlock": "Engelleme modu",
    "conf.modeMonitor": "İzleme modu",
    "conf.disabledShort": "Devre dışı",
    "conf.postureActiveText": "Politika motoru yapılandırmaya göre çalışıyor",
    "conf.postureOffText": "Trafik koruma politikaları uygulanmıyor",
    "conf.s1Title": "GENEL POLİTİKA",
    "conf.s1Desc": "WAF motorunun davranışını belirleyin.",
    "conf.logValidTitle": "Geçerli istekleri geçici kaydet (deneysel)",
    "conf.logValidDesc": "Yalnızca bellekte son 1000 istek tutulur, 5 dakikada bir silinir. Veritabanına yazılmaz.",
    "conf.enabledTitle": "WAF motoru aktif",
    "conf.enabledDesc": "Kapalıyken trafik incelenmez ve loglanmaz, istekler doğrudan iletilir.",
    "conf.xffTitle": "X-Forwarded-For'a güven",
    "conf.xffDesc": "İstemci IP'si bu başlıktan alınır. Yalnızca WAF bir load balancer arkasındaysa açın.",
    "conf.modeField": "Çalışma modu",
    "conf.modeOptMonitor": "İzleme — yalnızca logla",
    "conf.modeOptBlock": "Engelleme — 403 döndür",
    "conf.modeHelp": "İzleme: istek geciktirilmez, analiz arka planda yapılır. Engelleme: analiz beklenir, eşleşen istek reddedilir.",
    "conf.minConfField": "Minimum güven skoru",
    "conf.minConfHelp": "Bu eşiğin altındaki tespitler yok sayılır. Skor, üç modelin (RF, ET, GB) toplam saldırı olasılığına bağlıdır.",
    "conf.s2Title": "KORUNAN UYGULAMA",
    "conf.s2Desc": "Reverse proxy hedefi ve bağlantı ayarları.",
    "conf.targetUrl": "Hedef URL",
    "conf.targetUrlHelp": "WAF'ın yönlendireceği uygulama adresi (http:// veya https://). WAF'ın kendi adresini yazmayın.",
    "conf.timeout": "Zaman aşımı (saniye)",
    "conf.timeoutHelp": "Hedef uygulamaya giden istek için maksimum süre (0–300).",
    "conf.connOpts": "Bağlantı seçenekleri",
    "conf.preserveHost": "Orijinal Host başlığını koru",
    "conf.preserveHostDesc": "Açıksa istemcinin Host değeri hedefe aynen iletilir.",
    "conf.verifyTls": "Hedef TLS sertifikasını doğrula",
    "conf.verifyTlsDesc": "Yalnızca https:// hedeflerde etkilidir.",
    "conf.s3Title": "İNCELEME KAPSAMI",
    "conf.s3Desc": "İstek içinde hangi alanların analiz edileceğini ve limitleri belirleyin.",
    "conf.inspPath": "URL path",
    "conf.inspQuery": "Query parametreleri",
    "conf.inspHeaders": "HTTP header'ları",
    "conf.inspCookies": "Cookie değerleri",
    "conf.inspBody": "Request body",
    "conf.inspBodyDesc": "JSON, XML, form, multipart ve ham içerik.",
    "conf.inspWs": "WebSocket mesajları",
    "conf.inspWsDesc": "Canlı WebSocket bağlantı (frame) mesajlarındaki JSON, Socket.IO, XML ve düz metin yüklerini inceler.",
    "conf.wsCloseOnBlock": "Saldırıda WebSocket bağlantısını kes",
    "conf.wsCloseOnBlockDesc": "Açıksa engellenen mesajda bağlantı 1008 koduyla kapatılır; kapalıysa yalnızca saldırı mesajı düşürülür.",
    "conf.wsMaxKb": "Maksimum WebSocket mesaj boyutu (KB)",
    "conf.wsMaxKbHelp": "Tek bir WebSocket frame/mesajı için incelenecek maksimum boyut (1–10240 KB).",
    "conf.maxBodyKb": "Maksimum body boyutu (KB)",
    "conf.maxBodyKbHelp": "İzleme modunda bundan büyük gövdeler incelenmez. Engelleme modunda \"DoS Koruması\" bölümündeki seçenek açıksa reddedilir (1–102400).",
    "conf.maxItems": "İstek başına maksimum parametre",
    "conf.maxItemsHelp": "Bir istekten en fazla bu kadar parametre incelenir (10–10000).",
    "conf.s4Title": "ENGELLEME ETİKETLERİ",
    "conf.s4Desc": "Engelleme modunda hangi saldırı türlerinin bloklanacağını seçin.",
    "conf.s4Help": "Seçilmeyen etiketler engelleme modunda bile engellenmez, yalnızca \"Şüpheli\" olarak loglanır.",
    "conf.s5Title": "HEADER POLİTİKALARI",
    "conf.s5Desc": "Hariç tutulan ve loglarda maskelenecek header listeleri.",
    "conf.ignoreHdr": "İncelemeden hariç tutulan header'lar",
    "conf.ignoreHdrHelp": "Her satıra bir header adı yazın.",
    "conf.maskHdr": "Loglarda maskelenecek header'lar",
    "conf.maskHdrHelp": "Değerleri loglarda <code>***</code> olarak görünür. Her satıra bir header adı yazın.",
    "conf.s6Title": "DoS KORUMASI VE OTOMATİK IP BAN",
    "conf.s6Desc": "İstek hızı, model bütçesi, gövde sınırları ve saldırgan IP otomatik banlama ayarlarını belirleyin.",
    "conf.rlEnabled": "Hız sınırlamayı etkinleştir",
    "conf.rlEnabledDesc": "İzleme modunda trafik düşürülmez, yalnızca analiz atlanır.",
    "conf.blockOversize": "Büyük gövdeyi engelle",
    "conf.blockOversizeDesc": "Engelleme modunda maksimum body boyutunu aşan istekler 413 ile reddedilir ve uygulamaya iletilmez.",
    "conf.autoBanEnabled": "Saldırı yapan IP'yi otomatik banla",
    "conf.autoBanEnabledDesc": "Saldırı tespit edilen IP adresi aşağıdaki süre boyunca otomatik olarak 403 ile engellenir.",
    "conf.autoBanMin": "Otomatik IP ban süresi (dakika)",
    "conf.autoBanMinHelp": "Saldırı tespit edilen IP'nin kaç dakika boyunca banlı kalacağı (1–525600).",
    "conf.rateRps": "IP başına istek/sn",
    "conf.rateRpsHelp": "Sürekli izin verilen istek hızı.",
    "conf.rateBurst": "İstek patlama payı",
    "conf.rateBurstHelp": "Kısa süreli izin verilen ek istek sayısı.",
    "conf.modelRps": "IP başına model değeri/sn",
    "conf.modelRpsHelp": "Bir IP'nin saniyede modele gönderebileceği değer sayısı.",
    "conf.modelBurst": "IP model patlama payı",
    "conf.globalRps": "Toplam model değeri/sn",
    "conf.globalRpsHelp": "Tüm IP'lerin toplamı (dağıtık saldırıya karşı).",
    "conf.globalBurst": "Toplam model patlama payı",
    "conf.maxModelVal": "İstek başına maks. model değeri",
    "conf.maxModelValHelp": "Tek istekte modele gidecek benzersiz değer sayısı (1–1000).",
    "conf.maxModelChars": "İstek başına maks. model karakteri",
    "conf.maxModelCharsHelp": "Tek istekte modele gidecek toplam karakter (en az 1024).",
    "conf.saveBtn": "✓ Değişiklikleri kaydet",
    "conf.resetBtn": "Değişiklikleri geri al",
    "conf.unsaved": "Kaydedilmemiş değişiklikler var",
    "conf.saving": "Kaydediliyor…",
    "conf.saved": "Kaydedildi",
    "conf.confirmBlock": "Engelleme moduna geçiliyor. Eşleşen istekler 403 ile reddedilecek. Devam edilsin mi?",
    "conf.confirmNoLabels": "Hiçbir saldırı etiketi seçilmedi; engelleme modunda hiçbir istek engellenmeyecek. Yine de kaydedilsin mi?",
    "toast.refreshed": "Dashboard verileri yenilendi.",
    "toast.refreshErr": "Yenileme başarısız: ",
    "toast.saved": "Yapılandırma başarıyla kaydedildi.",
    "toast.saveErr": "Kaydetme başarısız: ",
    "toast.cleared": "Olay kayıtları temizlendi.",
    "toast.clearConfirm": "Olay kayıtlarını temizlemek istediğinizden emin misiniz? Bu işlem geri alınamaz.",
    "toast.banned": "{ip} adresi {dur} banlandı.",
    "toast.unbanned": "{ip} adresinin banı kaldırıldı.",
    "footer.copy": "© 2026 MIRAS",
  },
  en: {
    pageTitle: "MIRAS[316] | Security Operations Center",
    "sb.env": "Primary environment",
    "sb.workspace": "WORKSPACE",
    "sb.operations": "OPERATIONS",
    "sb.sensor": "Sensor status",
    "sb.running": "● Running",
    "sb.connected": "● Connected",
    "sb.lastCheck": "Last check",
    "sb.pinTitle": "Pin / auto-hide sidebar",
    "sb.logoutTitle": "Sign out",
    "top.workspace": "Workspace",
    "nav.dash": "Overview",
    "nav.events": "All Requests",
    "nav.pins": "Watchlist",
    "nav.conf": "WAF Configuration",
    "nav.threats": "Threat Monitor",
    "nav.audit": "Audit Logs",
    "common.live": "Live updates",
    "common.refresh": "Refresh",
    "common.searchPh": "Search IP, path, or label…",
    "common.loading": "Loading…",
    "common.eventsUnit": "events",
    "common.fieldsUnit": "fields",
    "common.noLabel": "no label",
    "status.blocked": "Blocked",
    "status.detected": "Suspicious",
    "status.allowed": "Allowed",
    "status.banned": "Banned",
    "badge.blocked": "BLOCKED",
    "badge.detected": "SUSPICIOUS",
    "badge.allowed": "ALLOWED",
    "badge.banned": "BANNED",
    "badge.attacker": "ATTACKER (UNBANNED)",
    "badge.former": "UNBANNED",
    "th.time": "TIME",
    "th.client": "CLIENT",
    "th.request": "HTTP REQUEST",
    "th.decision": "DECISION",
    "th.scan": "SCANNED",
    "th.labels": "DETECTED LABELS",
    "dash.title": "Security Overview",
    "dash.sub": "Monitor WAF traffic, threat signals, and protection posture from a single console.",
    "dash.notice": "Metrics are fetched from the connected WAF API. Events refresh every ~3 seconds.",
    "dash.telemetryCaption": "TELEMETRY SUMMARY",
    "dash.telemetrySub": "Based on latest API response",
    "dash.tableTitle": "Suspicious & blocked requests",
    "dash.tableSub": "Only requests containing attack signals. Click a row to inspect details.",
    "dash.clearBtn": "Clear logs",
    "dash.viewAll": "View all attacks",
    "dash.distTitle": "Label distribution",
    "dash.distFoot": "Detected categories",
    "dash.distEmpty": "No label data yet.",
    "dash.postureTitle": "Protection posture",
    "dash.modeLabel": "Operating mode",
    "dash.confLabel": "Confidence threshold",
    "dash.confLink": "View WAF settings",
    "stat.total": "Total requests",
    "stat.totalFoot": "Processed HTTP traffic",
    "stat.totalHint": "WAF telemetry",
    "stat.blocked": "Blocked requests",
    "stat.blockedFoot": "Stopped by security policy",
    "stat.blockedHint": "Block action",
    "stat.detected": "Suspicious requests",
    "stat.detectedFoot": "Signals requiring review",
    "stat.detectedHint": "Detection signal",
    "stat.params": "Scanned parameters",
    "stat.paramsFoot": "Inspected request fields",
    "stat.paramsHint": "Request inspection",
    "events.title": "All Requests",
    "events.sub": "Search and inspect all requests passing through the WAF.",
    "events.clickHint": "Click a row to expand request details",
    "filter.from": "From",
    "filter.to": "To",
    "filter.ipPh": "e.g. 10.0.",
    "filter.decision": "Decision",
    "filter.all": "All",
    "filter.flagged": "Suspicious + Blocked",
    "filter.label": "Attack label",
    "filter.reset": "Reset",
    "det.heading": "Event analysis",
    "det.findingsCount": "findings",
    "det.srcIp": "Source IP",
    "det.method": "Method",
    "det.time": "Timestamp",
    "det.scanned": "Scanned values",
    "det.colWhere": "LOCATION",
    "det.colField": "FIELD",
    "det.colVal": "VALUE",
    "det.colLabel": "LABEL",
    "det.colConf": "CONFIDENCE",
    "det.noFindings": "No findings for this event.",
    "det.reqLine": "Request line",
    "det.reqHeaders": "Request headers",
    "det.reqBody": "Request body",
    "det.first16k": " (first 16 KB)",
    "det.noBody": "No body",
    "det.pinTitle": "Add/remove from watchlist",
    "pg.prev": "‹ Prev",
    "pg.next": "Next ›",
    "pg.page": "Page",
    "pg.records": "records",
    "empty.noMatch": "No events matched your filters.",
    "empty.noSuspicious": "No suspicious requests.",
    "empty.noEvents": "No requests to display.",
    "empty.noPins": "No pinned requests yet. Click ☆ on any row.",
    "sys.active": "Active",
    "sys.offline": "Offline",
    "sys.operational": "System operational",
    "sys.unreachable": "API unreachable",
    "sys.updated": "Updated",
    "sys.apiFailed": "API connection failed",
    "sys.apiActiveSus": "API connected · {n} suspicious records",
    "sys.apiActiveAll": "API connected · {n} records · {p} pages",
    "threats.title": "Threat Monitor & IP Ban",
    "threats.sub": "Visualize all attacking sources on the live network graph; click any IP node to inspect its attack payloads and ban it.",
    "threats.w15": "Last 15 minutes",
    "threats.w60": "Last 1 hour",
    "threats.w1440": "Last 24 hours",
    "threats.w0": "All time",
    "threats.activeBansLabel": "Active Banned IPs:",
    "threats.viewAllAudit": "View all (Audit Logs)",
    "threats.quickIpPh": "IP address (e.g. 10.0.0.5)",
    "threats.minHint": "min (0=permanent)",
    "threats.quickBanBtn": "⊘ Ban IP",
    "threats.searchPh": "Filter IP or attack label on graph…",
    "threats.resetView": "Reset",
    "threats.gateway": "Security gateway",
    "threats.protectedApp": "Protected application",
    "threats.legBanned": "Banned IP",
    "threats.legBlocked": "Blocked source",
    "threats.legDetected": "Suspicious source",
    "threats.legForwarded": "Traffic forwarded to app",
    "threats.graphHint": "Click node · Drag to pan · Scroll to zoom",
    "threats.sourcesUnit": "sources",
    "threats.attacksUnit": "attacks",
    "threats.kpiAttackers": "Attacking sources",
    "threats.kpiEvents": "Total attacks",
    "threats.kpiBlocked": "Blocked",
    "threats.kpiDetected": "Suspicious",
    "threats.kpiBanned": "Active Banned IPs",
    "threats.kpiTop": "Top attack type",
    "threats.emptyTitle": "No attack sources",
    "threats.emptyFilter": "No IPs matched the search filter.",
    "threats.emptyWindow": "No attacks detected in the selected time range.",
    "threats.inspEmptyTitle": "Select an IP node",
    "threats.inspEmptySub": "Click any IP node on the graph to view its attack details and ban controls.",
    "threats.lastSeen": "Last seen:",
    "threats.openInEvents": "Open in All Requests →",
    "threats.currentlyBanned": "⊘ This IP is currently banned",
    "threats.permBan": "Permanent ban",
    "threats.left": "remaining",
    "threats.reason": "Reason:",
    "threats.unbanBtn": "Unban IP",
    "threats.banTitle": "⊘ Ban IP Address",
    "threats.p15m": "15 min",
    "threats.p1h": "1 hour",
    "threats.p24h": "24 hours",
    "threats.pPerm": "Permanent",
    "threats.minInputPh": "Minutes (0=permanent)",
    "threats.banBtn": "⊘ Ban",
    "threats.rebanBtn": "⊘ Re-ban",
    "threats.statTotal": "Total",
    "threats.statBlocked": "Blocked",
    "threats.statDetected": "Suspicious",
    "threats.triedLabels": "Attempted attack types",
    "threats.noLabels": "No recorded attack labels.",
    "threats.attackHistory": "Attack requests & payload details",
    "threats.noIpEvents": "No recorded events for this IP.",
    "threats.loc": "Location:",
    "threats.conf": "Confidence:",
    "audit.title": "Audit Logs",
    "audit.sub": "Filter and manage actively banned IPs, unbanned attacking IPs, and previously unbanned IP history in one view.",
    "audit.statusFilter": "IP Status",
    "audit.stBanned": "Actively Banned IPs",
    "audit.stAttacker": "Attacking (Not Banned)",
    "audit.stFormer": "Unbanned / Expired IPs",
    "audit.searchLabel": "Search IP or Reason",
    "audit.searchPh": "e.g. 192.0.2. or sqli…",
    "audit.colIp": "IP ADDRESS",
    "audit.colStatus": "STATUS",
    "audit.colAttacks": "ATTACK SUMMARY",
    "audit.colLabels": "DETECTED LABELS",
    "audit.colBanInfo": "BAN INFO / HISTORY",
    "audit.colLastSeen": "LAST SEEN",
    "audit.colActions": "ACTIONS",
    "audit.kpiTotal": "Total Tracked IPs",
    "audit.kpiBanned": "Actively Banned IPs",
    "audit.kpiAttacker": "Attacking (Unbanned)",
    "audit.kpiFormer": "Unbanned IPs",
    "audit.noBanRecord": "Never banned",
    "audit.unbannedManual": "Manually unbanned",
    "audit.unbannedExpired": "Ban expired",
    "audit.viewRequests": "Requests",
    "audit.empty": "No IP records matched your filters.",
    "pins.title": "Watchlist",
    "pins.sub": "Requests you pinned are saved here. Click a row to expand details.",
    "conf.title": "WAF Configuration",
    "conf.sub": "Manage the protected upstream, inspection scope, and blocking policies.",
    "conf.guideTitle": "Configuration guide",
    "conf.guideText": "Observe traffic in monitor mode before switching to block mode in production.",
    "conf.guide1": "Validate detection rules first.",
    "conf.guide2": "Evaluate noisy labels carefully.",
    "conf.guide3": "Mask sensitive headers in logs.",
    "conf.noteTitle": "Deployment note",
    "conf.noteText": "Saved settings are validated by the server and applied starting from the next request.",
    "conf.wafDisabled": "WAF disabled",
    "conf.wafActive": "WAF protection active",
    "conf.modeBlock": "Block mode",
    "conf.modeMonitor": "Monitor mode",
    "conf.disabledShort": "Disabled",
    "conf.postureActiveText": "Policy engine is running according to configuration",
    "conf.postureOffText": "Traffic protection policies are not enforced",
    "conf.s1Title": "GENERAL POLICY",
    "conf.s1Desc": "Configure core WAF engine behavior.",
    "conf.logValidTitle": "Temporarily log valid requests (experimental)",
    "conf.logValidDesc": "Keeps last 1000 valid requests in memory only; cleared every 5 minutes.",
    "conf.enabledTitle": "WAF engine enabled",
    "conf.enabledDesc": "When off, traffic is neither inspected nor logged and is forwarded directly.",
    "conf.xffTitle": "Trust X-Forwarded-For",
    "conf.xffDesc": "Client IP is read from this header. Enable only behind a trusted load balancer.",
    "conf.modeField": "Operating mode",
    "conf.modeOptMonitor": "Monitor — log only",
    "conf.modeOptBlock": "Block — return 403",
    "conf.modeHelp": "Monitor: non-blocking background analysis. Block: synchronous analysis, rejects matching requests.",
    "conf.minConfField": "Minimum confidence score",
    "conf.minConfHelp": "Detections below this threshold are ignored. Score reflects ensemble agreement across RF, ET, and GB.",
    "conf.s2Title": "PROTECTED APPLICATION",
    "conf.s2Desc": "Reverse proxy upstream target and connection settings.",
    "conf.targetUrl": "Target URL",
    "conf.targetUrlHelp": "Upstream application address (http:// or https://). Do not point to WAF itself.",
    "conf.timeout": "Timeout (seconds)",
    "conf.timeoutHelp": "Maximum upstream request timeout (0–300).",
    "conf.connOpts": "Connection options",
    "conf.preserveHost": "Preserve original Host header",
    "conf.preserveHostDesc": "Forwards the client's Host header to the upstream.",
    "conf.verifyTls": "Verify upstream TLS certificate",
    "conf.verifyTlsDesc": "Applies only to https:// targets.",
    "conf.s3Title": "INSPECTION SCOPE",
    "conf.s3Desc": "Choose which parts of a request are analyzed and set size limits.",
    "conf.inspPath": "URL path",
    "conf.inspQuery": "Query parameters",
    "conf.inspHeaders": "HTTP headers",
    "conf.inspCookies": "Cookie values",
    "conf.inspBody": "Request body",
    "conf.inspBodyDesc": "JSON, XML, form, multipart, and raw text.",
    "conf.inspWs": "WebSocket messages",
    "conf.inspWsDesc": "Inspects live WebSocket frames (JSON, Socket.IO, XML, and plain text payloads).",
    "conf.wsCloseOnBlock": "Disconnect WebSocket on blocked attack",
    "conf.wsCloseOnBlockDesc": "When enabled, closes the WebSocket with code 1008 on block; when off, drops only the malicious frame.",
    "conf.wsMaxKb": "Max WebSocket message size (KB)",
    "conf.wsMaxKbHelp": "Maximum size inspected for a single WebSocket message frame (1–10240 KB).",
    "conf.maxBodyKb": "Maximum body size (KB)",
    "conf.maxBodyKbHelp": "Larger bodies are skipped in monitor mode or rejected with 413 if enabled below (1–102400).",
    "conf.maxItems": "Max parameters per request",
    "conf.maxItemsHelp": "Maximum number of extracted items inspected per request (10–10000).",
    "conf.s4Title": "BLOCKING LABELS",
    "conf.s4Desc": "Select which attack categories should be blocked in block mode.",
    "conf.s4Help": "Unchecked labels are logged as \"Suspicious\" even in block mode.",
    "conf.s5Title": "HEADER POLICIES",
    "conf.s5Desc": "Excluded headers and sensitive headers masked in logs.",
    "conf.ignoreHdr": "Headers excluded from inspection",
    "conf.ignoreHdrHelp": "One header name per line.",
    "conf.maskHdr": "Headers masked in logs",
    "conf.maskHdrHelp": "Values appear as <code>***</code> in logs. One header name per line.",
    "conf.s6Title": "DoS PROTECTION & AUTO IP BAN",
    "conf.s6Desc": "Configure request rate limits, model budget, body limits, and automatic attacker IP banning.",
    "conf.rlEnabled": "Enable rate limiting",
    "conf.rlEnabledDesc": "In monitor mode traffic is not dropped, only inspection is skipped.",
    "conf.blockOversize": "Block oversize bodies",
    "conf.blockOversizeDesc": "In block mode, requests exceeding max body size are rejected with 413.",
    "conf.autoBanEnabled": "Automatically ban attacking IPs",
    "conf.autoBanEnabledDesc": "IP addresses triggering an attack detection are automatically blocked with 403 for the duration below.",
    "conf.autoBanMin": "Auto IP ban duration (minutes)",
    "conf.autoBanMinHelp": "How many minutes an attacking IP remains banned (1–525600).",
    "conf.rateRps": "Requests/sec per IP",
    "conf.rateRpsHelp": "Sustained allowed request rate.",
    "conf.rateBurst": "Request burst allowance",
    "conf.rateBurstHelp": "Short-term extra request burst.",
    "conf.modelRps": "Model values/sec per IP",
    "conf.modelRpsHelp": "Number of values an IP can send to the ML model per second.",
    "conf.modelBurst": "IP model burst allowance",
    "conf.globalRps": "Global model values/sec",
    "conf.globalRpsHelp": "Total across all IPs (protects against distributed floods).",
    "conf.globalBurst": "Global model burst allowance",
    "conf.maxModelVal": "Max model values per request",
    "conf.maxModelValHelp": "Unique values sent to the model per request (1–1000).",
    "conf.maxModelChars": "Max model chars per request",
    "conf.maxModelCharsHelp": "Total characters sent to the model per request (min 1024).",
    "conf.saveBtn": "✓ Save changes",
    "conf.resetBtn": "Revert changes",
    "conf.unsaved": "You have unsaved changes",
    "conf.saving": "Saving…",
    "conf.saved": "Saved",
    "conf.confirmBlock": "Switching to block mode. Matching requests will be rejected with 403. Continue?",
    "conf.confirmNoLabels": "No attack labels selected; no requests will be blocked in block mode. Save anyway?",
    "toast.refreshed": "Dashboard data refreshed.",
    "toast.refreshErr": "Refresh failed: ",
    "toast.saved": "Configuration saved successfully.",
    "toast.saveErr": "Save failed: ",
    "toast.cleared": "Event logs cleared.",
    "toast.clearConfirm": "Are you sure you want to clear all event logs? This cannot be undone.",
    "toast.banned": "{ip} banned for {dur}.",
    "toast.unbanned": "Ban removed for {ip}.",
    "footer.copy": "© 2026 MIRAS",
  },
};

const state = {
  lang: localStorage.getItem("waf_lang") === "en" ? "en" : "tr",
  page: "dash",
  lastStats: null,
  details: {},
  open: new Set(),
  settings: null,
  labels: [],
  refreshTimer: null,
  toastTimer: null,
  audit: { items: [], summary: { total: 0, banned: 0, unbanned_attacker: 0, former_banned: 0 }, status: "", label: "", q: "" },
};

function t(key, vars = {}) {
  const dict = I18N[state.lang] || I18N.tr;
  let str = dict[key] ?? I18N.tr[key] ?? key;
  for (const [k, v] of Object.entries(vars)) str = str.replace(`{${k}}`, v);
  return str;
}
const locale = () => state.lang === "en" ? "en-US" : "tr-TR";

const PIN_KEY = "waf_pins";
try { state.pins = JSON.parse(localStorage.getItem(PIN_KEY) || "[]"); } catch (_) { state.pins = []; }
state.pins.forEach(p => state.details[p.id] = p);
const PAGE_SIZE = { evs: 10, evs2: 25, evs3: 25 };
state.pg = { evs: 1, evs2: 1, evs3: 1 };
state.lists = { evs: { items: [], total: 0, page: 1, pages: 1 }, evs2: { items: [], total: 0, page: 1, pages: 1 } };
state.f = { from: "", to: "", ip: "", label: "", action: "" };

function applyStaticI18n() {
  document.documentElement.lang = state.lang;
  document.title = t("pageTitle");
  $$("[data-i18n]").forEach(el => { el.textContent = t(el.dataset.i18n); });
  $$("[data-i18n-placeholder]").forEach(el => { el.placeholder = t(el.dataset.i18nPlaceholder); });
  $$("#langSwitch .lang-btn").forEach(b => b.classList.toggle("active", b.dataset.lang === state.lang));
  $("#currentDate").textContent = new Date().toLocaleDateString(locale(), { day: "2-digit", month: "short", year: "numeric" });
  $("#sbPinBtn").title = t("sb.pinTitle");
  $("#logoutBtn").title = t("sb.logoutTitle");
  const pageKey = { dash: "nav.dash", events: "nav.events", conf: "nav.conf", pins: "nav.pins", threats: "nav.threats", audit: "nav.audit" }[state.page] || "nav.dash";
  $("#pageCrumb").textContent = t(pageKey);
}

function setLang(lang) {
  state.lang = lang === "en" ? "en" : "tr";
  localStorage.setItem("waf_lang", state.lang);
  applyStaticI18n();
  if (state.lastStats) renderStats(state.lastStats);
  renderEvents();
  if (state.settings) renderConfig(state.settings, state.labels);
  if (state.threats.data) {
    state.threats.sig = "";
    renderThreats(state.threats.data, true);
  }
  renderAudit();
}

function listParams(key) {
  const p = new URLSearchParams({ page: state.pg[key], size: PAGE_SIZE[key] });
  const q = ($("#eventSearch").value || "").trim(); if (q) p.set("q", q);
  if (key === "evs") p.set("suspicious", "true");
  else {
    const f = state.f;
    if (f.from) p.set("date_from", new Date(f.from).toISOString());
    if (f.to) p.set("date_to", new Date(new Date(f.to).getTime() + 59999).toISOString());
    ["ip", "label", "action"].forEach(k => f[k] && p.set(k, f[k]));
  }
  return p;
}

function savePins() {
  try { localStorage.setItem(PIN_KEY, JSON.stringify(state.pins)); } catch (_) {}
  $("#pinCount").textContent = state.pins.length;
}
async function togglePin(id) {
  const i = state.pins.findIndex(p => p.id === id);
  if (i >= 0) state.pins.splice(i, 1);
  else {
    let full = [...state.lists.evs.items, ...state.lists.evs2.items].find(e => e.id === id);
    try { full = await api(`/events/${encodeURIComponent(id)}`); } catch (_) {}
    if (!full) return;
    state.details[id] = full; state.pins.unshift(full);
  }
  savePins(); renderEvents();
}
async function api(path, options = {}) {
  const response = await fetch(API + path, options);
  if (response.status === 401) { location.href = "/__waf__/login"; throw new Error("Unauthorized"); }
  if (!response.ok) {
    let message = await response.text();
    try { message = JSON.parse(message).detail || message; } catch (_) {}
    throw new Error(message || `HTTP ${response.status}`);
  }
  if (response.status === 204) return null;
  return response.json();
}
function showToast(message, type = "success") {
  const toast = $("#toast");
  toast.textContent = message;
  toast.className = `toast show ${type}`;
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.className = "toast", 3200);
}
function formatTime(value) {
  if (value == null || value === "") return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return esc(value);
  return date.toLocaleTimeString(locale(), { hour12: false, hour: "2-digit", minute: "2-digit", second: "2-digit" });
}
function formatNumber(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n.toLocaleString(locale()) : "—";
}
function actionClass(action) {
  const value = String(action ?? "").toLowerCase();
  if (["blocked", "block", "deny", "denied"].includes(value)) return "blocked";
  if (["detected", "detect", "suspicious", "monitor"].includes(value)) return "detected";
  return "allowed";
}
function actionLabel(action) {
  const cls = actionClass(action);
  return cls === "blocked" ? t("badge.blocked") : cls === "detected" ? t("badge.detected") : t("badge.allowed");
}
function normalizeLabel(label) {
  return String(label ?? "").replace(/([a-z])([A-Z])/g, "$1-$2").toLowerCase().replace(/[^a-z0-9-]/g, "-");
}

function renderStats(stats) {
  state.lastStats = stats;
  const cards = [
    { title: t("stat.total"), value: stats.total, icon: "↗", color: "var(--blue)", foot: t("stat.totalFoot"), hint: t("stat.totalHint") },
    { title: t("stat.blocked"), value: stats.blocked, icon: "⊘", color: "var(--red)", foot: t("stat.blockedFoot"), hint: t("stat.blockedHint") },
    { title: t("stat.detected"), value: stats.detected, icon: "⌁", color: "var(--amber)", foot: t("stat.detectedFoot"), hint: t("stat.detectedHint") },
    { title: t("stat.params"), value: stats.params, icon: "⌘", color: "var(--cyan)", foot: t("stat.paramsFoot"), hint: t("stat.paramsHint") }
  ];
  $("#stats").innerHTML = cards.map(card => `<article class="metric-card" style="--metric-color:${card.color}">
    <div class="metric-top"><span>${card.title}</span><span class="metric-icon">${card.icon}</span></div>
    <div class="metric-value">${formatNumber(card.value)}</div>
    <div class="metric-bottom"><span class="trend">●</span><span>${card.foot}</span><span class="divider-dot"></span><span>${card.hint}</span></div>
  </article>`).join("");
  renderLabelDistribution(stats.labels || {});
}
function renderLabelDistribution(labels) {
  const entries = Object.entries(labels).sort((a, b) => Number(b[1]) - Number(a[1]));
  const max = Math.max(1, ...entries.map(([, count]) => Number(count) || 0));
  const colors = ["var(--red)", "var(--amber)", "var(--purple)", "var(--cyan)", "var(--blue)", "var(--green)"];
  $("#labelDistribution").innerHTML = entries.length ? entries.slice(0, 7).map(([label, count], i) => `
    <div class="distribution-row">
      <div class="distribution-name"><i style="--bar-color:${colors[i % colors.length]}"></i><span>${esc(label)}</span></div>
      <span class="distribution-count">${formatNumber(count)}</span>
      <div class="distribution-track"><div class="distribution-fill" style="--bar-color:${colors[i % colors.length]};width:${Math.min(100, (Number(count) || 0) / max * 100)}%"></div></div>
    </div>`).join("") : `<div class="empty-muted">${t("dash.distEmpty")}</div>`;
}
function hl(text, spans = []) {
  const s = String(text ?? "");
  let out = "", pos = 0;
  for (const [a, b] of [...spans].sort((x, y) => x[0] - y[0])) {
    if (a < pos || a >= s.length) continue;
    const end = Math.min(b, s.length);
    out += esc(s.slice(pos, a)) + `<mark class="hit">${esc(s.slice(a, end))}</mark>`;
    pos = end;
  }
  return out + esc(s.slice(pos));
}
const spansOf = (findings, region) => findings.filter(f => f.region === region).flatMap(f => f.spans || []);

function renderDetail(e, findings, expanded) {
  if (!expanded) return "";
  const detail = state.details[e.id];
  const req = detail?.request || {};
  const meta = [[t("det.srcIp"), e.ip, "ip"], [t("det.method"), e.method], [t("det.time"), e.ts ? new Date(e.ts).toLocaleString(locale()) : "—"], [t("det.scanned"), e.scanned]]
    .map(([k, v, c]) => `<div class="meta-item ${c || ""}"><span>${k}</span><b>${esc(v ?? "—")}</b></div>`).join("");
  const table = findings.length
    ? `<div class="detail-table"><table><thead><tr><th>${t("det.colWhere")}</th><th>${t("det.colField")}</th><th>${t("det.colVal")}</th><th>${t("det.colLabel")}</th><th>${t("det.colConf")}</th></tr></thead><tbody>${findings.map(f => `<tr><td>${esc(f.where)}</td><td><code>${esc(f.path)}</code></td><td><code>${esc(f.text)}</code></td><td><span class="tag ${normalizeLabel(f.label)}">${esc(f.label)}</span></td><td>${esc(f.confidence)}</td></tr>`).join("")}</tbody></table></div>`
    : `<div class="empty-muted">${t("det.noFindings")}</div>`;
  const headers = (req.headers || []).map(([k, v]) => `<div><span class="hn">${esc(k)}</span>: ${hl(v, spansOf(findings, "header:" + k.toLowerCase()))}</div>`).join("") || (detail ? "—" : t("common.loading"));
  return `<tr class="det" data-detail-id="${esc(e.id)}"><td colspan="7"><div class="detail-wrap">
    <div class="detail-heading"><span>${t("det.heading")}</span><span>${findings.length} ${t("det.findingsCount")}</span></div>
    <div class="det-meta">${meta}</div>${table}
    <div class="det-title">${t("det.reqLine")}</div><pre class="code-block">${esc(e.method)} ${hl(e.path, spansOf(findings, "line"))}</pre>
    <div class="det-title">${t("det.reqHeaders")}</div><pre class="code-block">${headers}</pre>
    <div class="det-title">${t("det.reqBody")}${req.truncated ? t("det.first16k") : ""}</div><pre class="code-block">${req.body ? hl(req.body, spansOf(findings, "body")) : detail ? t("det.noBody") : t("common.loading")}</pre>
  </div></td></tr>`;
}

function renderEventRow(event) {
  const id = String(event.id ?? "");
  const pinned = state.pins.some(p => p.id === id);
  const expanded = state.open.has(id);
  const labels = Array.isArray(event.labels) ? event.labels : [];
  const findings = Array.isArray(event.findings) ? event.findings : [];
  const method = String(event.method ?? "—").toUpperCase();
  const fullPath = String(event.path ?? "—");
  const path = fullPath.length > 80 ? fullPath.slice(0, 80) + "…" : fullPath;
  return `<tr class="ev ${expanded ? "expanded" : ""}" data-event-id="${esc(id)}" aria-expanded="${expanded}">
    <td class="time-cell">${formatTime(event.ts)}</td>
    <td class="client-cell">${esc(event.ip ?? "—")}</td>
    <td><span class="request-method">${esc(method)}</span><code class="request-path">${esc(path)}</code></td>
    <td><span class="badge ${actionClass(event.action)}">${actionLabel(event.action)}</span></td>
    <td class="scan-cell">${formatNumber(event.scanned)} <span>${t("common.fieldsUnit")}</span></td>
    <td><div class="tag-list">${labels.length ? labels.slice(0, 3).map(label => `<span class="tag ${normalizeLabel(label)}">${esc(label)}</span>`).join("") : `<span class="tag">${t("common.noLabel")}</span>`}${labels.length > 3 ? `<span class="tag">+${labels.length - 3}</span>` : ""}</div></td>
    <td class="row-chevron"><button type="button" class="pin-btn ${pinned ? "on" : ""}" data-pin="${esc(id)}" title="${t("det.pinTitle")}">${pinned ? "★" : "☆"}</button> ${expanded ? "⌄" : "›"}</td>
  </tr>
  ${renderDetail(event, findings, expanded)}`;
}

function pagerHtml(key, page, pages, total) {
  const btn = (p, label, dis, on) => `<button type="button" class="pg-btn ${on ? "on" : ""}" data-pg="${key}:${p}" ${dis ? "disabled" : ""}>${label}</button>`;
  let last = 0, out = btn(page - 1, t("pg.prev"), page <= 1);
  for (let p = 1; p <= pages; p++) {
    if (p !== 1 && p !== pages && Math.abs(p - page) > 2) continue;
    if (p - last > 1) out += '<span class="pg-gap">…</span>';
    out += btn(p, p, false, p === page); last = p;
  }
  return out + btn(page + 1, t("pg.next"), page >= pages) + `<span class="pg-info">${t("pg.page")} ${page} / ${pages} · ${formatNumber(total)} ${t("pg.records")}</span>`;
}
function syncLabelOptions() {
  const labels = Object.keys(state.statLabels || {}).sort();
  ["#fLabel", "#auLabel"].forEach(id => {
    const sel = $(id);
    if (!sel) return;
    const cur = sel.value;
    sel.innerHTML = `<option value="">${t("filter.all")}</option>` + labels.map(l => `<option value="${esc(l)}">${esc(l)}</option>`).join("");
    sel.value = cur;
  });
}
function renderEvents() {
  syncLabelOptions();
  const fill = (key, body, counter, rows, total, page, pages, emptyText, filtered) => {
    $(body).innerHTML = rows.map(renderEventRow).join("") || `<tr><td colspan="7" class="empty-state">${filtered ? t("empty.noMatch") : emptyText}</td></tr>`;
    $(counter).textContent = `${formatNumber(total)} ${t("common.eventsUnit")}`;
    $("#pg-" + key).innerHTML = pagerHtml(key, page, pages, total);
  };
  const L = state.lists, hasQ = !!$("#eventSearch").value.trim();
  fill("evs", "#evs", "#eventCounter", L.evs.items, L.evs.total, L.evs.page, L.evs.pages, t("empty.noSuspicious"), hasQ);
  fill("evs2", "#evs2", "#eventCounter2", L.evs2.items, L.evs2.total, L.evs2.page, L.evs2.pages, t("empty.noEvents"), hasQ || Object.values(state.f).some(Boolean));
  const size = PAGE_SIZE.evs3, pages = Math.max(1, Math.ceil(state.pins.length / size));
  const page = state.pg.evs3 = Math.min(Math.max(1, state.pg.evs3), pages);
  fill("evs3", "#evs3", "#eventCounter3", state.pins.slice((page - 1) * size, page * size), state.pins.length, page, pages, t("empty.noPins"), false);
}

async function refreshDashboard(showMessage = false) {
  try {
    const [stats, all, sus] = await Promise.all([api("/stats"), api("/events?" + listParams("evs2")), api("/events?" + listParams("evs"))]);
    state.lists.evs2 = all; state.lists.evs = sus;
    state.pg.evs2 = all.page; state.pg.evs = sus.page;
    state.statLabels = stats.labels || {};
    renderStats(stats);
    renderEvents();
    const now = new Date();
    $("#updatedAt").textContent = `${t("sys.updated")} ${now.toLocaleTimeString(locale())}`;
    $("#lastCheck").textContent = now.toLocaleTimeString(locale(), { hour: "2-digit", minute: "2-digit" });
    $("#tableStatus").textContent = t("sys.apiActiveSus", { n: sus.total });
    $("#tableStatus2").textContent = t("sys.apiActiveAll", { n: all.total, p: all.pages });
    $("#navCount").textContent = Number(stats.blocked || 0) + Number(stats.detected || 0);
    $("#sensorState").textContent = t("sys.active"); $("#systemStatus").textContent = t("sys.operational");
    if (showMessage) showToast(t("toast.refreshed"));
  } catch (error) {
    $("#sensorState").textContent = t("sys.offline"); $("#systemStatus").textContent = t("sys.unreachable");
    $("#updatedAt").textContent = t("sys.apiFailed");
    if (showMessage) showToast(`${t("toast.refreshErr")}${error.message}`, "error");
  }
}

async function toggleEvent(id) {
  if (state.open.has(id)) { state.open.delete(id); return renderEvents(); }
  state.open.add(id); renderEvents();
  if (!state.details[id]) {
    try { state.details[id] = await api(`/events/${encodeURIComponent(id)}`); }
    catch (error) { showToast(error.message, "error"); }
    renderEvents();
  }
}

function setPage(page) {
  state.page = page;
  const pageKey = { dash: "nav.dash", events: "nav.events", conf: "nav.conf", pins: "nav.pins", threats: "nav.threats", audit: "nav.audit" }[page] || "nav.dash";
  $$(".page-section").forEach(section => section.classList.toggle("hide", section.id !== page));
  $$(".nav-item").forEach(button => button.classList.toggle("active", button.dataset.t === page));
  $("#pageCrumb").textContent = t(pageKey);
  if (page === "conf" && !state.settings) loadConfig();
  if (page === "events") refreshDashboard();
  if (page === "pins") renderEvents();
  if (page === "threats") loadThreats(true);
  if (page === "audit") loadAudit();
}

const BENIGN_LABEL = "norm";
const LABEL_NAMES = {
  "sqli": "SQL Injection", "xss": "Cross-Site Scripting (XSS)", "cmdi": "Command Injection",
  "path-traversal": "Path Traversal / LFI-RFI", "xxe": "XML External Entity (XXE)",
  "ssti-csti": "Template Injection (SSTI/CSTI)", "nosqli": "NoSQL Injection",
  "ssrf": "Server-Side Request Forgery (SSRF)", "ldapi": "LDAP Injection",
  "log4shell": "Log4Shell (JNDI)", "proto-pollution": "Prototype Pollution", "crlf": "CRLF / Header Injection",
  "limit-exceeded": "Parameter Limit Exceeded", "body-too-large": "Body Too Large", "ip-banned": "Banned IP Address"
};

function checkbox(name, title, value, description = "", val = "on") {
  return `<label class="check-item"><input type="checkbox" name="${name}" value="${esc(val)}" ${value ? "checked" : ""}><span>${title}${description ? `<small class="form-help">${description}</small>` : ""}</span></label>`;
}
function field(label, name, value, type = "text", help = "", attrs = "") {
  return `<div class="form-field"><label for="f-${name}">${label}</label><input class="form-control" id="f-${name}" name="${name}" type="${type}" value="${esc(value ?? "")}" ${attrs}>${help ? `<div class="form-help">${help}</div>` : ""}</div>`;
}
function section(no, title, desc, body) {
  return `<fieldset class="config-fieldset"><legend>${no} / ${title}</legend><div class="fieldset-heading"><p>${desc}</p></div>${body}</fieldset>`;
}

function renderConfig(settings, labels) {
  state.settings = settings; state.labels = labels || [];
  const enabled = !!settings.enabled, isBlock = settings.mode === "block";
  const modeText = isBlock ? t("conf.modeBlock") : t("conf.modeMonitor");
  const pct = v => Math.round(Number(v || 0) * 100);
  const badge = $("#modeBadge");
  badge.className = `status-badge ${!enabled ? "disabled" : isBlock ? "blocked" : "detected"}`;
  badge.textContent = !enabled ? t("conf.wafDisabled") : modeText;
  $("#postureTitle").textContent = enabled ? t("conf.wafActive") : t("conf.wafDisabled");
  $("#postureText").textContent = enabled ? t("conf.postureActiveText") : t("conf.postureOffText");
  $("#postureMode").textContent = !enabled ? t("conf.disabledShort") : modeText;
  $("#postureConfidence").textContent = `${pct(settings.min_confidence)}%`;

  const blockSet = new Set(settings.block_labels || []);
  const labelBoxes = state.labels.filter(l => l !== BENIGN_LABEL)
    .map(l => checkbox("lbl", esc(LABEL_NAMES[l] || l), blockSet.has(l), `<code>${esc(l)}</code>`, l)).join("");

  $("#form").innerHTML = [
    section("01", t("conf.s1Title"), t("conf.s1Desc"), `
      <div class="check-grid">
        ${checkbox("log_valid", t("conf.logValidTitle"), settings.log_valid, t("conf.logValidDesc"))}
        ${checkbox("enabled", t("conf.enabledTitle"), settings.enabled, t("conf.enabledDesc"))}
        ${checkbox("trust_xff", t("conf.xffTitle"), settings.trust_xff, t("conf.xffDesc"))}
      </div>
      <div class="form-grid" style="margin-top:15px">
        <div class="form-field"><label for="f-mode">${t("conf.modeField")}</label>
          <select class="form-control" id="f-mode" name="mode">
            <option value="monitor" ${!isBlock ? "selected" : ""}>${t("conf.modeOptMonitor")}</option>
            <option value="block" ${isBlock ? "selected" : ""}>${t("conf.modeOptBlock")}</option>
          </select>
          <div class="form-help">${t("conf.modeHelp")}</div></div>
        <div class="form-field"><label for="f-min_confidence">${t("conf.minConfField")}</label>
          <div class="range-row"><input id="f-min_confidence" name="min_confidence" type="range" min="0" max="1" step="0.01" value="${esc(settings.min_confidence)}"><span class="range-value" id="confidenceValue">${pct(settings.min_confidence)}%</span></div>
          <div class="form-help">${t("conf.minConfHelp")}</div></div>
      </div>`),

    section("02", t("conf.s2Title"), t("conf.s2Desc"), `
      ${field(t("conf.targetUrl"), "target_url", settings.target_url, "url", t("conf.targetUrlHelp"), "required")}
      <div class="form-grid" style="margin-top:13px">
        ${field(t("conf.timeout"), "timeout_sec", settings.timeout_sec, "number", t("conf.timeoutHelp"), 'min="0.1" max="300" step="0.1" required')}
        <div class="form-field"><span class="field-label">${t("conf.connOpts")}</span><div style="display:grid;gap:8px">
          ${checkbox("preserve_host", t("conf.preserveHost"), settings.preserve_host, t("conf.preserveHostDesc"))}
          ${checkbox("verify_tls", t("conf.verifyTls"), settings.verify_tls, t("conf.verifyTlsDesc"))}
        </div></div>
      </div>`),

    section("03", t("conf.s3Title"), t("conf.s3Desc"), `
      <div class="check-grid">
        ${checkbox("inspect_path", t("conf.inspPath"), settings.inspect_path)}
        ${checkbox("inspect_query", t("conf.inspQuery"), settings.inspect_query)}
        ${checkbox("inspect_headers", t("conf.inspHeaders"), settings.inspect_headers)}
        ${checkbox("inspect_cookies", t("conf.inspCookies"), settings.inspect_cookies)}
        ${checkbox("inspect_body", t("conf.inspBody"), settings.inspect_body, t("conf.inspBodyDesc"))}
        ${checkbox("inspect_websocket", t("conf.inspWs"), settings.inspect_websocket ?? true, t("conf.inspWsDesc"))}
        ${checkbox("ws_close_on_block", t("conf.wsCloseOnBlock"), settings.ws_close_on_block ?? true, t("conf.wsCloseOnBlockDesc"))}
      </div>
      <div class="form-grid" style="margin-top:14px">
        ${field(t("conf.maxBodyKb"), "max_body_kb", settings.max_body_kb, "number", t("conf.maxBodyKbHelp"), 'min="1" max="102400" step="1" required')}
        ${field(t("conf.wsMaxKb"), "ws_max_message_kb", settings.ws_max_message_kb ?? 64, "number", t("conf.wsMaxKbHelp"), 'min="1" max="10240" step="1" required')}
        ${field(t("conf.maxItems"), "max_items", settings.max_items, "number", t("conf.maxItemsHelp"), 'min="10" max="10000" step="1" required')}
      </div>`),

    section("04", t("conf.s4Title"), t("conf.s4Desc"), `
      <div class="check-grid">${labelBoxes}</div>
      <div class="form-help" style="margin-top:9px">${t("conf.s4Help")}</div>`),

    section("05", t("conf.s5Title"), t("conf.s5Desc"), `
      <div class="form-grid">
        <div class="form-field"><label for="f-ignore_headers">${t("conf.ignoreHdr")}</label>
          <textarea class="form-control" id="f-ignore_headers" name="ignore_headers">${esc((settings.ignore_headers || []).join("\n"))}</textarea>
          <div class="form-help">${t("conf.ignoreHdrHelp")}</div></div>
        <div class="form-field"><label for="f-mask_headers">${t("conf.maskHdr")}</label>
          <textarea class="form-control" id="f-mask_headers" name="mask_headers">${esc((settings.mask_headers || []).join("\n"))}</textarea>
          <div class="form-help">${t("conf.maskHdrHelp")}</div></div>
      </div>`),

    section("06", t("conf.s6Title"), t("conf.s6Desc"), `
      <div class="check-grid">
        ${checkbox("rate_limit_enabled", t("conf.rlEnabled"), settings.rate_limit_enabled, t("conf.rlEnabledDesc"))}
        ${checkbox("block_oversize", t("conf.blockOversize"), settings.block_oversize, t("conf.blockOversizeDesc"))}
        ${checkbox("auto_ban_enabled", t("conf.autoBanEnabled"), settings.auto_ban_enabled, t("conf.autoBanEnabledDesc"))}
      </div>
      <div class="form-grid" style="margin-top:14px">
        ${field(t("conf.autoBanMin"), "auto_ban_minutes", settings.auto_ban_minutes ?? 15, "number", t("conf.autoBanMinHelp"), 'min="1" max="525600" step="1" required')}
        ${field(t("conf.rateRps"), "rate_rps", settings.rate_rps, "number", t("conf.rateRpsHelp"), 'min="0.1" step="0.1" required')}
        ${field(t("conf.rateBurst"), "rate_burst", settings.rate_burst, "number", t("conf.rateBurstHelp"), 'min="1" step="1" required')}
        ${field(t("conf.modelRps"), "model_rps", settings.model_rps, "number", t("conf.modelRpsHelp"), 'min="0.1" step="0.1" required')}
        ${field(t("conf.modelBurst"), "model_burst", settings.model_burst, "number", "", 'min="1" step="1" required')}
        ${field(t("conf.globalRps"), "global_model_rps", settings.global_model_rps, "number", t("conf.globalRpsHelp"), 'min="0.1" step="0.1" required')}
        ${field(t("conf.globalBurst"), "global_model_burst", settings.global_model_burst, "number", "", 'min="1" step="1" required')}
        ${field(t("conf.maxModelVal"), "max_model_values", settings.max_model_values, "number", t("conf.maxModelValHelp"), 'min="1" max="1000" step="1" required')}
        ${field(t("conf.maxModelChars"), "max_model_chars", settings.max_model_chars, "number", t("conf.maxModelCharsHelp"), 'min="1024" step="1" required')}
      </div>`),

    `<div class="form-actions"><button type="submit" class="button primary" id="saveBtn" disabled>${t("conf.saveBtn")}</button><button type="button" class="button secondary" id="resetConfig">${t("conf.resetBtn")}</button><span id="msg" role="status"></span></div>`
  ].join("");

  const form = $("#form");
  form.oninput = form.onchange = () => {
    $("#saveBtn").disabled = false;
    const m = $("#msg"); m.textContent = t("conf.unsaved"); m.style.color = "var(--amber)";
  };
  $("#f-min_confidence").addEventListener("input", e => $("#confidenceValue").textContent = `${pct(e.target.value)}%`);
  $("#resetConfig").addEventListener("click", () => renderConfig(state.settings, state.labels));
}

async function loadConfig() {
  try {
    const result = await api("/config");
    renderConfig(result.settings, result.labels);
  } catch (error) {
    showToast(error.message, "error");
  }
}

async function saveConfig(event) {
  event.preventDefault();
  const form = $("#form");
  if (!form.reportValidity()) return;
  const fd = new FormData(form), get = n => fd.get(n), has = n => fd.has(n);
  const lines = n => [...new Set(String(get(n) || "").split(/\r?\n/).map(v => v.trim().toLowerCase()).filter(Boolean))];
  const data = {
    enabled: has("enabled"), mode: get("mode"), min_confidence: Number(get("min_confidence")),
    trust_xff: has("trust_xff"),
    log_valid: has("log_valid"),
    target_url: String(get("target_url") || "").trim(), timeout_sec: Number(get("timeout_sec")),
    preserve_host: has("preserve_host"), verify_tls: has("verify_tls"),
    inspect_path: has("inspect_path"), inspect_query: has("inspect_query"), inspect_headers: has("inspect_headers"),
    inspect_cookies: has("inspect_cookies"), inspect_body: has("inspect_body"),
    inspect_websocket: has("inspect_websocket"), ws_close_on_block: has("ws_close_on_block"),
    ws_max_message_kb: Number(get("ws_max_message_kb") || 64),
    max_body_kb: Number(get("max_body_kb")), max_items: Number(get("max_items")),
    block_labels: fd.getAll("lbl"), ignore_headers: lines("ignore_headers"), mask_headers: lines("mask_headers"),
    rate_limit_enabled: has("rate_limit_enabled"), block_oversize: has("block_oversize"),
    auto_ban_enabled: has("auto_ban_enabled"), auto_ban_minutes: Number(get("auto_ban_minutes") || 15),
    rate_rps: Number(get("rate_rps")), rate_burst: Number(get("rate_burst")),
    model_rps: Number(get("model_rps")), model_burst: Number(get("model_burst")),
    global_model_rps: Number(get("global_model_rps")), global_model_burst: Number(get("global_model_burst")),
    max_model_values: Number(get("max_model_values")), max_model_chars: Number(get("max_model_chars"))
  };
  if (data.mode === "block") {
    if (state.settings?.mode !== "block" && !confirm(t("conf.confirmBlock"))) return;
    if (!data.block_labels.length && !confirm(t("conf.confirmNoLabels"))) return;
  }
  const message = $("#msg"), btn = $("#saveBtn");
  btn.disabled = true; message.textContent = t("conf.saving"); message.style.color = "var(--muted)";
  try {
    await api("/config", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
    showToast(t("toast.saved"), "success");
    await loadConfig();
    const m = $("#msg"); m.textContent = t("conf.saved"); m.style.color = "var(--green)";
  } catch (error) {
    btn.disabled = false;
    message.textContent = error.message; message.style.color = "var(--red)";
    showToast(`${t("toast.saveErr")}${error.message}`, "error");
  }
}

/* ===== Tehdit İzleme & IP Ban (İnteraktif Graph) ===== */
const TH_COLORS = { "sqli": "#ff6b83", "xss": "#ffbd69", "cmdi": "#b59aff", "path-traversal": "#54d6d0", "xxe": "#62a5ff", "ssti-csti": "#36d6a0", "nosqli": "#f58ad6", "ssrf": "#ff8f5e", "ldapi": "#a3e635", "log4shell": "#facc15", "proto-pollution": "#38bdf8", "crlf": "#94a3b8", "ip-banned": "#c084fc" };
const thName = l => LABEL_NAMES[l] || l;
const thAgo = ts => {
  if (!ts) return "—";
  const s = Math.max(0, Math.round((Date.now() - new Date(ts).getTime()) / 1000));
  if (Number.isNaN(s)) return "—";
  if (state.lang === "en") {
    return s < 60 ? `${s}s ago` : s < 3600 ? `${Math.floor(s / 60)}m ago` : s < 86400 ? `${Math.floor(s / 3600)}h ago` : `${Math.floor(s / 86400)}d ago`;
  }
  return s < 60 ? `${s} sn önce` : s < 3600 ? `${Math.floor(s / 60)} dk önce` : s < 86400 ? `${Math.floor(s / 3600)} sa önce` : `${Math.floor(s / 86400)} gün önce`;
};
const fmtDuration = sec => {
  const s = Math.max(0, Math.round(Number(sec) || 0));
  if (state.lang === "en") {
    if (s < 60) return `${s}s`;
    if (s < 3600) return `${Math.floor(s / 60)}m ${s % 60 ? (s % 60) + "s" : ""}`.trim();
    if (s < 86400) return `${Math.floor(s / 3600)}h ${Math.floor((s % 3600) / 60)}m`;
    return `${Math.floor(s / 86400)}d ${Math.floor((s % 86400) / 3600)}h`;
  }
  if (s < 60) return `${s} sn`;
  if (s < 3600) return `${Math.floor(s / 60)} dk ${s % 60 ? (s % 60) + " sn" : ""}`.trim();
  if (s < 86400) return `${Math.floor(s / 3600)} sa ${Math.floor((s % 3600) / 60)} dk`;
  return `${Math.floor(s / 86400)} gün ${Math.floor((s % 86400) / 3600)} sa`;
};

state.threats = {
  sig: "",
  data: null,
  selectedIp: null,
  ipEvents: [],
  ipEventsFor: "",
  ipOpenEvents: new Set(),
  search: "",
  zoom: 1,
  panX: 0,
  panY: 0,
  autoFit: true,
};

async function loadThreats(forceInspector = false) {
  try {
    const d = await api(`/threats?limit=0&minutes=${$("#thWindow").value}`);
    renderThreats(d, forceInspector);
  } catch (error) {
    state.threats.sig = "";
    $("#tmNodes").innerHTML = `<div class="tm-empty"><b>${esc(error.message)}</b></div>`;
    $("#tmLinks").innerHTML = "";
  }
}

async function banIpRequest(ip, minutes, reason = "manual") {
  if (!ip || ip === "?") return;
  try {
    await api("/bans", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ip, minutes: Number(minutes) || 0, reason }),
    });
    const dur = Number(minutes) > 0 ? `${minutes} ${state.lang === "en" ? "min" : "dk"}` : (state.lang === "en" ? "permanently" : "kalıcı");
    showToast(t("toast.banned", { ip, dur }));
    state.threats.sig = "";
    state.threats.selectedIp = ip;
    if (state.page === "audit") await loadAudit();
    else await loadThreats(true);
  } catch (error) {
    showToast(error.message, "error");
  }
}

async function unbanIpRequest(ip) {
  if (!ip) return;
  try {
    await api(`/bans/${encodeURIComponent(ip)}`, { method: "DELETE" });
    showToast(t("toast.unbanned", { ip }));
    state.threats.sig = "";
    if (state.page === "audit") await loadAudit();
    else await loadThreats(true);
  } catch (error) {
    showToast(error.message, "error");
  }
}

function renderBansBar(bans = []) {
  $("#tmBanCount").textContent = bans.length;
}

function computeGraphPositions(nodes, width, height) {
  const cx = width / 2, cy = height / 2;
  const positions = [];
  let idx = 0, ring = 0;
  while (idx < nodes.length) {
    const cap = ring === 0 ? 8 : 8 + ring * 6;
    const count = Math.min(cap, nodes.length - idx);
    const rx = 240 + ring * 165;
    const ry = 185 + ring * 130;
    for (let j = 0; j < count; j++) {
      const angle = -Math.PI / 2 + ((j + 0.5) / count) * Math.PI * 2;
      positions.push({
        node: nodes[idx++],
        x: cx + Math.cos(angle) * rx,
        y: cy + Math.sin(angle) * ry,
        ring,
      });
    }
    ring++;
  }
  return { cx, cy, positions, rings: ring };
}

function applyGraphTransform() {
  const stage = $("#tmStage");
  if (!stage) return;
  const T = state.threats;
  stage.style.transform = `translate(${T.panX}px, ${T.panY}px) scale(${T.zoom})`;
}

function renderThreatGraph() {
  const T = state.threats, d = T.data;
  if (!d) return;
  const all = d.attackers || [];
  const q = T.search.trim().toLowerCase();
  const filtered = q
    ? all.filter(a => a.ip.toLowerCase().includes(q) || a.labels.some(l => l.label.toLowerCase().includes(q) || thName(l.label).toLowerCase().includes(q)))
    : all;

  $("#tmNodeCounter").textContent = q ? `${filtered.length} / ${all.length} ${t("threats.sourcesUnit")}` : `${all.length} ${t("threats.sourcesUnit")}`;

  const vp = $("#tmViewport"), stage = $("#tmStage"), nodesEl = $("#tmNodes");
  if (!vp || !stage) return;
  const vw = vp.clientWidth || 860, vh = vp.clientHeight || 560;

  const ringCount = filtered.length <= 8 ? 1 : filtered.length <= 22 ? 2 : filtered.length <= 42 ? 3 : Math.ceil(filtered.length / 18) + 1;
  const W = Math.max(vw, 560 + ringCount * 340);
  const H = Math.max(vh, 460 + ringCount * 270);
  stage.style.width = `${W}px`;
  stage.style.height = `${H}px`;

  if (T.autoFit) {
    const fit = Math.min(1, Math.min(vw / W, vh / H) * 0.94);
    T.zoom = Number(fit.toFixed(3));
    T.panX = Math.round((vw - W * T.zoom) / 2);
    T.panY = Math.round((vh - H * T.zoom) / 2);
    T.autoFit = false;
  }
  applyGraphTransform();

  const { cx, cy, positions } = computeGraphPositions(filtered, W, H);
  const centerNode = $("#tmCenterNode");
  centerNode.style.left = `${cx}px`;
  centerNode.style.top = `${cy}px`;

  if (!filtered.length) {
    nodesEl.innerHTML = `<div class="tm-empty tm-empty-float"><b>${t("threats.emptyTitle")}</b><span>${q ? t("threats.emptyFilter") : t("threats.emptyWindow")}</span></div>`;
  } else {
    nodesEl.innerHTML = positions.map(({ node: a, x, y }, i) => {
      const cls = a.banned ? "banned" : a.blocked ? "blocked" : "detected";
      const sel = T.selectedIp === a.ip ? "selected" : "";
      const tags = a.labels.slice(0, 2).map(l => `<span class="tm-gtag" style="--c:${TH_COLORS[l.label] || "#8291aa"}">${esc(l.label)} <b>${formatNumber(l.count)}</b></span>`).join("");
      const more = a.labels.length > 2 ? `<span class="tm-gtag more">+${a.labels.length - 2}</span>` : "";
      const badge = a.banned ? `<span class="tm-gbadge banned">⊘ ${t("badge.banned")}</span>` : `<span class="tm-gbadge">${formatNumber(a.total)} ${t("threats.attacksUnit")}</span>`;
      return `<button type="button" class="tm-gnode ${cls} ${sel}" data-select-ip="${esc(a.ip)}" data-x="${x.toFixed(1)}" data-y="${y.toFixed(1)}" data-total="${a.total}" style="left:${x.toFixed(1)}px;top:${y.toFixed(1)}px;--delay:${Math.min(i * 0.03, 0.5)}s">
        <div class="tm-gnode-top"><span class="tm-dot"></span><b class="tm-ip">${esc(a.ip)}</b>${badge}</div>
        <div class="tm-gnode-sub"><span class="red">${formatNumber(a.blocked)}</span> / <span class="amber">${formatNumber(a.detected)}</span> · <span data-ts="${esc(a.last_seen)}">${thAgo(a.last_seen)}</span></div>
        ${tags ? `<div class="tm-gtags">${tags}${more}</div>` : ""}
      </button>`;
    }).join("");
  }

  drawThreatLinks(W, H, cx, cy, positions);
}

function drawThreatLinks(W, H, cx, cy, positions) {
  const svg = $("#tmLinks");
  if (!svg) return;
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const hubY = cy - 18;
  const appY = cy + 92;
  const R = 48;

  const packets = (id, color, n, dur) => Array.from({ length: n }, (_, j) =>
    `<circle r="3" class="tm-pkt" fill="${color}" style="color:${color}"><animateMotion dur="${dur}s" begin="${(j * dur / n).toFixed(2)}s" repeatCount="indefinite"><mpath href="#${id}"/></animateMotion></circle>`).join("");

  let out = "", k = 0;
  const maxRing = positions.reduce((m, p) => Math.max(m, p.ring), -1);
  for (let r = 0; r <= maxRing; r++) {
    out += `<ellipse cx="${cx}" cy="${cy}" rx="${240 + r * 165}" ry="${185 + r * 130}" class="tm-orbit-guide"/>`;
  }

  positions.forEach(({ node: a, x, y }) => {
    const dx = cx - x, dy = hubY - y;
    const dist = Math.hypot(dx, dy) || 1;
    const ux = dx / dist, uy = dy / dist;
    const x1 = x + ux * 58, y1 = y + uy * 28;
    const x2 = cx - ux * R, y2 = hubY - uy * R;
    const mx = (x1 + x2) / 2 - uy * 24, my = (y1 + y2) / 2 + ux * 24;
    const d = `M${x1.toFixed(1)},${y1.toFixed(1)} Q${mx.toFixed(1)},${my.toFixed(1)} ${x2.toFixed(1)},${y2.toFixed(1)}`;
    const isSel = state.threats.selectedIp === a.ip;
    const color = a.banned ? "#c084fc" : a.blocked ? "#ff6b83" : "#ffbd69";
    const id = `tl${k++}`;
    const pktCount = a.banned ? 0 : Math.min(3, 1 + Math.floor(Math.log2((a.total || 1) + 1) / 2));
    out += `<path id="${id}" d="${d}" class="tm-link-base ${isSel ? "selected" : ""}"/>`
         + `<path d="${d}" class="tm-link-flow ${a.banned ? "banned" : ""} ${isSel ? "selected" : ""}" stroke="${color}"/>`
         + `<circle cx="${x1.toFixed(1)}" cy="${y1.toFixed(1)}" r="${isSel ? 5 : 3.5}" fill="${color}"/>`
         + (pktCount ? packets(id, color, pktCount, 2.2 + (k % 3) * 0.4) : "");
  });

  const dApp = `M${cx.toFixed(1)},${(hubY + R + 2).toFixed(1)} L${cx.toFixed(1)},${(appY - 24).toFixed(1)}`;
  out += `<path id="tlApp" d="${dApp}" class="tm-link-base"/><path d="${dApp}" class="tm-link-flow" stroke="#54d6d0"/>` + packets("tlApp", "#54d6d0", 3, 1.8);
  svg.innerHTML = out;
}

async function selectThreatIp(ip) {
  const T = state.threats;
  T.selectedIp = ip;
  T.ipOpenEvents.clear();
  renderThreatGraph();
  renderThreatInspector();
  await loadIpAttackEvents(ip);
}

async function loadIpAttackEvents(ip) {
  const T = state.threats;
  if (!ip) return;
  try {
    const res = await api(`/events?ip=${encodeURIComponent(ip)}&size=30`);
    if (T.selectedIp !== ip) return;
    T.ipEvents = res.items || [];
    T.ipEventsFor = ip;
    renderThreatInspectorEvents();
  } catch (error) {
    if (T.selectedIp === ip && $("#tmIpEvents")) {
      $("#tmIpEvents").innerHTML = `<div class="empty-muted">${esc(error.message)}</div>`;
    }
  }
}

function renderThreatInspector() {
  const box = $("#tmInspector"), T = state.threats, d = T.data;
  if (!box) return;
  const ip = T.selectedIp;
  const a = (d?.attackers || []).find(x => x.ip === ip);
  if (!ip || !a) {
    box.innerHTML = `<div class="tm-insp-empty"><b>${t("threats.inspEmptyTitle")}</b><span>${t("threats.inspEmptySub")}</span></div>`;
    return;
  }
  const ban = a.ban;
  const statusCls = a.banned ? "banned" : a.blocked ? "blocked" : "detected";
  const statusTxt = a.banned ? t("badge.banned") : a.blocked ? t("badge.blocked") : t("badge.detected");
  const defMin = state.settings?.auto_ban_minutes || 15;
  const max = Math.max(...a.labels.map(l => l.count), 1);
  const labelRows = a.labels.length
    ? a.labels.map(l => `<li style="--c:${TH_COLORS[l.label] || "#8291aa"}"><span class="tm-lname" title="${esc(l.label)}">${esc(thName(l.label))}</span><span class="tm-bar"><i style="width:${Math.max(8, l.count / max * 100)}%"></i></span><b>${formatNumber(l.count)}</b></li>`).join("")
    : `<li class="empty-muted">${t("threats.noLabels")}</li>`;

  const banSection = a.banned && ban
    ? `<div class="tm-ban-box is-banned">
        <div class="tm-ban-status"><span>${t("threats.currentlyBanned")}</span><b>${ban.permanent ? t("threats.permBan") : fmtDuration(ban.remaining_sec) + " " + t("threats.left")}</b></div>
        <div class="tm-ban-reason">${t("threats.reason")} <code>${esc(ban.reason || "manual")}</code></div>
        <div class="tm-ban-actions">
          <button type="button" class="button secondary small" data-unban-ip="${esc(a.ip)}">${t("threats.unbanBtn")}</button>
        </div>
      </div>`
    : `<div class="tm-ban-box">
        <div class="tm-ban-title">${t("threats.banTitle")}</div>
        <div class="tm-ban-presets">
          <button type="button" class="tm-preset" data-ban-ip="${esc(a.ip)}" data-ban-min="15">${t("threats.p15m")}</button>
          <button type="button" class="tm-preset" data-ban-ip="${esc(a.ip)}" data-ban-min="60">${t("threats.p1h")}</button>
          <button type="button" class="tm-preset" data-ban-ip="${esc(a.ip)}" data-ban-min="1440">${t("threats.p24h")}</button>
          <button type="button" class="tm-preset" data-ban-ip="${esc(a.ip)}" data-ban-min="0">${t("threats.pPerm")}</button>
        </div>
        <div class="tm-ban-custom">
          <input type="number" class="form-control" id="tmInspBanMin" min="0" max="525600" value="${esc(defMin)}" placeholder="${t("threats.minInputPh")}">
          <span>min</span>
          <button type="button" class="button primary small" id="tmInspBanBtn" data-ip="${esc(a.ip)}">${t("threats.banBtn")}</button>
        </div>
      </div>`;

  box.innerHTML = `
    <div class="tm-insp-head">
      <div>
        <div class="panel-kicker">SOURCE INSPECTOR</div>
        <div class="tm-insp-ip-row"><b class="tm-insp-ip">${esc(a.ip)}</b><span class="badge ${statusCls}">${statusTxt}</span></div>
        <small class="tm-insp-seen">${t("threats.lastSeen")} <span data-ts="${esc(a.last_seen)}">${thAgo(a.last_seen)}</span></small>
      </div>
      <button type="button" class="text-link" id="tmFilterAllEvents" data-ip="${esc(a.ip)}">${t("threats.openInEvents")}</button>
    </div>
    ${banSection}
    <div class="tm-insp-stats">
      <div><span>${t("threats.statTotal")}</span><b>${formatNumber(a.total)}</b></div>
      <div><span>${t("threats.statBlocked")}</span><b class="red">${formatNumber(a.blocked)}</b></div>
      <div><span>${t("threats.statDetected")}</span><b class="amber">${formatNumber(a.detected)}</b></div>
    </div>
    <div class="tm-insp-block">
      <div class="det-title">${t("threats.triedLabels")} (${a.labels.length})</div>
      <ul class="tm-attacks">${labelRows}</ul>
    </div>
    <div class="tm-insp-block tm-insp-events-wrap">
      <div class="det-title">${t("threats.attackHistory")}</div>
      <div id="tmIpEvents" class="tm-ip-events"><div class="empty-muted">${t("common.loading")}</div></div>
    </div>`;

  if (T.ipEventsFor === a.ip) renderThreatInspectorEvents();
}

function renderThreatInspectorEvents() {
  const container = $("#tmIpEvents"), T = state.threats;
  if (!container) return;
  const list = T.ipEvents || [];
  if (!list.length) {
    container.innerHTML = `<div class="empty-muted">${t("threats.noIpEvents")}</div>`;
    return;
  }
  container.innerHTML = list.map(ev => {
    const open = T.ipOpenEvents.has(ev.id);
    const findings = ev.findings || [];
    const labels = (ev.labels || []).map(lb => `<span class="tag ${normalizeLabel(lb)}">${esc(lb)}</span>`).join("");
    const detail = open ? `
      <div class="tm-ev-detail">
        ${findings.length ? findings.map(f => `
          <div class="tm-finding">
            <div class="tm-finding-top"><span class="tag ${normalizeLabel(f.label)}">${esc(f.label)}</span><span>${t("threats.loc")} <b>${esc(f.where)}</b> (<code>${esc(f.path)}</code>)</span><span>${t("threats.conf")} <b>${Math.round(Number(f.confidence || 0) * 100)}%</b></span></div>
            <pre class="code-block">${esc(f.text)}</pre>
          </div>`).join("") : `<div class="empty-muted">${esc((ev.labels || []).join(", "))}</div>`}
      </div>` : "";
    return `<div class="tm-ev-item ${open ? "open" : ""}" data-tm-ev="${esc(ev.id)}">
      <div class="tm-ev-row">
        <span class="time-cell">${formatTime(ev.ts)}</span>
        <span class="badge ${actionClass(ev.action)}">${actionLabel(ev.action)}</span>
        <span class="request-method">${esc(ev.method)}</span>
        <code class="tm-ev-path" title="${esc(ev.path)}">${esc(ev.path)}</code>
        <span class="tm-ev-chev">${open ? "⌄" : "›"}</span>
      </div>
      <div class="tm-ev-tags">${labels}</div>
      ${detail}
    </div>`;
  }).join("");
}

function renderThreats(d, forceInspector = false) {
  const T = state.threats, sig = JSON.stringify(d);
  const prevCount = (T.data?.attackers || []).length;
  T.data = d;
  $("#tmTarget").textContent = (state.settings?.target_url || "—").replace(/^https?:\/\//, "");
  if (sig !== T.sig || forceInspector) {
    T.sig = sig;
    const s = d.summary, list = d.attackers || [];
    if (list.length !== prevCount) T.autoFit = true;

    const kpi = (title, val, c = "") => `<div class="tm-kpi ${c}"><span>${title}</span><b>${val}</b></div>`;
    $("#thKpis").innerHTML =
      kpi(t("threats.kpiAttackers"), formatNumber(s.attackers)) +
      kpi(t("threats.kpiEvents"), formatNumber(s.events)) +
      kpi(t("threats.kpiBlocked"), formatNumber(s.blocked), "red") +
      kpi(t("threats.kpiDetected"), formatNumber(s.detected), "amber") +
      kpi(t("threats.kpiBanned"), formatNumber(s.banned || 0), "purple") +
      kpi(t("threats.kpiTop"), s.top_label ? esc(thName(s.top_label)) : "—", "small");

    if (!T.selectedIp && list.length) {
      T.selectedIp = list[0].ip;
      loadIpAttackEvents(T.selectedIp);
    } else if (T.selectedIp && list.some(a => a.ip === T.selectedIp)) {
      loadIpAttackEvents(T.selectedIp);
    }

    renderBansBar(d.bans || []);
    renderThreatGraph();
    renderThreatInspector();
  }
  $$("#threats [data-ts]").forEach(el => el.textContent = thAgo(el.dataset.ts));
}

/* ===== Denetim Kayıtları (Audit Logs) ===== */
async function loadAudit() {
  try {
    const res = await api("/audit");
    state.audit.items = res.items || [];
    state.audit.summary = res.summary || { total: 0, banned: 0, unbanned_attacker: 0, former_banned: 0 };
    $("#auditNavCount").textContent = state.audit.summary.banned || 0;
    renderAudit();
  } catch (error) {
    showToast(error.message, "error");
  }
}

function renderAudit() {
  const A = state.audit, s = A.summary;
  const kpi = (title, val, c = "", st = "") => `<div class="tm-kpi ${c}" data-au-tab="${st}" style="cursor:pointer"><span>${title}</span><b>${formatNumber(val)}</b></div>`;
  if ($("#auditKpis")) {
    $("#auditKpis").innerHTML =
      kpi(t("audit.kpiTotal"), s.total, "", "") +
      kpi(t("audit.kpiBanned"), s.banned, "purple", "banned") +
      kpi(t("audit.kpiAttacker"), s.unbanned_attacker, "amber", "unbanned_attacker") +
      kpi(t("audit.kpiFormer"), s.former_banned, "", "former_banned");
  }

  $$("#auditTabs .au-tab").forEach(b => b.classList.toggle("active", b.dataset.auTab === A.status));
  if ($("#auStatus")) $("#auStatus").value = A.status;

  const q = A.q.trim().toLowerCase();
  const filtered = (A.items || []).filter(it => {
    if (A.status && it.status !== A.status) return false;
    if (A.label && !it.labels.some(l => l.label === A.label)) return false;
    if (q) {
      const hay = `${it.ip} ${it.ban?.reason || ""} ${it.labels.map(l => l.label).join(" ")}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  if ($("#auditCounter")) $("#auditCounter").textContent = `${formatNumber(filtered.length)} IP`;
  const tbody = $("#auditBody");
  if (!tbody) return;
  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty-state">${t("audit.empty")}</td></tr>`;
    return;
  }

  const defMin = state.settings?.auto_ban_minutes || 15;
  tbody.innerHTML = filtered.map(it => {
    const stBadge = it.status === "banned"
      ? `<span class="badge banned">⊘ ${t("badge.banned")}</span>`
      : it.status === "former_banned"
      ? `<span class="badge former">↺ ${t("badge.former")}</span>`
      : `<span class="badge attacker">⌁ ${t("badge.attacker")}</span>`;

    const tags = it.labels.length
      ? it.labels.slice(0, 4).map(l => `<span class="tag ${normalizeLabel(l.label)}">${esc(l.label)} <b>${formatNumber(l.count)}</b></span>`).join("") + (it.labels.length > 4 ? `<span class="tag">+${it.labels.length - 4}</span>` : "")
      : `<span class="tag">${t("common.noLabel")}</span>`;

    let banHtml = `<span class="au-ban-meta">${t("audit.noBanRecord")}</span>`;
    if (it.status === "banned" && it.ban) {
      const rem = it.ban.permanent ? t("threats.permBan") : `${fmtDuration(it.ban.remaining_sec)} ${t("threats.left")}`;
      banHtml = `<div class="au-ban-meta"><b>${esc(rem)}</b><small>${t("threats.reason")} <code>${esc(it.ban.reason || "manual")}</code></small></div>`;
    } else if (it.status === "former_banned" && it.ban) {
      const whyEnd = it.ban.end_type === "manual" ? t("audit.unbannedManual") : t("audit.unbannedExpired");
      banHtml = `<div class="au-ban-meta"><b>${esc(whyEnd)}</b> (${thAgo(it.ban.ended_ts)})<small>${t("threats.reason")} <code>${esc(it.ban.reason || "manual")}</code></small></div>`;
    }

    const actBtn = it.status === "banned"
      ? `<button type="button" class="button secondary small" data-unban-ip="${esc(it.ip)}">${t("threats.unbanBtn")}</button>`
      : `<button type="button" class="button primary small" data-ban-ip="${esc(it.ip)}" data-ban-min="${defMin}">${it.status === "former_banned" ? t("threats.rebanBtn") : t("threats.banBtn")} (${defMin}m)</button>`;

    return `<tr>
      <td class="client-cell"><b>${esc(it.ip)}</b></td>
      <td>${stBadge}</td>
      <td><b>${formatNumber(it.total)}</b> <span class="muted">(${formatNumber(it.blocked)} / ${formatNumber(it.detected)})</span></td>
      <td><div class="tag-list">${tags}</div></td>
      <td>${banHtml}</td>
      <td class="time-cell">${thAgo(it.last_seen)}</td>
      <td><div class="au-actions">${actBtn}<button type="button" class="button secondary small" data-audit-events="${esc(it.ip)}">${t("audit.viewRequests")} →</button></div></td>
    </tr>`;
  }).join("");
}

function initSidebarBehavior() {
  const saved = localStorage.getItem("waf_sb_collapsed");
  const startCollapsed = saved === null ? true : saved === "1";
  document.body.classList.toggle("sb-collapsed", startCollapsed);
  $("#sbPinBtn").textContent = startCollapsed ? "»" : "«";

  const togglePinSidebar = () => {
    const collapsed = !document.body.classList.contains("sb-collapsed");
    document.body.classList.toggle("sb-collapsed", collapsed);
    document.body.classList.remove("sb-hover");
    localStorage.setItem("waf_sb_collapsed", collapsed ? "1" : "0");
    $("#sbPinBtn").textContent = collapsed ? "»" : "«";
  };

  $("#sbPinBtn").addEventListener("click", togglePinSidebar);
  $("#sbToggleBtn").addEventListener("click", togglePinSidebar);

  // Mouse sola geldiğinde (veya menü üzerine gelindiğinde) kendiliğinden açılsın
  const openHover = () => {
    if (document.body.classList.contains("sb-collapsed")) document.body.classList.add("sb-hover");
  };
  const closeHover = () => {
    document.body.classList.remove("sb-hover");
  };
  $("#sbHoverZone").addEventListener("mouseenter", openHover);
  $("#sidebar").addEventListener("mouseenter", openHover);
  $("#sidebar").addEventListener("mouseleave", closeHover);
  window.addEventListener("mousemove", e => {
    if (!document.body.classList.contains("sb-collapsed")) return;
    if (e.clientX <= 14) openHover();
    else if (document.body.classList.contains("sb-hover") && e.clientX > 260) closeHover();
  });
}

function initThreatGraphInteractions() {
  const vp = $("#tmViewport");
  if (!vp) return;
  const T = state.threats;
  let dragging = false, startX = 0, startY = 0;

  vp.addEventListener("pointerdown", e => {
    if (e.target.closest(".tm-gnode") || e.target.closest("button")) return;
    dragging = true;
    startX = e.clientX - T.panX;
    startY = e.clientY - T.panY;
    vp.classList.add("dragging");
  });
  window.addEventListener("pointermove", e => {
    if (!dragging) return;
    T.panX = e.clientX - startX;
    T.panY = e.clientY - startY;
    applyGraphTransform();
  });
  window.addEventListener("pointerup", () => {
    if (!dragging) return;
    dragging = false;
    vp.classList.remove("dragging");
  });
  vp.addEventListener("wheel", e => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.12 : 0.89;
    const next = Math.min(2.2, Math.max(0.35, T.zoom * factor));
    const rect = vp.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    T.panX = mx - (mx - T.panX) * (next / T.zoom);
    T.panY = my - (my - T.panY) * (next / T.zoom);
    T.zoom = Number(next.toFixed(3));
    applyGraphTransform();
  }, { passive: false });

  $("#tmZoomIn").addEventListener("click", () => { T.zoom = Math.min(2.2, Number((T.zoom * 1.18).toFixed(3))); applyGraphTransform(); });
  $("#tmZoomOut").addEventListener("click", () => { T.zoom = Math.max(0.35, Number((T.zoom * 0.84).toFixed(3))); applyGraphTransform(); });
  $("#tmZoomReset").addEventListener("click", () => { T.autoFit = true; renderThreatGraph(); });
  $("#tmSearch").addEventListener("input", e => { T.search = e.target.value; T.autoFit = true; renderThreatGraph(); });
  $("#thRefreshBtn").addEventListener("click", () => { T.sig = ""; loadThreats(true); });
  $("#tmViewAllBans").addEventListener("click", () => {
    state.audit.status = "";
    setPage("audit");
  });
  $("#tmQuickBanForm").addEventListener("submit", e => {
    e.preventDefault();
    const ip = $("#tmQuickIp").value.trim(), min = $("#tmQuickMin").value;
    if (!ip) return;
    $("#tmQuickIp").value = "";
    banIpRequest(ip, min, "manual");
  });
}

async function clearEvents() {
  if (!confirm(t("toast.clearConfirm"))) return;
  try {
    await api("/events", { method: "DELETE" });
    state.pg.evs = state.pg.evs2 = 1; state.details = {}; state.open.clear(); renderEvents();
    showToast(t("toast.cleared"));
    await refreshDashboard();
  } catch (error) { showToast(error.message, "error"); }
}

function init() {
  initSidebarBehavior();
  applyStaticI18n();
  $$("#langSwitch .lang-btn").forEach(btn => btn.addEventListener("click", () => setLang(btn.dataset.lang)));
  $$(".nav-item").forEach(button => button.addEventListener("click", () => setPage(button.dataset.t)));
  $$("[data-t='conf']:not(.nav-item)").forEach(button => button.addEventListener("click", () => setPage("conf")));
  $("#refreshBtn").addEventListener("click", () => refreshDashboard(true));
  $("#eventsRefreshBtn").addEventListener("click", () => refreshDashboard(true));
  $("#auditRefreshBtn").addEventListener("click", () => loadAudit());
  $("#clearBtn").addEventListener("click", clearEvents);
  $("#thWindow").addEventListener("change", () => { state.threats.sig = ""; state.threats.autoFit = true; loadThreats(true); });
  initThreatGraphInteractions();
  new ResizeObserver(() => { if (!$("#threats").classList.contains("hide")) renderThreatGraph(); }).observe($("#tmViewport"));
  $("#logoutBtn").addEventListener("click", () =>
    fetch("/__waf__/logout", { method: "POST" }).finally(() => { location.href = "/__waf__/login"; }));

  // Audit filtreleri
  $("#auStatus").addEventListener("change", e => { state.audit.status = e.target.value; renderAudit(); });
  $("#auLabel").addEventListener("change", e => { state.audit.label = e.target.value; renderAudit(); });
  $("#auSearch").addEventListener("input", e => { state.audit.q = e.target.value; renderAudit(); });
  $("#auReset").addEventListener("click", () => {
    state.audit.status = ""; state.audit.label = ""; state.audit.q = "";
    $("#auStatus").value = ""; $("#auLabel").value = ""; $("#auSearch").value = "";
    renderAudit();
  });

  // Arama + filtreler (300 ms gecikmeli yenileme)
  let deb;
  const go = () => { clearTimeout(deb); deb = setTimeout(() => refreshDashboard(), 300); };
  ["#eventSearch", "#eventSearch2"].forEach(sel => $(sel).addEventListener("input", e => {
    $("#eventSearch").value = $("#eventSearch2").value = e.target.value;
    state.pg.evs = state.pg.evs2 = 1; go();
  }));
  const readFilters = () => { state.f = { from: $("#fFrom").value, to: $("#fTo").value, ip: $("#fIp").value.trim(), label: $("#fLabel").value, action: $("#fAction").value }; };
  const syncFilters = () => { $("#fFrom").value = state.f.from; $("#fTo").value = state.f.to; $("#fIp").value = state.f.ip; $("#fLabel").value = state.f.label; $("#fAction").value = state.f.action; };
  ["#fFrom", "#fTo", "#fIp", "#fLabel", "#fAction"].forEach(sel => $(sel).addEventListener("input", () => { readFilters(); state.pg.evs2 = 1; go(); }));
  $("#fReset").addEventListener("click", () => { state.f = { from: "", to: "", ip: "", label: "", action: "" }; syncFilters(); state.pg.evs2 = 1; refreshDashboard(); });
  $("#viewAll").addEventListener("click", () => {
    state.f = { from: "", to: "", ip: "", label: "", action: "flagged" }; syncFilters();
    $("#eventSearch").value = $("#eventSearch2").value = "";
    state.pg.evs2 = 1; setPage("events");
  });

  // Tablo, tehdit grafiği ve denetim kayıtları tıklamaları
  document.addEventListener("click", event => {
    const auTab = event.target.closest("[data-au-tab]");
    if (auTab) {
      state.audit.status = auTab.dataset.auTab;
      return renderAudit();
    }
    const auEvBtn = event.target.closest("[data-audit-events]");
    if (auEvBtn) {
      state.f = { from: "", to: "", ip: auEvBtn.dataset.auditEvents, label: "", action: "" };
      syncFilters();
      state.pg.evs2 = 1;
      return setPage("events");
    }
    const unban = event.target.closest("[data-unban-ip]");
    if (unban) {
      event.stopPropagation();
      return unbanIpRequest(unban.dataset.unbanIp);
    }
    const presetBan = event.target.closest("[data-ban-ip]");
    if (presetBan) {
      return banIpRequest(presetBan.dataset.banIp, presetBan.dataset.banMin, "manual");
    }
    if (event.target.closest("#tmInspBanBtn")) {
      const btn = event.target.closest("#tmInspBanBtn");
      return banIpRequest(btn.dataset.ip, $("#tmInspBanMin")?.value || 0, "manual");
    }
    const filterIpBtn = event.target.closest("#tmFilterAllEvents");
    if (filterIpBtn) {
      state.f = { from: "", to: "", ip: filterIpBtn.dataset.ip, label: "", action: "" };
      syncFilters();
      state.pg.evs2 = 1;
      return setPage("events");
    }
    const tmEv = event.target.closest("[data-tm-ev]");
    if (tmEv) {
      const id = tmEv.dataset.tmEv, open = state.threats.ipOpenEvents;
      open.has(id) ? open.delete(id) : open.add(id);
      return renderThreatInspectorEvents();
    }
    const selIp = event.target.closest("[data-select-ip]");
    if (selIp) {
      return selectThreatIp(selIp.dataset.selectIp);
    }
    const pg = event.target.closest("[data-pg]");
    if (pg) {
      if (!pg.disabled) { const [k, p] = pg.dataset.pg.split(":"); state.pg[k] = Number(p); k === "evs3" ? renderEvents() : refreshDashboard(); }
      return;
    }
    const pin = event.target.closest("[data-pin]");
    if (pin) return togglePin(pin.dataset.pin);
    const row = event.target.closest("tr.ev");
    if (row?.dataset.eventId) toggleEvent(row.dataset.eventId);
  });

  savePins();
  $("#form").addEventListener("submit", saveConfig);
  refreshDashboard();
  loadConfig();
  loadAudit();
  state.refreshTimer = setInterval(() => {
    const vis = id => !$(id).classList.contains("hide");
    if (vis("#threats")) {
      if (!state.threats.ipOpenEvents.size) loadThreats();
    } else if (vis("#audit")) {
      loadAudit();
    } else if (!state.open.size && (vis("#dash") || vis("#events"))) {
      refreshDashboard();
    }
  }, 3000);
}
document.addEventListener("DOMContentLoaded", init);
