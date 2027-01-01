"""OpenCode Failover Dashboard Web UI (Tabler 1.2 + White/Orange, antislop-ui)."""
import json
import re
import sys

I18N = {
    "tr": {
        "title": "OpenCode Model Paneli",
        "brand": "OpenCode",
        "brand_sub": "Failover",
        "nav_group_ops": "Operasyon",
        "nav_group_sys": "Sistem",
        "nav_models": "Modeller",
        "nav_order": "Tercih Sırası",
        "nav_chats": "İzlenen Sohbetler",
        "nav_history": "Geçmiş & Kota",
        "nav_api": "API ekle",
        "nav_about": "Hakkında",
        "collapse_sidebar": "Kenar çubuğunu daralt",
        "open_menu": "Menüyü aç",
        "h1": "Model Failover Kontrolü",
        "desc": ("Tüm sohbetleri izler. Bir model hata verdiğinde sıradaki çalışan modeli boş oturumda doğrular ve aktif sohbete uygular."),
        "watch_off": "İzlemeyi duraklat",
        "watch_on": "İzlemeyi başlat",
        "watch_label": "Otomatik izleme",
        "next_model": "Sıradaki modeli dene",
        "stop": "Durdur",
        "watch_active_badge": "İzleme aktif",
        "watch_off_badge": "İzleme duraklatıldı",
        "open_chat": "Aktif sohbet modeli",
        "last_check": "Son kontrol",
        "next_test": "sonraki test {n} sn sonra",
        "no_api_before_error": "Hata algılanmadan API isteği gönderilmez.",
        "idle_note": "İşlem yok — izleme sürüyor",
        "last_op": "Son işlem:",
        "f_all": "Tümü",
        "f_ok": "Çalışan",
        "f_quota": "Kota dolu",
        "f_other": "Diğer hata",
        "f_untested": "Test edilmedi",
        "f_free": "Ücretsiz",
        "f_media": "Medya destekli",
        "search_placeholder": "Model, sağlayıcı veya sohbet ara...",
        "filter_empty": "Seçili filtrelere uyan model bulunamadı.",
        "filter_reset": "Filtreleri sıfırla",
        "kpi_working": "Çalışan model",
        "kpi_quota": "Kota dolu",
        "kpi_chats": "İzlenen sohbet",
        "kpi_last_switch": "Son geçiş",
        "no_switch": "Henüz yok",
        "tab_chats": "Sohbetler",
        "tab_models": "Modeller",
        "tab_history": "Geçmiş",
        "close": "Kapat",
        "theme_light": "Açık",
        "theme_dark": "Koyu",
        "phone_open": "Telefondan aç",
        "phone_title": "Telefondan aç",
        "phone_hint": "QR kodu telefonunuzla okutun veya adresi tarayıcıya yazın. Tarayıcı menüsünden 'Ana ekrana ekle' ile uygulama gibi açabilirsiniz.",
        "phone_tailscale": "Tailscale ile uzaktan",
        "phone_tunnel": "İnternetten bağlan (OpenTunnel, kurulum gerekmez)",
        "phone_tunnel_connecting": "İnternet tüneli bağlanıyor…",
        "copy": "Adresi kopyala",
        "copied": "Kopyalandı",
        "timeline_empty": "Henüz otomatik geçiş kaydı yok. Bir model hata verdiğinde failover geçmişi burada listelenir.",
        "quota_empty": "Yerel veritabanında kayıtlı kota hatası bulunmuyor.",
        "order_title": "Tercih Sırası",
        "order_badge": "Sürükle-bırak",
        "order_desc": "Sıralama yalnızca modele göre yapılır. Hata durumunda 1. sıradan başlayarak ilk çalışan modele geçilir.",
        "col_rank": "Sıra",
        "col_model": "Model",
        "col_provider": "Sağlayıcı",
        "col_score": "Kalite Puanı",
        "col_cost": "Maliyet",
        "col_result": "Test Durumu",
        "col_action": "İşlem",
        "save_order": "Sıralamayı kaydet",
        "reset_order": "Varsayılana dön",
        "move_up": "Yukarı taşı",
        "move_down": "Aşağı taşı",
        "no_model": "Listelenecek model bulunamadı. OpenCode uygulamasının çalıştığından emin olun.",
        "backup": "+{n} yedek",
        "sessions_title": "İzlenen Sohbetler",
        "sessions_badge": "{n} sohbet",
        "col_chat": "Sohbet",
        "col_active_model": "Aktif model",
        "col_last_activity": "Son etkinlik",
        "no_chat": "Aktif sohbet bulunamadı. OpenCode içinde bir sohbet açıldığında burada listelenir.",
        "untitled": "(başlıksız)",
        "open_badge": "AÇIK",
        "try_btn": "Test et",
        "testing_btn": "Test ediliyor...",
        "testing_toast": "{name} test ediliyor. Sonuç birkaç saniye içinde güncellenecek.",
        "free": "Ücretsiz",
        "paid": "Ücretli",
        "untested_badge": "Test edilmedi",
        "models_n": "{n} model",
        "hist_title": "Otomatik geçiş geçmişi",
        "quota_hist": "Geçmiş kota hataları (yerel kayıt)",
        "api_fail": "OpenCode sunucusuna bağlanılamadı. Masaüstü uygulamasının açık olduğundan emin olup sayfayı yenileyin.",
        "api_retry": "Tekrar dene",
        "footer": "OpenCode Dashboard · {models} model · {providers} sağlayıcı · {ok} çalışan · {quota} kota dolu · {chats} sohbet",
        "telegram": "Telegram kanalı",
        "update_check": "Güncellemeyi kontrol et",
        "update_menu": "Güncelleme",
        "update_checking": "Güncelleme kontrol ediliyor...",
        "update_latest": "Güncelsiniz: v{v}",
        "update_available": "Yeni sürüm var: v{latest} (mevcut: v{current})",
        "update_error": "Güncelleme kontrolü başarısız: {err}",
        "update_title": "Yazılım güncelleme",
        "update_current": "Mevcut sürüm",
        "update_latest_v": "Son sürüm",
        "update_now": "Tek tıkla güncelle ve yeniden başlat",
        "update_dl_exe": "EXE indir",
        "update_dl_apk": "APK indir",
        "update_downloading": "İndiriliyor... %{p}",
        "update_installing": "Kuruluyor, uygulama yeniden başlatılıyor...",
        "update_available_hint": "Yeni sürüm hazır (v{latest}). Tek tıkla indirip kurulacak ve uygulama yeniden başlatılacak.",
        "update_web_hint": "Tarayıcıdan otomatik kurulum yapılamaz. Aşağıdaki dosyayı indirip eskisinin üzerine yazın.",
        "update_failed": "Güncelleme başarısız: {err}",
        "update_err_no_asset": "İndirilebilir güncelleme dosyası bulunamadı.",
        "update_err_not_exe": "Bu sürümden otomatik güncelleme yapılamaz; dosyayı elle indirin.",
        "update_err_already_running": "Güncelleme zaten sürüyor.",
        "update_ok_toast": "Güncelleme başlatıldı; indirilince uygulama yeniden başlayacak.",
        "update_auto_label": "Otomatik güncelle",
        "update_auto_hint": "Yeni sürüm çıkınca arka planda indirilip kurulur; uygulama kendini yeniden başlatır.",
        "update_auto_on": "Otomatik güncelleme açık.",
        "update_auto_off": "Otomatik güncelleme kapalı.",
        "update_auto_downloading": "Otomatik güncelleme: v{latest} indiriliyor…",
        "update_auto_installing": "Güncelleme kuruluyor, uygulama yeniden başlıyor…",
        "update_auto_done": "Güncellendi: v{v}",
        "about_title": "Hakkında",
        "about_desc": "OpenCode sohbetlerini izler; bir model hata verdiğinde sıradaki çalışan modeli boş oturumda doğrular ve aktif sohbete uygular. Windows uygulaması ve Android eşlik uygulaması aynı paneli kullanır.",
        "about_version": "Sürüm",
        "about_platform": "Platform",
        "about_platform_win": "Windows uygulaması",
        "about_platform_web": "Web tarayıcısı",
        "about_platform_android": "Android uygulaması",
        "update_pc_now": "PC'yi güncelle ve yeniden başlat",
        "update_phone_now": "Telefonu güncelle",
        "save": "Kaydet",
        "update_phone_current": "Telefon uygulaması",
        "update_phone_downloading": "APK indiriliyor… %{p}",
        "update_phone_downloaded": "APK indirildi; Android'in kendi kurulum penceresi açılıyor…",
        "update_phone_installing": "Android'in kendi kurulum penceresi ekranın altında açıldı: 'Güncelle' / 'Yükle' düğmesine basın. Kurulum bitince uygulama yeniden açılır.",
        "update_phone_permission": "Android izin ekranı açıldı: 'Bu kaynaktan izin ver' seçeneğini açıp geri dönün; kurulum penceresi otomatik açılacak.",
        "update_phone_guide": "Telefonda güncelleme: ekranın altında Android'in kendi kurulum penceresi açılır; o penceredeki 'Güncelle' / 'Yükle' düğmesine basmanız yeterlidir.",
        "update_phone_err": "Telefon güncellemesi başlatılamadı: {err}",
        "update_both_hint": "PC ve telefon uygulaması ayrı ayrı güncellenebilir.",
        "update_phone_hint": "Telefon uygulaması için yeni sürüm hazır (v{latest}). Güncelle'ye bastığınızda Android'in kendi kurulum penceresi açılır; o pencerede 'Güncelle' / 'Yükle' düğmesine basın.",
        "update_pc_hint": "PC için yeni sürüm hazır (v{latest}); mevcut: v{current}.",
        "about_update_hint": "Güncelleme tek düğmeyle yapılır; telefondan hem PC hem telefon uygulaması güncellenebilir.",
        "about_update_btn": "Güncellemeyi kontrol et",
        "about_source": "GitHub",
        "api_title": "API ekle",
        "api_desc": "Base URL ve API anahtarını gir; model listesi sağlayıcıdan otomatik çekilir. Kaydettiğinde panel OpenCode'ta bir sohbet açar, API'yi o sohbet üzerinden ekler ve test eder. İş bitince sohbet silinir.",
        "api_base_url": "Base URL",
        "api_base_ph": "https://api.ornek.com/v1",
        "api_key": "API anahtarı",
        "api_key_ph": "sk-...",
        "api_fetch": "Modelleri getir",
        "api_fetching": "Modeller getiriliyor…",
        "api_fetched": "{n} model bulundu · sağlayıcı tahmini: {p}",
        "api_models": "Model",
        "api_models_hint": "Listeden seç; listede yoksa alttaki alana elle yazabilirsin.",
        "api_manual": "Modeli elle yaz",
        "api_manual_ph": "ornek-model-adi",
        "api_provider": "Sağlayıcı kimliği",
        "api_provider_name": "Sağlayıcı adı",
        "api_provider_hint": "URL'den tahmin edildi; istersen değiştir.",
        "api_save": "Kaydet",
        "api_list_title": "Eklenen API'ler",
        "api_list_empty": "Henüz API eklenmedi.",
        "api_test": "Test et",
        "api_del": "Sil",
        "api_err_base": "Base URL ve bir model gerekli.",
        "api_probe_err": "Modeller alınamadı: {err}",
        "api_phase_chat": "Sohbet açılıyor…",
        "api_phase_adding": "API ekleniyor…",
        "api_phase_testing": "Test ediliyor…",
        "api_phase_diagnosing": "Hata inceleniyor…",
        "api_phase_done": "Tamam",
        "api_phase_error": "Hata",
        "api_confirm_del": "“{p}” silinsin mi?",
        "api_busy": "Başka bir API işlemi sürüyor; bitmesini bekle.",
        "api_working_note": "İşlemler OpenCode sohbeti üzerinden yapılır; panel ayar dosyasına doğrudan yazmaz.",
        "api_test_hint": "Test için model adı:",
        "update_mobile_hint": "Yeni sürüm hazır (v{latest}). APK'yı indirip kurun; kurulum bitince telefon uygulaması güncellenir.",
        "stale_title": "Panel başka bir sekmede açık",
        "stale_desc": "Bu eski sekme devre dışı bırakıldı. Tarayıcı izin verirse otomatik kapanır; kapanmazsa aşağıdaki düğmeyle kapatabilirsiniz.",
        "stale_close": "Sekmeyi kapat",
        "stale_reload": "Yeniden yükle",
        "order_saved": "Sıralama kaydedildi",
        "order_default": "Varsayılan sıralama yüklendi",
        "auto_sort": "Otomatik sırala",
        "auto_sorting": "Sıralanıyor...",
        "auto_sort_done": "Sıralama güncellendi",
        "auto_sort_desc": "Yerleşik puanlara göre sıralar; 📌 sabitlenenler yerinde kalır.",
        "pin_toggle": "Sabitle / sabitlemeyi kaldır",
        "pin_do": "Bu modeli bu sıraya sabitle",
        "pin_unpin": "Sabitlemeyi kaldır",
        "pinned": "Sabitlendi",
        "score_source": "Puan kaynağı (isteğe bağlı JSON URL)",
        "score_source_ph": "https://.../scores.json",
        "score_source_hint": "Boş bırakılırsa yerleşik puanlar kullanılır. JSON formatı: {\"model-id\": 95} veya [{\"id\":\"model-id\",\"score\":95}].",
        "auto_sort_daily": "Günlük otomatik sırala",
        "source_saved": "Kaynak ayarı kaydedildi",
        "score_note": "Puanlar kodlama/vibecoding odaklı tahmini kalite puanıdır (HumanEval, MMLU, GSM8K ve LM Arena eğilimleri).",
        "note_manual": "Manuel model testi",
        "note_ready": "Hazır model seçiliyor...",
        "note_wrap": "Liste bitti, günlük işaretler sıfırlanıp baştan deneniyor...",
        "note_direct": "doğrudan uygulanıyor...",
        "note_dayreset": "Yeni gün: model limitleri sıfırlandı, tüm modeller limitli kabul ediliyor.",
        "note_stopped": "İzleme durduruldu. Yeniden başlatana kadar otomatik çalışmaz.",
        "note_resumed": "İzleme yeniden başlatıldı.",
        "active_winner": "Aktif",
    },
    "en": {
        "title": "OpenCode Model Dashboard",
        "brand": "OpenCode",
        "brand_sub": "Failover",
        "nav_group_ops": "Operations",
        "nav_group_sys": "System",
        "nav_models": "Models",
        "nav_order": "Priority Order",
        "nav_chats": "Watched Chats",
        "nav_history": "History & Quota",
        "nav_api": "Add API",
        "nav_about": "About",
        "collapse_sidebar": "Collapse sidebar",
        "open_menu": "Open menu",
        "h1": "Model Failover Control",
        "desc": "Watches every active chat. On model failure, verifies the next working model in an empty session and switches automatically.",
        "watch_off": "Pause watching",
        "watch_on": "Start watching",
        "watch_label": "Auto-watch",
        "next_model": "Try next model",
        "stop": "Stop",
        "watch_active_badge": "Watching active",
        "watch_off_badge": "Watching paused",
        "open_chat": "Active chat model",
        "last_check": "Last check",
        "next_test": "next test in {n}s",
        "no_api_before_error": "No API requests are sent until an error is detected.",
        "idle_note": "Idle — watching",
        "last_op": "Last run:",
        "f_all": "All",
        "f_ok": "Working",
        "f_quota": "Quota full",
        "f_other": "Other error",
        "f_untested": "Untested",
        "f_free": "Free only",
        "f_media": "Media capable",
        "search_placeholder": "Search models, providers, or chats...",
        "filter_empty": "No models match the active filters.",
        "filter_reset": "Reset filters",
        "kpi_working": "Working models",
        "kpi_quota": "Quota full",
        "kpi_chats": "Watched chats",
        "kpi_last_switch": "Last switch",
        "no_switch": "None yet",
        "tab_chats": "Chats",
        "tab_models": "Models",
        "tab_history": "History",
        "close": "Close",
        "theme_light": "Light",
        "theme_dark": "Dark",
        "phone_open": "Open on phone",
        "phone_title": "Open on phone",
        "phone_hint": "Scan the QR code with your phone or enter the address in your browser. Use 'Add to Home screen' to open it like an app.",
        "phone_tailscale": "Remote via Tailscale",
        "phone_tunnel": "Connect from the internet (OpenTunnel, no setup)",
        "phone_tunnel_connecting": "Connecting internet tunnel…",
        "copy": "Copy address",
        "copied": "Copied",
        "timeline_empty": "No automatic switches recorded yet. Failover events will appear here when triggered.",
        "quota_empty": "No past quota errors recorded in the local database.",
        "order_title": "Priority Order",
        "order_badge": "Drag & drop",
        "order_desc": "Ordered by model only. On error, failover tries models sequentially starting from #1.",
        "col_rank": "Rank",
        "col_model": "Model",
        "col_provider": "Provider",
        "col_score": "Quality Score",
        "col_cost": "Cost",
        "col_result": "Test Status",
        "col_action": "Action",
        "save_order": "Save order",
        "reset_order": "Reset default",
        "move_up": "Move up",
        "move_down": "Move down",
        "no_model": "No models available. Check that the OpenCode desktop app is running.",
        "backup": "+{n} backup",
        "sessions_title": "Watched Chats",
        "sessions_badge": "{n} chats",
        "col_chat": "Chat",
        "col_active_model": "Active model",
        "col_last_activity": "Last activity",
        "no_chat": "No active chats found. Open a chat in OpenCode to monitor it here.",
        "untitled": "(untitled)",
        "open_badge": "OPEN",
        "try_btn": "Test",
        "testing_btn": "Testing...",
        "testing_toast": "Testing {name}. Results will update here in a few seconds.",
        "free": "Free",
        "paid": "Paid",
        "untested_badge": "Untested",
        "models_n": "{n} models",
        "hist_title": "Automatic switch history",
        "quota_hist": "Past quota errors (local log)",
        "api_fail": "Cannot reach the OpenCode server. Make sure the desktop app is running, then reload.",
        "api_retry": "Retry",
        "footer": "OpenCode Dashboard · {models} models · {providers} providers · {ok} working · {quota} quota full · {chats} chats",
        "telegram": "Telegram channel",
        "update_check": "Check for updates",
        "update_menu": "Update",
        "update_checking": "Checking for updates...",
        "update_latest": "You're up to date: v{v}",
        "update_available": "Update available: v{latest} (current: v{current})",
        "update_error": "Update check failed: {err}",
        "update_title": "Software update",
        "update_current": "Current version",
        "update_latest_v": "Latest version",
        "update_now": "Update and restart in one click",
        "update_dl_exe": "Download EXE",
        "update_dl_apk": "Download APK",
        "update_downloading": "Downloading... {p}%",
        "update_installing": "Installing, the app is restarting...",
        "update_available_hint": "A new version is ready (v{latest}). It will be downloaded, installed and the app restarted in one click.",
        "update_web_hint": "Auto-install isn't available from the browser. Download the file below and replace the old one.",
        "update_failed": "Update failed: {err}",
        "update_err_no_asset": "No downloadable update file was found.",
        "update_err_not_exe": "Auto-update isn't available from this build; download the file manually.",
        "update_err_already_running": "An update is already running.",
        "update_ok_toast": "Update started; the app will restart once the download finishes.",
        "update_auto_label": "Auto-update",
        "update_auto_hint": "New versions download and install in the background; the app restarts itself.",
        "update_auto_on": "Auto-update is on.",
        "update_auto_off": "Auto-update is off.",
        "update_auto_downloading": "Auto-update: downloading v{latest}…",
        "update_auto_installing": "Installing the update, the app is restarting…",
        "update_auto_done": "Updated: v{v}",
        "about_title": "About",
        "about_desc": "Watches your OpenCode chats; when a model fails it verifies the next working model in an empty session and applies it to the active chat. The Windows app and the Android companion share this same panel.",
        "about_version": "Version",
        "about_platform": "Platform",
        "about_platform_win": "Windows app",
        "about_platform_web": "Web browser",
        "about_platform_android": "Android app",
        "update_pc_now": "Update PC and restart",
        "update_phone_now": "Update phone",
        "save": "Save",
        "update_phone_current": "Phone app",
        "update_phone_downloading": "Downloading APK… {p}%",
        "update_phone_downloaded": "APK downloaded; Android's own installer window is opening…",
        "update_phone_installing": "Android's own installer window opened at the bottom: tap 'Update' / 'Install'. The app reopens when installation finishes.",
        "update_phone_permission": "Android's permission screen opened: enable 'Allow from this source' and come back; the installer window will open automatically.",
        "update_phone_guide": "Phone update: Android's own installer window appears at the bottom of the screen; just tap 'Update' / 'Install' there.",
        "update_phone_err": "Could not start the phone update: {err}",
        "update_both_hint": "The PC and phone apps can be updated separately.",
        "update_phone_hint": "A new phone app version is ready (v{latest}). When you tap Update, Android's own installer window opens; tap 'Update' / 'Install' there.",
        "update_pc_hint": "A new PC version is ready (v{latest}); current: v{current}.",
        "about_update_hint": "Updates use a single button; from the phone you can update both the PC and the phone app.",
        "about_update_btn": "Check for updates",
        "about_source": "GitHub",
        "api_title": "Add API",
        "api_desc": "Enter the base URL and API key; the model list is fetched from the provider. When you save, the panel opens a chat in OpenCode, adds the API through that chat and tests it. The chat is deleted when the job finishes.",
        "api_base_url": "Base URL",
        "api_base_ph": "https://api.example.com/v1",
        "api_key": "API key",
        "api_key_ph": "sk-...",
        "api_fetch": "Fetch models",
        "api_fetching": "Fetching models…",
        "api_fetched": "{n} models found · guessed provider: {p}",
        "api_models": "Model",
        "api_models_hint": "Pick from the list; if it is missing, type it in the field below.",
        "api_manual": "Type model manually",
        "api_manual_ph": "example-model-name",
        "api_provider": "Provider id",
        "api_provider_name": "Provider name",
        "api_provider_hint": "Guessed from the URL; change it if you want.",
        "api_save": "Save",
        "api_list_title": "Added APIs",
        "api_list_empty": "No API added yet.",
        "api_test": "Test",
        "api_del": "Delete",
        "api_err_base": "Base URL and a model are required.",
        "api_probe_err": "Could not fetch models: {err}",
        "api_phase_chat": "Opening chat…",
        "api_phase_adding": "Adding API…",
        "api_phase_testing": "Testing…",
        "api_phase_diagnosing": "Diagnosing the error…",
        "api_phase_done": "Done",
        "api_phase_error": "Error",
        "api_confirm_del": "Delete “{p}”?",
        "api_busy": "Another API job is running; please wait.",
        "api_working_note": "Jobs run through an OpenCode chat; the panel never writes the config file directly.",
        "api_test_hint": "Model to test:",
        "update_mobile_hint": "A new version is ready (v{latest}). Download and install the APK; the phone app updates once installation finishes.",
        "stale_title": "Dashboard is open in another tab",
        "stale_desc": "This older tab is no longer active. It will close automatically if allowed, or you can close it below.",
        "stale_close": "Close tab",
        "stale_reload": "Reload",
        "order_saved": "Order saved",
        "order_default": "Default order restored",
        "auto_sort": "Auto sort",
        "auto_sorting": "Sorting...",
        "auto_sort_done": "Order updated",
        "auto_sort_desc": "Sorts by built-in scores; 📌 pinned models stay in place.",
        "pin_toggle": "Pin / unpin",
        "pin_do": "Pin this model to this position",
        "pin_unpin": "Unpin",
        "pinned": "Pinned",
        "score_source": "Score source (optional JSON URL)",
        "score_source_ph": "https://.../scores.json",
        "score_source_hint": "Leave empty to use built-in scores. JSON format: {\"model-id\": 95} or [{\"id\":\"model-id\",\"score\":95}].",
        "auto_sort_daily": "Auto-sort daily",
        "source_saved": "Source setting saved",
        "score_note": "Scores are estimated coding/vibecoding quality (HumanEval, MMLU, GSM8K and LM Arena trends).",
        "note_manual": "Manual model test",
        "note_ready": "Selecting a ready model...",
        "note_wrap": "List exhausted, daily marks reset and retrying from the top...",
        "note_direct": "applying directly...",
        "note_dayreset": "New day: model limits reset, all models treated as having quota.",
        "note_stopped": "Monitoring stopped. It will not run automatically until restarted.",
        "note_resumed": "Monitoring restarted.",
        "active_winner": "Active",
    },
}

_EMOJI_PREFIX_RE = re.compile(r'^[\U0001F300-\U0001FAFF\u2600-\u27BF\u23E9-\u23FA\uFE0F\s]+')


def clean_label(text):
    """Eski state dosyalarindan kalan baslangic emojilerini temizler."""
    return _EMOJI_PREFIX_RE.sub("", str(text or "")).strip()


THEME_INIT_JS = """<script>(function(){try{var t=localStorage.getItem('ocd_theme');if(t!=='light'&&t!=='dark'){t=(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches)?'dark':'light';}document.documentElement.setAttribute('data-bs-theme',t);}catch(e){}})();</script>"""

CSS = """
<style>
html{-webkit-tap-highlight-color:transparent}
button,.oc-nav-btn,.oc-collapse-btn,.oc-fbtn,.oc-seg button{touch-action:manipulation}
:root,[data-bs-theme="light"]{
  margin-left:0;margin-right:0;
  --tblr-primary:#ea580c;--tblr-primary-rgb:234,88,12;--tblr-primary-darken:#c2410c;--tblr-primary-lt:#fff7ed;
  --tblr-link-color:#ea580c;--tblr-link-hover-color:#c2410c;
  --tblr-body-bg:#f6f5f2;--tblr-bg-surface:#ffffff;--tblr-bg-surface-secondary:#faf9f7;--tblr-bg-surface-tertiary:#f1efe9;
  --tblr-border-color:#e5e2db;--tblr-border-color-translucent:rgba(28,25,23,.10);
  --tblr-body-color:#1c1917;--tblr-secondary-color:#57534e;--tblr-muted:#78716c;
  --tblr-font-sans-serif:'IBM Plex Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
  --tblr-font-monospace:'IBM Plex Mono',ui-monospace,SFMono-Regular,Consolas,monospace;
  --tblr-border-radius:6px;--tblr-border-radius-sm:4px;--tblr-border-radius-lg:8px;
  --oc-sidebar-w:248px;--oc-sidebar-collapsed-w:68px;
  --oc-accent:#ea580c;--oc-accent-soft:#fff7ed;--oc-accent-border:#fdba74;--oc-accent-ink:#9a3412;
}
[data-bs-theme="dark"]{
  --tblr-primary:#f97316;--tblr-primary-rgb:249,115,22;--tblr-primary-darken:#ea580c;--tblr-primary-lt:rgba(249,115,22,.14);
  --tblr-body-bg:#111113;--tblr-bg-surface:#18181b;--tblr-bg-surface-secondary:#202024;--tblr-bg-surface-tertiary:#27272c;
  --tblr-border-color:#2c2c32;--tblr-border-color-translucent:rgba(255,255,255,.09);
  --tblr-body-color:#f4f4f5;--tblr-secondary-color:#a1a1aa;--tblr-muted:#8b8b94;
  --oc-accent:#f97316;--oc-accent-soft:rgba(249,115,22,.14);--oc-accent-border:rgba(249,115,22,.4);--oc-accent-ink:#fdba74;
}
body{font-family:var(--tblr-font-sans-serif);background:var(--tblr-body-bg);color:var(--tblr-body-color);margin:0}
code,.font-mono{font-family:var(--tblr-font-monospace)!important}
button:focus-visible,a:focus-visible,input:focus-visible{outline:2px solid var(--oc-accent)!important;outline-offset:2px}
.oc-shell{display:flex;min-height:100vh}
.oc-sidebar{width:var(--oc-sidebar-w);flex:none;background:var(--tblr-bg-surface);border-right:1px solid var(--tblr-border-color);display:flex;flex-direction:column;position:sticky;top:0;height:100vh;z-index:50;transition:width .16s ease}
.oc-shell.collapsed .oc-sidebar{width:var(--oc-sidebar-collapsed-w)}
.oc-brand-row{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:14px 14px;border-bottom:1px solid var(--tblr-border-color);min-height:58px}
.oc-brand{display:flex;align-items:center;gap:10px;min-width:0;text-decoration:none;color:var(--tblr-body-color)}
.oc-brand-mark{width:30px;height:30px;border-radius:6px;background:var(--oc-accent);color:#fff;display:inline-flex;align-items:center;justify-content:center;font-weight:700;font-size:13px;letter-spacing:-.02em;flex:none}
.oc-brand-text{display:flex;flex-direction:column;line-height:1.15;min-width:0}
.oc-brand-name{font-weight:700;font-size:14px;letter-spacing:-.01em}
.oc-brand-sub{font-size:11px;color:var(--tblr-muted)}
.oc-collapse-btn{width:28px;height:28px;border:1px solid var(--tblr-border-color);background:transparent;color:var(--tblr-secondary-color);border-radius:5px;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;flex:none;padding:0}
.oc-collapse-btn:hover{background:var(--tblr-bg-surface-tertiary);color:var(--tblr-body-color)}
.oc-shell.collapsed .oc-brand-text,.oc-shell.collapsed .oc-nav-label,.oc-shell.collapsed .oc-nav-group-title,.oc-shell.collapsed .oc-nav-count,.oc-shell.collapsed .oc-side-foot-full{display:none}
.oc-shell.collapsed .oc-brand-row{justify-content:center;padding:14px 8px}
.oc-shell.collapsed .oc-collapse-btn{position:absolute;right:-13px;top:15px;background:var(--tblr-bg-surface);z-index:2}
.oc-nav{flex:1;overflow-y:auto;padding:12px 10px}
.oc-nav-group-title{font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.06em;color:var(--tblr-muted);padding:8px 10px 4px}
.oc-nav-btn{width:100%;display:flex;align-items:center;gap:10px;padding:8px 10px;margin-bottom:2px;border:none;border-radius:6px;background:transparent;color:var(--tblr-secondary-color);font-size:13.5px;font-weight:500;cursor:pointer;text-align:left;position:relative;min-height:38px;transition:background .12s,color .12s}
.oc-nav-btn:hover{background:var(--tblr-bg-surface-tertiary);color:var(--tblr-body-color)}
.oc-nav-btn.active{background:var(--oc-accent-soft);color:var(--oc-accent-ink);font-weight:600}
.oc-nav-btn.active:before{content:"";position:absolute;left:0;top:7px;bottom:7px;width:3px;border-radius:0 3px 3px 0;background:var(--oc-accent)}
.oc-nav-count{margin-left:auto;font-size:11px;font-weight:600;font-variant-numeric:tabular-nums;padding:1px 6px;border-radius:4px;background:var(--tblr-bg-surface-tertiary);color:var(--tblr-secondary-color)}
.oc-nav-btn.active .oc-nav-count{background:rgba(234,88,12,.14);color:var(--oc-accent-ink)}
.oc-shell.collapsed .oc-nav-btn{justify-content:center;padding:8px}
.oc-side-foot{border-top:1px solid var(--tblr-border-color);padding:12px 12px;display:flex;flex-direction:column;gap:10px;background:var(--tblr-bg-surface-secondary)}
.oc-shell.collapsed .oc-side-foot{align-items:center;padding:10px 6px}
.oc-watch-row{display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:12.5px;font-weight:600}
.oc-util-row{display:flex;align-items:center;justify-content:space-between;gap:6px}
.oc-seg{display:inline-flex;background:var(--tblr-bg-surface-tertiary);border:1px solid var(--tblr-border-color);border-radius:6px;padding:2px;gap:2px}
.oc-seg a,.oc-seg button{border:none;background:transparent;color:var(--tblr-secondary-color);font-size:11.5px;font-weight:600;padding:4px 8px;border-radius:4px;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:4px;min-height:26px}
.oc-seg a.on,.oc-seg button.on{background:var(--tblr-bg-surface);color:var(--tblr-body-color);box-shadow:0 1px 2px rgba(0,0,0,.07)}
.oc-main{flex:1;min-width:0;display:flex;flex-direction:column}
.oc-mobile-bar{display:none;align-items:center;justify-content:space-between;gap:10px;padding:10px 14px;background:var(--tblr-bg-surface);border-bottom:1px solid var(--tblr-border-color);position:sticky;top:0;z-index:45}
.oc-backdrop{display:none;position:fixed;inset:0;background:rgba(28,25,23,.45);z-index:40}
.oc-backdrop.show{display:block}
.oc-header{background:var(--tblr-bg-surface);border-bottom:1px solid var(--tblr-border-color);padding:18px 28px 0}
.oc-header-top{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;flex-wrap:wrap;padding-bottom:16px}
.oc-header h1{margin:0;font-size:21px;font-weight:700;letter-spacing:-.02em}
.oc-header-sub{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-top:6px;font-size:13px;color:var(--tblr-secondary-color)}
.oc-datagrid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--tblr-border-color);margin:0 -28px;background:var(--tblr-bg-surface-secondary)}
.oc-dg-item{padding:12px 28px;border-right:1px solid var(--tblr-border-color)}
.oc-dg-item:last-child{border-right:none}
.oc-dg-title{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;color:var(--tblr-muted)}
.oc-dg-val{font-size:18px;font-weight:700;font-variant-numeric:tabular-nums;margin-top:2px;color:var(--tblr-body-color)}
.oc-dg-val.sm{font-size:13.5px;font-weight:600;padding-top:3px}
.oc-dg-val .denom{font-size:13px;font-weight:500;color:var(--tblr-muted)}
.oc-progress-bar-wrap{height:3px;background:transparent;width:100%;overflow:hidden}
.oc-progress-fill{height:100%;width:0%;background:var(--oc-accent);transition:width .25s ease}
.oc-body{padding:22px 28px 36px;max-width:1360px;width:100%}
.oc-view{display:none}.oc-view.active{display:block}
.btn-primary{--tblr-btn-bg:var(--oc-accent);--tblr-btn-border-color:var(--oc-accent);--tblr-btn-hover-bg:#c2410c;--tblr-btn-hover-border-color:#c2410c;font-weight:600}
.card{box-shadow:none!important;border:1px solid var(--tblr-border-color);background:var(--tblr-bg-surface)}
.card-header{background:transparent;border-bottom:1px solid var(--tblr-border-color);padding:12px 18px}
.card-title{font-size:14.5px;font-weight:700;margin:0}
.table thead th{background:var(--tblr-bg-surface-secondary);font-size:11px;font-weight:600;letter-spacing:.04em;color:var(--tblr-muted);border-bottom:1px solid var(--tblr-border-color)}
.table td{vertical-align:middle;font-size:13px;border-color:var(--tblr-border-color)}
.table-hover tbody tr:hover{background:var(--tblr-bg-surface-secondary)}
.oc-filter-bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:16px;padding:10px 14px;background:var(--tblr-bg-surface);border:1px solid var(--tblr-border-color);border-radius:var(--tblr-border-radius-lg)}
.oc-filter-pills{display:flex;align-items:center;gap:4px;flex-wrap:wrap}
.oc-fbtn{border:1px solid transparent;background:transparent;color:var(--tblr-secondary-color);padding:5px 10px;border-radius:5px;font-size:12.5px;font-weight:600;cursor:pointer;min-height:30px}
.oc-fbtn:hover{background:var(--tblr-bg-surface-tertiary);color:var(--tblr-body-color)}
.oc-fbtn.on{background:var(--oc-accent-soft);color:var(--oc-accent-ink);border-color:var(--oc-accent-border)}
.oc-fsep{width:1px;height:18px;background:var(--tblr-border-color);margin:0 4px}
.oc-search-box{min-width:230px;max-width:300px;flex:1}
.oc-score-cell{display:flex;align-items:center;gap:8px;min-width:104px}
.oc-score-num{font-weight:700;font-variant-numeric:tabular-nums;min-width:26px;font-size:13px}
.oc-score-bar{flex:1;height:5px;background:var(--tblr-bg-surface-tertiary);border-radius:3px;overflow:hidden}
.oc-score-bar > span{display:block;height:100%;border-radius:3px}
.oc-status{display:inline-flex;align-items:center;gap:6px;padding:3px 8px;border-radius:4px;font-size:12px;font-weight:600;border:1px solid;white-space:nowrap}
.oc-status .sdot{width:6px;height:6px;border-radius:50%;flex:none}
.oc-status.ok{background:#f0fdf4;color:#15803d;border-color:#bbf7d0}.oc-status.ok .sdot{background:#16a34a}
.oc-status.warn{background:#fffbeb;color:#b45309;border-color:#fde68a}.oc-status.warn .sdot{background:#d97706}
.oc-status.bad{background:#fef2f2;color:#b91c1c;border-color:#fecaca}.oc-status.bad .sdot{background:#dc2626}
.oc-status.info{background:var(--tblr-bg-surface-tertiary);color:var(--tblr-secondary-color);border-color:var(--tblr-border-color)}.oc-status.info .sdot{background:var(--tblr-muted)}
[data-bs-theme="dark"] .oc-status.ok{background:#0d2618;color:#4ade80;border-color:#166534}
[data-bs-theme="dark"] .oc-status.warn{background:#291d0b;color:#fbbf24;border-color:#854d0e}
[data-bs-theme="dark"] .oc-status.bad{background:#2c1113;color:#f87171;border-color:#7f1d1d}
.drag-item{display:flex;align-items:center;gap:12px;padding:10px 16px;border-bottom:1px solid var(--tblr-border-color);background:var(--tblr-bg-surface);cursor:grab;transition:background .12s,opacity .12s}
.drag-item:last-child{border-bottom:none}
.drag-item:hover{background:var(--tblr-bg-surface-secondary)}
.drag-item.dragging{opacity:.45}
.drag-item.drag-over{background:var(--oc-accent-soft);box-shadow:inset 0 2px 0 var(--oc-accent)}
.drag-handle{color:var(--tblr-muted);cursor:grab;touch-action:none;display:inline-flex}
.prio-num{width:26px;height:26px;border-radius:5px;font-size:12px;font-weight:700;font-variant-numeric:tabular-nums;display:inline-flex;align-items:center;justify-content:center;flex:none;background:var(--tblr-bg-surface-tertiary);color:var(--tblr-secondary-color);border:1px solid var(--tblr-border-color)}
.drag-item:first-child .prio-num{background:var(--oc-accent);color:#fff;border-color:var(--oc-accent)}
.reorder-btns{display:flex;gap:4px;flex:none}
.reorder-btn{width:30px;height:30px;border:1px solid var(--tblr-border-color);background:var(--tblr-bg-surface);color:var(--tblr-secondary-color);border-radius:5px;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;padding:0}
.reorder-btn:hover:not(:disabled){background:var(--oc-accent-soft);border-color:var(--oc-accent-border);color:var(--oc-accent-ink)}
.reorder-btn:disabled{opacity:.3;cursor:default}
.pin-btn{font-size:14px;line-height:1;opacity:.45;filter:grayscale(1);width:30px;height:30px}
.pin-btn:hover{opacity:1;filter:none}
.pin-btn.active,.pin-btn[aria-pressed="true"]{opacity:1;filter:none;border-color:#fed7aa;background:#fff7ed}
.drag-item.is-pinned{background:linear-gradient(90deg, rgba(255,247,237,.85), transparent 45%)}
.oc-modal{display:none;position:fixed;inset:0;z-index:1060;background:rgba(28,25,23,.55);align-items:center;justify-content:center;padding:18px}
.oc-modal.show{display:flex}
.oc-modal-box{background:var(--tblr-bg-surface);border:1px solid var(--tblr-border-color);border-radius:8px;padding:22px;max-width:360px;width:100%;text-align:center;box-shadow:0 16px 40px rgba(0,0,0,.18)}
.oc-modal-box img{width:200px;height:200px;background:#fff;border:1px solid var(--tblr-border-color);border-radius:6px;padding:8px}
.oc-modal-box code{display:block;background:var(--tblr-bg-surface-secondary);border:1px solid var(--tblr-border-color);border-radius:6px;padding:8px;margin:12px 0;font-size:12px;word-break:break-all}
.oc-update-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:7px 0;border-bottom:1px solid var(--tblr-border-color);font-size:13px}
.oc-update-row:last-of-type{border-bottom:0}
.oc-update-row b{font-family:var(--oc-mono,monospace);font-weight:600}
.oc-stale-wrap{min-height:100vh;display:flex;align-items:center;justify-content:center;padding:24px;background:var(--tblr-body-bg);color:var(--tblr-body-color)}
.oc-stale-box{width:100%;max-width:430px;background:var(--tblr-bg-surface);border:1px solid var(--tblr-border-color);border-radius:10px;padding:30px 26px;text-align:center;box-shadow:0 18px 44px rgba(0,0,0,.16)}
.oc-stale-icon{width:46px;height:46px;margin:0 auto 14px;border-radius:50%;display:flex;align-items:center;justify-content:center;background:var(--oc-accent-soft);color:var(--oc-accent);border:1px solid var(--oc-accent-border)}
.oc-stale-box h2{margin:0 0 8px;font-size:19px;font-weight:700;letter-spacing:-.01em}
.oc-stale-box p{margin:0 auto 22px;max-width:330px;font-size:13.5px;line-height:1.6;color:var(--tblr-secondary-color)}
.oc-stale-actions{display:flex;align-items:center;justify-content:center;gap:10px;flex-wrap:wrap}
.oc-stale-btn{display:inline-flex;align-items:center;justify-content:center;min-height:38px;padding:0 18px;border:1px solid var(--oc-accent);border-radius:6px;background:var(--oc-accent);color:#fff;font:inherit;font-size:13.5px;font-weight:600;cursor:pointer;transition:background .12s,border-color .12s}
.oc-stale-btn:hover{background:var(--tblr-primary-darken);border-color:var(--tblr-primary-darken)}
.oc-stale-btn.ghost{background:transparent;border-color:var(--tblr-border-color);color:var(--tblr-body-color)}
.oc-stale-btn.ghost:hover{background:var(--tblr-bg-surface-tertiary);border-color:var(--tblr-border-color)}
#toast{position:fixed;right:20px;bottom:20px;z-index:1080;max-width:min(380px,calc(100vw - 32px));background:#1c1917;color:#fafaf9;border-radius:7px;padding:12px 40px 12px 14px;font-size:13px;box-shadow:0 14px 34px rgba(0,0,0,.22);transform:translateY(16px);opacity:0;pointer-events:none;transition:transform .2s ease,opacity .2s ease}
[data-bs-theme="dark"] #toast{background:#f4f4f5;color:#18181b}
#toast.show{transform:translateY(0);opacity:1;pointer-events:auto}
#toast button{position:absolute;right:8px;top:50%;transform:translateY(-50%);background:none;border:none;color:inherit;opacity:.75;cursor:pointer;padding:6px;line-height:1}
.oc-footer{margin-top:auto;padding:14px 28px;border-top:1px solid var(--tblr-border-color);display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:12px;color:var(--tblr-muted);background:var(--tblr-bg-surface)}
@media(max-width:991.98px){
  .oc-mobile-bar{display:flex}
  .oc-sidebar{position:fixed;left:0;top:0;bottom:0;transform:translateX(-100%);transition:transform .18s ease;width:264px!important}
  .oc-sidebar.open{transform:translateX(0)}
  .oc-collapse-btn{display:none}
  .oc-header{padding:14px 16px 0}
  .oc-datagrid{grid-template-columns:repeat(2,minmax(0,1fr));margin:0 -16px}
  .oc-dg-item{padding:10px 16px;border-bottom:1px solid var(--tblr-border-color)}
  .oc-dg-item:nth-child(2n){border-right:none}.oc-dg-item:nth-last-child(-n+2){border-bottom:none}
  .oc-body{padding:16px 16px 28px}.oc-footer{padding:12px 16px}.oc-search-box{max-width:none;min-width:100%}
}
</style>
"""

JS = """
let filter='all';
const TAB_ID=(()=>{try{let v=sessionStorage.getItem('ocd_tab');if(!v){v=(crypto.randomUUID?crypto.randomUUID():String(Date.now())+'-'+Math.random().toString(36).slice(2));sessionStorage.setItem('ocd_tab',v);}return v;}catch(e){return String(Date.now())+'-'+Math.random();}})();
let stale=false, _phoneTrigger=null, _drawerTrigger=null;
function setLang(l){try{localStorage.setItem('ocd_lang',l);}catch(e){}document.documentElement.lang=l;}
(function applyLang(){
  let saved=null;
  try{saved=localStorage.getItem('ocd_lang');}catch(e){}
  if(location.search.indexOf('lang=')!==-1){try{localStorage.setItem('ocd_lang',LANG);}catch(e){}document.documentElement.lang=LANG;}
  else if(saved&&saved!==LANG&&(saved==='tr'||saved==='en')){location.replace('?lang='+saved);}
  else{document.documentElement.lang=LANG;}
})();
function _systemTheme(){try{return (window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches)?'dark':'light';}catch(e){return 'light';}}
function _savedTheme(){try{var t=localStorage.getItem('ocd_theme');return (t==='light'||t==='dark')?t:null;}catch(e){return null;}}
function _applyThemeAttr(th){
  document.documentElement.setAttribute('data-bs-theme',th);
  document.querySelectorAll('[data-theme-btn]').forEach(b=>b.classList.toggle('on',b.dataset.themeBtn===th));
}
function setTheme(th,persist){
  if(th!=='light'&&th!=='dark')return;
  if(persist!==false){try{localStorage.setItem('ocd_theme',th);}catch(e){}}
  _applyThemeAttr(th);
}
(function applyTheme(){
  _applyThemeAttr(_savedTheme()||_systemTheme());
  // Kullanici manuel secim yapmadiysa sistem temasini canli takip et.
  try{
    var mq=window.matchMedia('(prefers-color-scheme: dark)');
    var onChange=function(){if(!_savedTheme())_applyThemeAttr(_systemTheme());};
    if(mq.addEventListener)mq.addEventListener('change',onChange);
    else if(mq.addListener)mq.addListener(onChange);
  }catch(e){}
})();
// EXE: her tıklamayı Python'a bildir; 15 sn tıklama olmazsa pencere kapla moduna gecer.
(function initIdlePing(){
  if(window.__ocdIdleBound)return;
  var tries=0;
  function bind(){
    if(window.pywebview&&window.pywebview.api&&window.pywebview.api.activity){
      window.__ocdIdleBound=true;
      function ping(){try{window.pywebview.api.activity();}catch(e){}}
      document.addEventListener('click',ping,true);
      ping();
    }else if(++tries<40){setTimeout(bind,250);}
  }
  bind();
})();
function setView(name){
  document.querySelectorAll('.oc-view').forEach(v=>v.classList.toggle('active',v.dataset.view===name));
  document.querySelectorAll('[data-nav]').forEach(b=>{
    const on=b.dataset.nav===name;b.classList.toggle('active',on);
    if(on)b.setAttribute('aria-current','page'); else b.removeAttribute('aria-current');
  });
  try{sessionStorage.setItem('ocd_view',name);}catch(e){}
  if(name==='api'&&typeof apiRefresh==='function')apiRefresh();
  closeDrawer();
}
function toggleSidebar(){
  const sh=document.getElementById('ocShell'),btn=document.getElementById('collapseBtn');if(!sh)return;
  const col=sh.classList.toggle('collapsed');if(btn)btn.setAttribute('aria-expanded',String(!col));
  try{localStorage.setItem('ocd_collapsed',col?'1':'0');}catch(e){}
}
function openDrawer(trigger){_drawerTrigger=trigger||document.activeElement;document.getElementById('ocSidebar')?.classList.add('open');document.getElementById('ocBackdrop')?.classList.add('show');}
function closeDrawer(){
  const sb=document.getElementById('ocSidebar'),wasOpen=sb&&sb.classList.contains('open');
  sb?.classList.remove('open');document.getElementById('ocBackdrop')?.classList.remove('show');
  if(wasOpen&&_drawerTrigger&&_drawerTrigger.focus)_drawerTrigger.focus();
}
function showToast(text,sticky){
  const el=document.getElementById('toast'),txt=document.getElementById('toastText');if(!el||!text)return;
  if(txt)txt.textContent=text; else el.textContent=text;
  el.classList.add('show');clearTimeout(window._toastTimer);
  window._toastTimer=setTimeout(()=>el.classList.remove('show'),sticky?120000:7000);
}
(function restoreToast(){let text='';try{text=sessionStorage.getItem('ocd_toast')||'';sessionStorage.removeItem('ocd_toast');}catch(e){}if(text)setTimeout(()=>showToast(text),400);})();
function openPhone(trigger){_phoneTrigger=trigger||document.activeElement;const m=document.getElementById('phoneModal');if(m){m.classList.add('show');const b=m.querySelector('button');if(b)b.focus();loadTunnelInfo();}}
function loadTunnelInfo(){
  const box=document.getElementById('phoneTunnelBox'),st=document.getElementById('phoneTunnelState'),img=document.getElementById('phoneTunnelQr'),code=document.getElementById('phoneTunnelUrl');
  if(!box)return;
  if(!st.dataset.done)st.textContent=T.phone_tunnel_connecting;
  fetch('/api/tunnel').then(r=>r.json()).then(d=>{
    if(d&&d.connected&&d.auth_url){
      st.textContent='';st.style.display='none';
      img.src='/qr.png?u=tunnel&t='+Date.now();img.style.display='';
      code.textContent=d.auth_url;code.style.display='';
      box.querySelector('.oc-tunnel-copy').style.display='';
      st.dataset.done='1';
    }else{
      st.style.display='';st.textContent=T.phone_tunnel_connecting;
      img.style.display='none';code.style.display='none';
      box.querySelector('.oc-tunnel-copy').style.display='none';
      if(!openPhone._t)openPhone._t=setTimeout(()=>{openPhone._t=null;if(document.getElementById('phoneModal')?.classList.contains('show'))loadTunnelInfo();},3000);
    }
  }).catch(()=>{});
}
function closePhone(){const m=document.getElementById('phoneModal');if(m)m.classList.remove('show');if(_phoneTrigger&&_phoneTrigger.focus)_phoneTrigger.focus();}
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'){
    if(document.getElementById('updateModal')?.classList.contains('show'))closeUpdate();
    if(document.getElementById('phoneModal')?.classList.contains('show'))closePhone();
    if(document.getElementById('ocSidebar')?.classList.contains('open'))closeDrawer();
  }
});
function copyPhoneUrl(btn){
  const id=btn.dataset.target||'phoneUrl';
  const u=document.getElementById(id)?.textContent||'';
  const done=()=>{const old=btn.textContent;btn.textContent=T.copied;setTimeout(()=>btn.textContent=old,1500);};
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(u).then(done).catch(()=>done()); else done();
}
function markStale(){
  if(stale)return; stale=true;try{window.open('','_self');window.close();}catch(e){}
  setTimeout(()=>{
    const icon='<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="4" width="13" height="10" rx="2"/><rect x="9" y="10" width="13" height="10" rx="2"/></svg>';
    document.body.innerHTML='<div class="oc-stale-wrap"><div class="oc-stale-box">'
      +'<div class="oc-stale-icon">'+icon+'</div>'
      +'<h2>'+T.stale_title+'</h2>'
      +'<p>'+T.stale_desc+'</p>'
      +'<div class="oc-stale-actions">'
      +'<button type="button" class="oc-stale-btn" onclick="window.close()">'+T.stale_close+'</button>'
      +'<button type="button" class="oc-stale-btn ghost" onclick="location.reload()">'+T.stale_reload+'</button>'
      +'</div></div></div>';
  },300);
  // Diger sekme kapanirsa bu sekme otomatik geri gelsin.
  (function recover(){
    if(!stale)return;
    fetch('/api/ping',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:TAB_ID})})
      .then(r=>r.json()).then(d=>{ if(d.active){ location.reload(); return; } setTimeout(recover,5000); })
      .catch(()=>setTimeout(recover,6000));
  })();
}
function ping(){if(document.hidden){setTimeout(ping,8000);return;}fetch('/api/ping',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:TAB_ID})}).then(r=>r.json()).then(d=>{if(!d.active){markStale();return;}setTimeout(ping,8000);}).catch(()=>setTimeout(ping,8000));}
let _updSeen='';
function handleUpdate(u){
  if(!u)return;
  var st=u.status||'';
  if(st==='downloading'&&_updSeen!=='downloading'){
    _updSeen='downloading';
    showToast(T.update_auto_downloading.replace('{latest}',u.latest||T.app_version||''));
  }else if(st==='installing'&&_updSeen!=='installing'){
    _updSeen='installing';
    showToast(T.update_auto_installing);
  }else if(u.just_updated&&_updSeen!=='done'){
    _updSeen='done';
    showToast(T.update_auto_done.replace('{v}',u.just_updated));
    fetch('/api/update-ack',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'}).catch(function(){});
  }
}
function poll(){
  if(stale)return;
  if(document.hidden){setTimeout(poll,3000);return;}
  fetch('/api/status?lang='+LANG).then(r=>r.json()).then(d=>{
    const t=document.getElementById('tstate'),b=document.getElementById('bar');
    const wb=document.getElementById('watchBadge'),wbtn=document.getElementById('watchBtn');
    if(wb&&typeof d.watch_enabled!=='undefined'){
      const on=!!d.watch_enabled;
      wb.className='oc-status '+(on?'ok':'info');
      wb.innerHTML='<span class="sdot"></span>'+(on?T.watch_active_badge:T.watch_off_badge);
      if(wbtn)wbtn.textContent=on?T.watch_off:T.watch_on;
    }
    handleUpdate(d.update||{});
    if(d.running){
      if(t){t.style.color='var(--oc-accent-ink)';t.style.fontWeight='600';t.textContent=(d.note||'')+' — '+d.done+'/'+d.total+' — '+(d.current||'');}
      if(b)b.style.width=(d.total?(d.done/d.total*100):0)+'%';
    }else{
      if(t){t.style.color='';t.style.fontWeight='';t.textContent=d.note||(d.finished?(T.last_op+' '+d.finished):'');}
      if(b)b.style.width='0%';
      if(d.just_finished){try{sessionStorage.setItem('ocd_toast',d.note||'');}catch(e){}location.reload();}
    }
    setTimeout(poll,1500);
  }).catch(()=>setTimeout(poll,4000));
}
let extras={free:false,media:false};
function applyFilters(){
  const q=(document.getElementById('searchInput')?.value||'').trim().toLocaleLowerCase();
  document.querySelectorAll('tr[data-model-row]').forEach(r=>{
    const ok=(filter==='all'||r.dataset.kind===filter)&&(!extras.free||r.dataset.free==='1')&&(!extras.media||r.dataset.media==='1')&&(!q||(r.dataset.search||'').includes(q));
    r.style.display=ok?'':'none';
  });
  document.querySelectorAll('tr[data-chat-row]').forEach(r=>{r.style.display=(!q||(r.dataset.search||'').includes(q))?'':'none';});
  let anyProvider=false;
  document.querySelectorAll('[data-provider-card]').forEach(card=>{
    const show=[...card.querySelectorAll('tr[data-model-row]')].some(r=>r.style.display!=='none');
    card.style.display=show?'':'none';if(show)anyProvider=true;
  });
  const emptyEl=document.getElementById('filterEmptyState');
  if(emptyEl)emptyEl.style.display=(document.querySelectorAll('tr[data-model-row]').length>0&&!anyProvider)?'block':'none';
}
function resetFilters(){
  filter='all';extras={free:false,media:false};
  const s=document.getElementById('searchInput');if(s)s.value='';
  document.querySelectorAll('.oc-fbtn[data-f]').forEach(b=>b.classList.toggle('on',b.dataset.f==='all'));
  document.querySelectorAll('.oc-fbtn[data-extra]').forEach(b=>b.classList.remove('on'));
  applyFilters();
}
function setFilter(f){filter=f;document.querySelectorAll('.oc-fbtn[data-f]').forEach(b=>b.classList.toggle('on',b.dataset.f===f));applyFilters();}
function toggleExtra(btn,name){extras[name]=!extras[name];btn.classList.toggle('on',extras[name]);applyFilters();}
function initFilters(){if(document._ocdFilters)return;document._ocdFilters=true;document.getElementById('searchInput')?.addEventListener('input',applyFilters);applyFilters();}
function closeToast(){document.getElementById('toast')?.classList.remove('show');}
function post(url,body,cb){fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):'{}'}).then(r=>r.json()).then(()=>{if(cb)cb();});}
function toggleWatch(){post('/api/watch',{},()=>location.reload());}
function nextModel(){post('/api/next',{},()=>poll());}
function testOne(btn){const key=btn.dataset.key,name=btn.dataset.name||key;btn.disabled=true;btn.textContent=T.testing_btn||'Testing...';showToast((T.testing_toast||'{name}').replace('{name}',name),true);post('/api/testone',{key:key},()=>setTimeout(poll,600));}
function stopTest(){post('/api/stop',{},()=>location.reload());}
ping();setTimeout(poll,400);
let dragSrc=null;
function initDrag(){
  const list=document.getElementById('orderList');if(!list)return;
  list.querySelectorAll('.drag-item').forEach(item=>{
    item.addEventListener('dragstart',e=>{dragSrc=item;item.classList.add('dragging');e.dataTransfer.effectAllowed='move';});
    item.addEventListener('dragend',()=>{item.classList.remove('dragging');list.querySelectorAll('.drag-item').forEach(x=>x.classList.remove('drag-over'));});
    item.addEventListener('dragover',e=>{e.preventDefault();e.dataTransfer.dropEffect='move';if(item!==dragSrc)item.classList.add('drag-over');});
    item.addEventListener('dragleave',()=>item.classList.remove('drag-over'));
    item.addEventListener('drop',e=>{e.preventDefault();item.classList.remove('drag-over');if(!dragSrc||dragSrc===item)return;
      const items=[...list.querySelectorAll('.drag-item')],srcIdx=items.indexOf(dragSrc),dstIdx=items.indexOf(item);
      if(srcIdx<dstIdx)list.insertBefore(dragSrc,item.nextSibling);else list.insertBefore(dragSrc,item);renumber();
    });
  });
}
let touchSrc=null;
function initTouchDrag(){
  const list=document.getElementById('orderList');if(!list||document._ocdTouchDrag)return;document._ocdTouchDrag=true;
  list.querySelectorAll('.drag-handle').forEach(h=>{h.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse')return;touchSrc=h.closest('.drag-item');if(!touchSrc)return;touchSrc.classList.add('dragging');e.preventDefault();});});
  document.addEventListener('pointermove',e=>{
    if(!touchSrc)return;e.preventDefault();
    const item=document.elementFromPoint(e.clientX,e.clientY)?.closest('.drag-item');
    if(item&&item!==touchSrc){const r=item.getBoundingClientRect();if(e.clientY<r.top+r.height/2)list.insertBefore(touchSrc,item);else list.insertBefore(touchSrc,item.nextSibling);}
  });
  const end=()=>{if(!touchSrc)return;touchSrc.classList.remove('dragging');touchSrc=null;renumber();};
  document.addEventListener('pointerup',end);document.addEventListener('pointercancel',end);
}
function moveItem(btn,dir){
  const list=document.getElementById('orderList'),item=btn.closest('.drag-item');if(!list||!item)return;
  const items=[...list.querySelectorAll('.drag-item')],i=items.indexOf(item),j=i+dir;
  if(i<0||j<0||j>=items.length)return;
  if(dir<0)list.insertBefore(item,items[j]);else list.insertBefore(item,items[j].nextSibling);renumber();
}
function renumber(){
  const list=document.getElementById('orderList');if(!list)return;
  const items=[...list.querySelectorAll('.drag-item')];
  items.forEach((it,i)=>{const n=it.querySelector('.prio-num');if(n)n.textContent=i+1;const u=it.querySelector('[data-move="-1"]'),d=it.querySelector('[data-move="1"]');if(u)u.disabled=i===0;if(d)d.disabled=i===items.length-1;});
}
function getOrder(){const list=document.getElementById('orderList');return list?[...list.querySelectorAll('.drag-item')].map(x=>x.dataset.key):[];}
function saveOrder(){const st=document.getElementById('orderStatus');post('/api/modelorder',{order:getOrder()},()=>{if(st)st.textContent=T.order_saved;setTimeout(()=>{if(st)st.textContent='';},2200);});}
function resetOrder(){const st=document.getElementById('orderStatus');post('/api/modelorder',{order:[]},()=>{if(st)st.textContent=T.order_default;setTimeout(()=>location.reload(),800);});}
function togglePin(btn){
  const id=btn&&btn.dataset?btn.dataset.pinId:''; if(!id) return;
  const pinned=!(btn.dataset.pinned==='true');
  fetch('/api/model-pin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id:id,pinned:pinned})})
    .then(r=>r.json()).then(d=>{
      if(!d||!d.ok){showToast((d&&d.error)||'error');return;}
      document.querySelectorAll('[data-pin-id="'+CSS.escape(id)+'"]').forEach(b=>{
        b.dataset.pinned=String(!!d.pinned); b.setAttribute('aria-pressed',String(!!d.pinned));
        b.classList.toggle('active',!!d.pinned);
        const item=b.closest('.drag-item'); if(item) item.classList.toggle('is-pinned',!!d.pinned);
      });
      showToast(d.pinned?(T.pinned||'Pinned'):(T.pin_unpin||'Unpinned'));
    }).catch(e=>showToast(String(e)));
}
function autoSort(){
  const b=document.getElementById('autoSortBtn'); if(b) b.disabled=true;
  const st=document.getElementById('orderStatus'); if(st) st.textContent=T.auto_sorting||'...';
  const url=(document.getElementById('scoreSourceUrl')||{}).value||'';
  const auto_daily=!!(document.getElementById('autoSortDaily')||{}).checked;
  fetch('/api/model-autosort',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source_url:url,auto_daily:auto_daily})})
    .then(r=>r.json()).then(d=>{
      if(b) b.disabled=false;
      if(!d||!d.ok){ if(st) st.textContent=''; showToast(T.update_error.replace('{err}',(d&&d.error)||'error')); return; }
      if(st) st.textContent=T.auto_sort_done||'ok';
      setTimeout(()=>location.reload(),500);
    }).catch(e=>{ if(b) b.disabled=false; if(st) st.textContent=''; showToast(String(e)); });
}
function saveScoreSource(){
  const url=(document.getElementById('scoreSourceUrl')||{}).value||'';
  const auto_daily=!!(document.getElementById('autoSortDaily')||{}).checked;
  fetch('/api/model-score-source',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source_url:url,auto_daily:auto_daily})})
    .then(r=>r.json()).then(d=>{ if(d&&d.ok) showToast(T.source_saved||'Saved'); else showToast((d&&d.error)||'error'); })
    .catch(e=>showToast(String(e)));
}
document.addEventListener('DOMContentLoaded',()=>{
  initDrag();initTouchDrag();initFilters();
  var ap=document.getElementById('aboutPlatform');
  if(ap)ap.textContent=/Android/i.test(navigator.userAgent)?T.about_platform_android:(T.is_exe?T.about_platform_win:T.about_platform_web);
  try{
    if(localStorage.getItem('ocd_collapsed')==='1'){document.getElementById('ocShell')?.classList.add('collapsed');document.getElementById('collapseBtn')?.setAttribute('aria-expanded','false');}
    const v=sessionStorage.getItem('ocd_view');if(v&&['models','order','chats','history','about','api'].includes(v))setView(v);
  }catch(e){}
});


var _updTimer=null;
function updEl(id){return document.getElementById(id);}
function setUpdMsg(txt){var e=updEl('updMsg');if(e)e.textContent=txt||'';}
function openUpdate(){
  var m=updEl('updateModal');if(!m)return;
  _updPhoneBusy=false;
  m.classList.add('show');
  var c=updEl('updCurrent');if(c)c.textContent='v'+(T.app_version||'');
  syncAutoBox();
  checkUpdate(true);
}
function syncAutoBox(){
  fetch('/api/status?lang='+LANG).then(function(r){return r.json();}).then(function(d){
    var a=updEl('updAuto');var u=d.update||{};
    if(a)a.checked=(u.auto!==false);
  }).catch(function(){});
}
function setAutoUpdate(on){
  fetch('/api/update-settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({auto:!!on})})
  .then(function(r){return r.json();}).then(function(d){if(d.ok)showToast(on?T.update_auto_on:T.update_auto_off);})
  .catch(function(){});
}
function closeUpdate(){
  var m=updEl('updateModal');if(m)m.classList.remove('show');
  if(_updTimer){clearTimeout(_updTimer);_updTimer=null;}
}
function showUpdProgress(show,val){
  var w=updEl('updProgressWrap'),b=updEl('updProgress');
  if(w)w.style.display=show?'':'none';
  if(b&&val!=null)b.style.width=val+'%';
}
var _updApkUrl='',_updPhoneVer='',_updPollFails=0,_updPhoneBusy=false;
function androidAppVersion(){
  try{
    if(window.Android&&Android.getVersion){var v=Android.getVersion();return v?String(v):'';}
  }catch(e){}
  return '';
}
function cmpVer(a,b){
  function p(v){return String(v==null?'':v).replace(/^v/i,'').split(/[.+-]/).map(function(x){var m=/^[0-9]+/.exec(x);return m?parseInt(m[0],10):0;});}
  var x=p(a),y=p(b),n=Math.max(x.length,y.length,4);
  for(var i=0;i<n;i++){var d=(x[i]||0)-(y[i]||0);if(d)return d>0?1:-1;}
  return 0;
}
function phoneIsMobile(){return /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);}
function androidUpdateState(state,pct,msg){
  if(state==='downloading'){
    showUpdProgress(true,pct||0);
    setUpdMsg(T.update_phone_downloading.replace('{p}',String(pct||0)));
    return;
  }
  if(state==='downloaded'){
    showUpdProgress(true,100);
    setUpdMsg(T.update_phone_downloaded);
    return;
  }
  if(state==='installing'){
    showUpdProgress(true,100);
    setUpdMsg(T.update_phone_installing);
    showToast(T.update_phone_installing);
    return;
  }
  if(state==='error'){
    showUpdProgress(false);
    _updPhoneBusy=false;
    var m=String(msg||'');
    if(m==='settings')setUpdMsg(T.update_phone_permission);
    else setUpdMsg(T.update_phone_err.replace('{err}',m));
  }
}
function runPhoneUpdate(){
  if(!_updApkUrl||_updPhoneBusy)return;
  try{
    if(window.Android&&Android.installApk){
      _updPhoneBusy=true;
      showUpdProgress(true,0);
      setUpdMsg(T.update_phone_downloading.replace('{p}','0'));
      Android.installApk(_updApkUrl);
      return;
    }
  }catch(e){
    setUpdMsg(T.update_phone_err.replace('{err}',String(e)));
    return;
  }
  window.open(_updApkUrl,'_blank');
}
function renderUpdate(d){
  var cur=updEl('updCurrent');if(cur)cur.textContent='v'+(d.current||'');
  var lat=updEl('updLatest');if(lat)lat.textContent=d.latest?('v'+d.latest):'—';
  var apply=updEl('updApplyBtn'),dlE=updEl('updDlExe'),dlA=updEl('updDlApk'),pbtn=updEl('updPhoneBtn'),pguide=updEl('updPhoneGuide');
  var mobile=/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
  var hasAndroid=!!(window.Android&&Android.installApk);
  showUpdProgress(false);
  if(apply){apply.style.display='none';apply.disabled=false;}
  if(pbtn){pbtn.style.display='none';pbtn.disabled=false;}
  if(pguide)pguide.style.display='none';
  if(dlE)dlE.style.display='none';
  if(dlA)dlA.style.display='none';
  _updApkUrl=d.apk_url||'';
  if(!d.ok){setUpdMsg(T.update_error.replace('{err}',d.error||''));return;}
  _updPhoneVer=androidAppVersion();
  var pcUpd=!!(d.has_update&&d.is_exe);
  var phoneUpd=false;
  if(mobile&&d.apk_url){
    phoneUpd=_updPhoneVer?cmpVer(_updPhoneVer,d.latest)<0:true;
  }
  var msgs=[];
  if(pcUpd&&apply){
    apply.style.display='';
    apply.textContent=mobile?T.update_pc_now:T.update_now;
    msgs.push(T.update_available_hint.replace('{latest}',d.latest||'').replace('{current}',d.current||''));
  }
  if(mobile&&d.apk_url){
    if(hasAndroid&&pbtn){
      if(phoneUpd){
        pbtn.style.display='';
        if(pguide)pguide.style.display='';
        msgs.push(T.update_phone_hint.replace('{latest}',d.latest||''));
      }
    }else if(dlA){
      dlA.href=d.apk_url;dlA.style.display='';
      if(phoneUpd)msgs.push(T.update_mobile_hint.replace('{latest}',d.latest||''));
    }
  }
  if(!mobile&&!d.is_exe&&d.has_update&&d.exe_url&&dlE){
    dlE.href=d.exe_url;dlE.style.display='';
    msgs.push(T.update_web_hint);
  }
  if(!pcUpd&&!phoneUpd&&!(mobile&&!hasAndroid&&d.apk_url)){
    msgs.push(T.update_latest.replace('{v}',d.latest||d.current||''));
  }
  if(pcUpd&&phoneUpd&&mobile)msgs.unshift(T.update_both_hint);
  if(pcUpd&&mobile&&!phoneUpd){
    setUpdMsg(T.update_pc_hint.replace('{latest}',d.latest||'').replace('{current}',d.current||''));
    return;
  }
  setUpdMsg(msgs.join(' '));
}
function checkUpdate(silent){
  var b=updEl('updBtn');if(b)b.disabled=true;
  if(!silent)setUpdMsg(T.update_checking);
  else setUpdMsg(T.update_checking);
  fetch('/api/update-check').then(function(r){return r.json();}).then(function(d){
    if(b)b.disabled=false;
    renderUpdate(d);
    if(!d.ok){showToast(T.update_error.replace('{err}',d.error||''));return;}
    if(!silent&&!d.has_update)showToast(T.update_latest.replace('{v}',d.current||d.latest||''));
  }).catch(function(e){
    if(b)b.disabled=false;
    setUpdMsg(T.update_error.replace('{err}',String(e)));
  });
}
function runUpdate(){
  var apply=updEl('updApplyBtn');if(apply)apply.disabled=true;
  setUpdMsg(T.update_downloading.replace('{p}','0'));
  showUpdProgress(true,0);
  fetch('/api/update-apply',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
  .then(function(r){return r.json();}).then(function(d){
    if(!d.ok){
      var e=d.error||'';
      var msg=(e==='not_exe'?T.update_err_not_exe:(e==='no_asset'?T.update_err_no_asset:(e==='already_running'?T.update_err_already_running:T.update_failed.replace('{err}',e))));
      setUpdMsg(msg);showUpdProgress(false);if(apply)apply.disabled=false;return;
    }
    showToast(T.update_ok_toast);
    pollUpdate();
  }).catch(function(e){
    setUpdMsg(T.update_failed.replace('{err}',String(e)));
    showUpdProgress(false);if(apply)apply.disabled=false;
  });
}
function pollUpdate(){
  fetch('/api/status?lang='+LANG).then(function(r){return r.json();}).then(function(d){
    _updPollFails=0;
    var u=d.update||{};
    if(u.just_updated||(u.current&&T.app_version&&u.current!==T.app_version)){
      showUpdProgress(true,100);
      setUpdMsg(T.update_auto_done.replace('{v}',u.current||T.app_version||''));
      _updTimer=setTimeout(function(){location.reload();},900);
      return;
    }
    if(u.downloading||u.status==='downloading'||u.status==='installing'){
      showUpdProgress(true,u.progress||0);
      setUpdMsg(u.status==='installing'?T.update_installing:T.update_downloading.replace('{p}',String(u.progress||0)));
      _updTimer=setTimeout(pollUpdate,800);
      return;
    }
    if(u.status==='update_error'){
      showUpdProgress(false);
      setUpdMsg(T.update_failed.replace('{err}',u.error||''));
      _updTimer=null;
      return;
    }
    _updTimer=null;
  }).catch(function(){
    // PC guncellenirken kisa sure baglanti kopar; yeniden baslayinca sayfa tazelenir.
    _updPollFails++;
    if(_updPollFails>90){
      showUpdProgress(false);
      setUpdMsg(T.update_failed.replace('{err}','timeout'));
      _updTimer=null;return;
    }
    setUpdMsg(T.update_installing);
    _updTimer=setTimeout(pollUpdate,1200);
  });
}

// ---------------------------------------------------------------------------
// API ekle / listele / test / sil  (isler OpenCode sohbeti uzerinden yurur)
// ---------------------------------------------------------------------------
var _apiTimer=null,_apiModels=[],_apiBusy=false;
function apiEsc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function apiEl(id){return document.getElementById(id);}
function apiStatus(msg,cls){var e=apiEl('apiStatus');if(!e)return;e.className='small '+(cls||'text-secondary');e.textContent=msg||'';}
function apiBtn(id,on){var b=apiEl(id);if(b)b.disabled=!!on;}
function apiFillModels(list){
  var sel=apiEl('apiModel');if(!sel)return;
  sel.innerHTML='';
  (list||[]).forEach(function(m){
    var o=document.createElement('option');o.value=m;o.textContent=m;sel.appendChild(o);
  });
  if(!list||!list.length){var o=document.createElement('option');o.value='';o.textContent='—';sel.appendChild(o);}
}
function apiProbe(){
  var base=(apiEl('apiBase')||{}).value||'';
  var key=(apiEl('apiKey')||{}).value||'';
  if(!base.trim()){apiStatus(T.api_err_base,'text-danger');return;}
  apiStatus(T.api_fetching);
  apiBtn('apiFetchBtn',true);
  fetch('/api/api-probe',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({base_url:base.trim(),api_key:key})})
  .then(function(r){return r.json();}).then(function(d){
    apiBtn('apiFetchBtn',false);
    if(!d.ok){apiStatus((T.api_probe_err||'{err}').replace('{err}',d.error||''),'text-danger');return;}
    _apiModels=d.models||[];
    apiFillModels(_apiModels);
    var g=d.guess||{};
    if(apiEl('apiProv')&&g.provider_id)apiEl('apiProv').value=g.provider_id;
    if(apiEl('apiProvName')&&g.provider_name)apiEl('apiProvName').value=g.provider_name;
    if(apiEl('apiBase')&&d.base_url)apiEl('apiBase').value=d.base_url;
    apiStatus((T.api_fetched||'{n}').replace('{n}',_apiModels.length)
      .replace('{p}',g.provider_name||g.provider_id||''),'text-success');
  }).catch(function(e){apiBtn('apiFetchBtn',false);apiStatus(String(e),'text-danger');});
}
function apiSave(){
  var base=((apiEl('apiBase')||{}).value||'').trim();
  var key=((apiEl('apiKey')||{}).value||'').trim();
  var manual=((apiEl('apiManual')||{}).value||'').trim();
  var sel=(apiEl('apiModel')||{}).value||'';
  var mid=manual||sel;
  if(!base||!mid){apiStatus(T.api_err_base,'text-danger');return;}
  var body={base_url:base,api_key:key,models:[mid],
    provider_id:((apiEl('apiProv')||{}).value||'').trim(),
    provider_name:((apiEl('apiProvName')||{}).value||'').trim()};
  apiStatus(T.api_phase_chat);
  apiBtn('apiSaveBtn',true);
  fetch('/api/api-add',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)})
  .then(function(r){return r.json();}).then(function(d){
    if(d.busy){apiStatus(T.api_busy,'text-warning');apiBtn('apiSaveBtn',false);return;}
    if(!d.ok){apiStatus(d.error||'Hata','text-danger');apiBtn('apiSaveBtn',false);return;}
    apiPollJob();
  }).catch(function(e){apiStatus(String(e),'text-danger');apiBtn('apiSaveBtn',false);});
}
function apiTest(pid,mid){
  apiStatus(T.api_phase_chat+' '+mid);
  fetch('/api/api-test',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({provider_id:pid,model:mid})})
  .then(function(r){return r.json();}).then(function(d){
    if(d.busy){apiStatus(T.api_busy,'text-warning');return;}
    if(!d.ok){apiStatus(d.error||'Hata','text-danger');return;}
    apiPollJob();
  }).catch(function(e){apiStatus(String(e),'text-danger');});
}
function apiDel(pid){
  if(!confirm((T.api_confirm_del||'{p}').replace('{p}',pid)))return;
  apiStatus(T.api_phase_adding);
  fetch('/api/api-del',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({provider_id:pid})})
  .then(function(r){return r.json();}).then(function(d){
    if(d.busy){apiStatus(T.api_busy,'text-warning');return;}
    if(!d.ok){apiStatus(d.error||'Hata','text-danger');return;}
    apiPollJob();
  }).catch(function(e){apiStatus(String(e),'text-danger');});
}
function apiPhaseText(j){
  var p=j.phase||'';
  if(p==='chat')return T.api_phase_chat;
  if(p==='adding')return T.api_phase_adding;
  if(p==='testing')return T.api_phase_testing;
  if(p==='diagnosing')return T.api_phase_diagnosing;
  if(p==='done')return T.api_phase_done;
  if(p==='error')return T.api_phase_error;
  return '';
}
function apiPollJob(){
  if(_apiTimer){clearTimeout(_apiTimer);_apiTimer=null;}
  fetch('/api/api-job').then(function(r){return r.json();}).then(function(d){
    var j=(d&&d.job)||{};
    var busy=j.phase&&['idle','done','error'].indexOf(j.phase)<0;
    _apiBusy=!!busy;
    apiBtn('apiSaveBtn',busy);
    var line=apiPhaseText(j);
    if((j.phase==='done'||j.phase==='error')&&j.message)line=j.message;
    if(j.error)line+=' — '+(j.error||'');
    apiStatus(line,(j.phase==='error'?'text-danger':(j.phase==='done'?'text-success':'text-secondary')));
    if(j.diagnosis){
      var box=apiEl('apiDiag');
      if(!box){
        var host=apiEl('apiDiagHost');
        if(host){box=document.createElement('div');box.id='apiDiag';box.className='alert alert-warning small mt-3 mb-0';host.appendChild(box);}
      }
      if(box)box.textContent=j.diagnosis;
    }
    if(busy){_apiTimer=setTimeout(apiPollJob,1200);return;}
    if(j.phase==='done'||j.phase==='error'){apiRefresh();}
  }).catch(function(){_apiTimer=setTimeout(apiPollJob,2000);});
}
function apiRefresh(){
  fetch('/api/api-list').then(function(r){return r.json();}).then(function(d){
    var list=(d&&d.providers)||[];
    var host=apiEl('apiList'),empty=apiEl('apiListEmpty');
    if(!host)return;
    if(empty)empty.style.display=list.length?'none':'';
    host.innerHTML='';
    list.forEach(function(p){
      var row=document.createElement('div');
      row.className='oc-api-item border rounded p-2';
      var models=(p.models||[]);
      var mid=models[0]||'';
      row.innerHTML='<div class="d-flex justify-content-between align-items-start gap-2">'+
        '<div style="min-width:0">'+
          '<div class="fw-bold text-truncate">'+apiEsc(p.name||p.id)+'</div>'+
          '<div class="small text-secondary text-truncate font-mono">'+apiEsc(p.id)+'</div>'+
          '<div class="small text-secondary text-truncate">'+apiEsc(p.baseURL||'')+'</div>'+
          '<div class="small text-secondary text-truncate">'+apiEsc(models.join(', ')||'—')+'</div>'+
        '</div>'+
        '<div class="d-flex flex-column gap-1">'+
          '<button type="button" class="btn btn-sm btn-outline-secondary" data-test="1">'+apiEsc(T.api_test||'Test')+'</button>'+
          '<button type="button" class="btn btn-sm btn-outline-danger" data-del="1">'+apiEsc(T.api_del||'Delete')+'</button>'+
        '</div></div>';
      var tb=row.querySelector('[data-test]'),db=row.querySelector('[data-del]');
      if(tb){tb.title=(T.api_test_hint||'')+' '+mid;tb.onclick=function(){apiTest(p.id,mid);};if(!mid)tb.disabled=true;}
      if(db){db.onclick=function(){apiDel(p.id);};}
      host.appendChild(row);
    });
  }).catch(function(){});
}
apiRefresh();
function ocdSyncRemoteUrl(){
  try{ if(!(window.Android&&Android.saveRemoteUrl))return; }catch(e){return;}
  var tries=0;
  function attempt(){
    fetch('/api/tunnel').then(function(r){return r.json();}).then(function(d){
      if(d&&d.connected&&d.auth_url){try{Android.saveRemoteUrl(d.auth_url);}catch(e){}}
      else if(++tries<6)setTimeout(attempt,4000);
    }).catch(function(){if(++tries<6)setTimeout(attempt,4000);});
  }
  attempt();
}
ocdSyncRemoteUrl();

"""

ICO_COLLAPSE = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/><path d="m16 15-3-3 3-3"/></svg>'
ICO_CPU = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect width="12" height="12" x="6" y="6" rx="1"/><path d="M9 1v5M15 1v5M9 18v5M15 18v5M1 9h5M1 15h5M18 9h5M18 15h5"/></svg>'
ICO_SORT = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 9 4-4 4 4M7 5v14M21 15l-4 4-4-4M17 19V5"/></svg>'
ICO_CHAT = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 14a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>'
ICO_HIST = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></svg>'
ICO_INFO = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 16v-4M12 8h.01"/></svg>'
ICO_SUN = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/></svg>'
ICO_MOON = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>'
ICO_MENU = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>'
ICO_NEXT = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="me-1" aria-hidden="true"><polygon points="5 4 15 12 5 20 5 4"/><line x1="19" x2="19" y1="5" y2="19"/></svg>'
ICO_QR = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="me-1" aria-hidden="true"><rect width="5" height="5" x="3" y="3" rx="1"/><rect width="5" height="5" x="16" y="3" rx="1"/><rect width="5" height="5" x="3" y="16" rx="1"/><path d="M21 16h-3a2 2 0 0 0-2 2v3M21 21v.01M12 7v3a2 2 0 0 1-2 2H7"/></svg>'
ICO_SEARCH = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>'
ICO_GRIP = '<svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><circle cx="5.5" cy="3.5" r="1.2"/><circle cx="10.5" cy="3.5" r="1.2"/><circle cx="5.5" cy="8" r="1.2"/><circle cx="10.5" cy="8" r="1.2"/><circle cx="5.5" cy="12.5" r="1.2"/><circle cx="10.5" cy="12.5" r="1.2"/></svg>'
ICO_UP = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m18 15-6-6-6 6"/></svg>'
ICO_DOWN = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'
ICO_TG = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" class="me-1" aria-hidden="true"><path d="m15 10-4 4 6 6 4-16-18 7 4 2 2 6 3-4"/></svg>'
ICO_SYNC = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="me-1" aria-hidden="true"><path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/></svg>'
ICO_KEY = '<svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="7.5" cy="15.5" r="4.5"/><path d="m11 12 8-8M17 6l2 2M14 9l2 2"/></svg>'


def render(od, lang="tr"):
    LANGS = od.LANGS
    get_models = od.get_models
    fetch_sessions = od.fetch_sessions
    state_lock = od.state_lock
    state = od.state
    mkey = od.mkey
    primary_from_sessions = od.primary_from_sessions
    ordered_models = od.ordered_models
    dedupe_models = od.dedupe_models
    score_for = od.score_for
    provider_label = od.provider_label
    tr = od.tr
    esc = od.esc
    supports_media = od.supports_media
    refkey = od.refkey
    fmt_ms = od.fmt_ms
    db_quota_errors = od.db_quota_errors
    localize_note = od.localize_note
    qr_png = od.qr_png
    lan_url = od.lan_url
    TELEGRAM_URL = od.TELEGRAM_URL
    APP_VERSION = getattr(od, "pretty_version", lambda v: v)(getattr(od, "APP_VERSION", "1.2.0"))

    lang = lang if lang in LANGS else "tr"
    try:
        models = get_models()
        sessions, recent = fetch_sessions()
        api_ok = True
    except Exception:
        models, sessions, recent = [], [], []
        api_ok = False

    with state_lock:
        results = dict(state["results"])
        note = state["note"]
        winner = state["winner"]
        watching = state["watch_enabled"]
        wmodel = state["watch_model"]
        wcheck = state["watch_last_check"]
        werror = state["watch_error"]
        failovers = list(state["failovers"])[-10:]
        primary_sid = state["primary_sid"]
        pinned_set = set(state.get("pinned_models") or [])
        score_source_url = str(state.get("score_source_url") or "")
        auto_sort_daily = bool(state.get("auto_sort_daily"))

    names = {mkey(m): m.get("name", m.get("id")) for m in models}
    primary = next((s for s in sessions if s.get("id") == primary_sid), None)
    if not primary:
        primary = primary_from_sessions(sessions)
    active_name = names.get(wmodel, wmodel or "—")
    counts = {"ok": 0, "quota": 0, "other": 0, "untested": 0}
    grouped = {}
    for m in models:
        grouped.setdefault(m.get("providerID", "diğer"), []).append(m)

    cards = ""
    for pid, mlist in grouped.items():
        rows = ""
        for m in mlist:
            key = mkey(m)
            r = results.get(key)
            if not r:
                cell = f'<span class="oc-status info"><span class="sdot"></span>{tr(lang, "untested_badge")}</span>'
                kind = "untested"
            else:
                kind = r.get("kind", "other")
                cls = "ok" if kind == "ok" else ("warn" if kind == "quota" else "bad")
                lbl = clean_label(r.get("label", "")) or tr(lang, "untested_badge")
                cell = f'<span class="oc-status {cls}"><span class="sdot"></span>{esc(lbl)}</span>'
                if r.get("detail"):
                    cell += f'<div class="text-secondary small mt-1" style="max-width:340px">{esc(r["detail"])}</div>'
                if r.get("reset"):
                    cell += f'<div class="small mt-1" style="color:#b45309;font-weight:500">{esc(r["reset"])}</div>'
                if r.get("tested"):
                    cell += f'<div class="text-muted font-mono" style="font-size:11px;margin-top:2px">{esc(r["tested"])}</div>'
            counts[kind] = counts.get(kind, 0) + 1
            free_bool = not m.get("cost") or all(
                (c.get("input", 0) == 0 and c.get("output", 0) == 0) for c in m.get("cost", []))
            free = tr(lang, "free") if free_bool else tr(lang, "paid")
            media_bool = supports_media(m)
            blob = esc(f"{m.get('name', '')} {m.get('id', '')} {provider_label(pid)}".lower())
            winner_badge = f' <span class="badge ms-1" style="background:var(--oc-accent-soft);color:var(--oc-accent-ink);border:1px solid var(--oc-accent-border)">{tr(lang, "active_winner")}</span>' if key == winner else ""
            mid = m.get("id","")
            pin_badge = f' <span class="badge ms-1" style="background:#fff7ed;color:#9a3412;border:1px solid #fed7aa" title="{esc(tr(lang, "pinned"))}">📌</span>' if mid in pinned_set else ""
            sc = score_for(m)
            bar_color = "#16a34a" if sc >= 85 else ("#ea580c" if sc >= 70 else "#a8a29e")
            pin_pressed = 'true' if mid in pinned_set else 'false'
            rows += f"""
            <tr data-kind="{kind}" data-model-row="1" data-free="{1 if free_bool else 0}" data-media="{1 if media_bool else 0}" data-search="{blob}">
              <td>
                <div class="fw-semibold">{esc(m.get('name'))}{winner_badge}{pin_badge}</div>
                <div class="text-muted font-mono" style="font-size:11.5px">{esc(m.get('id'))}</div>
              </td>
              <td class="text-secondary">{free}</td>
              <td>
                <div class="oc-score-cell" title="{esc(tr(lang, 'score_note'))}">
                  <span class="oc-score-num">{sc}</span>
                  <div class="oc-score-bar"><span style="width:{sc}%;background:{bar_color}"></span></div>
                </div>
              </td>
              <td>{cell}</td>
              <td class="text-end">
                <button class="btn btn-sm btn-icon btn-ghost-secondary me-1" data-pin-id="{esc(mid)}" data-pinned="{pin_pressed}" onclick="togglePin(this)" title="{esc(tr(lang, 'pin_toggle'))}" aria-label="{esc(tr(lang, 'pin_toggle'))}" aria-pressed="{pin_pressed}">📌</button>
                <button class="btn btn-sm btn-outline-secondary" data-key="{esc(key)}" data-name="{esc(m.get('name') or m.get('id') or key)}" onclick="testOne(this)">{tr(lang, "try_btn")}</button>
              </td>
            </tr>"""
        cards += f"""
        <div class="card mb-3" data-provider-card="1">
          <div class="card-header d-flex justify-content-between align-items-center">
            <h2 class="card-title">{esc(provider_label(pid))}</h2>
            <span class="text-muted small fw-semibold">{tr(lang, "models_n", n=len(mlist))}</span>
          </div>
          <div class="table-responsive">
            <table class="table table-vcenter table-hover card-table mb-0">
              <thead><tr><th>{tr(lang, "col_model")}</th><th>{tr(lang, "col_cost")}</th><th>{tr(lang, "col_score")}</th><th>{tr(lang, "col_result")}</th><th class="text-end">{tr(lang, "col_action")}</th></tr></thead>
              <tbody>{rows}</tbody>
            </table>
          </div>
        </div>"""

    if not api_ok:
        cards = f"""
        <div class="alert alert-danger d-flex align-items-center justify-content-between" role="alert">
          <div>{tr(lang, "api_fail")}</div>
          <button class="btn btn-sm btn-outline-danger" onclick="location.reload()">{tr(lang, "api_retry")}</button>
        </div>"""

    ordered = ordered_models(models)
    alt_counts = {}
    for m in models:
        mid = m.get("id", "")
        alt_counts[mid] = alt_counts.get(mid, 0) + 1
    order_items = ""
    unique_models = dedupe_models(ordered)
    last_idx = len(unique_models) - 1
    for i, m in enumerate(unique_models):
        mid = m.get("id", "")
        sc = score_for(m)
        pname = provider_label(m.get("providerID", ""))
        alt = alt_counts.get(mid, 1) - 1
        alt_txt = f' · {esc(tr(lang, "backup", n=alt))}' if alt > 0 else ""
        bar_color = "#16a34a" if sc >= 85 else ("#ea580c" if sc >= 70 else "#a8a29e")
        pinned = mid in pinned_set
        pin_cls = "is-pinned" if pinned else ""
        pin_pressed = "true" if pinned else "false"
        pin_title = tr(lang, "pin_unpin") if pinned else tr(lang, "pin_do")
        order_items += f"""
        <div class="drag-item {pin_cls}" draggable="true" data-key="{esc(mid)}" data-idx="{i}">
          <span class="drag-handle" aria-hidden="true">{ICO_GRIP}</span>
          <span class="prio-num">{i + 1}</span>
          <button class="reorder-btn pin-btn {'active' if pinned else ''}" data-pin-id="{esc(mid)}" data-pinned="{pin_pressed}" onclick="togglePin(this)" title="{esc(pin_title)}" aria-label="{esc(tr(lang, 'pin_toggle'))}" aria-pressed="{pin_pressed}">📌</button>
          <div class="flex-fill" style="min-width:0">
            <div class="fw-semibold text-truncate">{esc(m.get('name', mid))}{' <span class="badge ms-1" style="background:#fff7ed;color:#9a3412;border:1px solid #fed7aa">📌</span>' if pinned else ''}</div>
            <div class="text-muted small"><span class="font-mono">{esc(mid)}</span> · {esc(pname)}{alt_txt}</div>
          </div>
          <div class="oc-score-cell d-none d-sm-flex" title="{esc(tr(lang, 'score_note'))}">
            <span class="oc-score-num">{sc}</span>
            <div class="oc-score-bar"><span style="width:{sc}%;background:{bar_color}"></span></div>
          </div>
          <span class="reorder-btns">
            <button class="reorder-btn" data-move="-1" aria-label="{esc(tr(lang, 'move_up'))}" title="{esc(tr(lang, 'move_up'))}" onclick="moveItem(this,-1)" {'disabled' if i == 0 else ''}>{ICO_UP}</button>
            <button class="reorder-btn" data-move="1" aria-label="{esc(tr(lang, 'move_down'))}" title="{esc(tr(lang, 'move_down'))}" onclick="moveItem(this,1)" {'disabled' if i == last_idx else ''}>{ICO_DOWN}</button>
          </span>
        </div>"""
    if not order_items:
        order_items = f'<div class="empty py-5"><p class="empty-subtitle text-secondary">{tr(lang, "no_model")}</p></div>'

    sess_rows = ""
    for s in sorted(recent, key=lambda x: (x.get("time") or {}).get("viewed")
                    or (x.get("time") or {}).get("updated") or 0, reverse=True):
        m = s.get("model") or {}
        mk = refkey(m)
        mname = names.get(mk, m.get("id", "—"))
        is_primary = primary and s.get("id") == primary.get("id")
        mark = f' <span class="badge ms-1" style="background:var(--oc-accent-soft);color:var(--oc-accent-ink);border:1px solid var(--oc-accent-border)">{tr(lang, "open_badge")}</span>' if is_primary else ""
        raw_title = (s.get('title') or tr(lang, 'untitled'))[:64]
        blob = esc(f"{raw_title} {mname}".lower())
        sess_rows += f"""<tr data-chat-row="1" data-search="{blob}">
          <td class="fw-semibold">{esc(raw_title)}{mark}</td>
          <td class="font-mono small text-secondary">{esc(mname)}</td>
          <td class="text-muted font-mono small">{fmt_ms((s.get('time') or {}).get('updated'))}</td>
        </tr>"""

    if failovers:
        hist_items = "".join(
            f'<div class="list-group-item d-flex flex-wrap align-items-center justify-content-between gap-2">'
            f'<div><span class="fw-semibold">{esc(f.get("session", ""))}</span>'
            f'<div class="small text-secondary mt-1">{esc(names.get(f.get("from"), f.get("from")))} '
            f'→ <strong style="color:#15803d">{esc(names.get(f.get("to"), f.get("to")))}</strong> '
            f'<span class="text-muted">({esc(clean_label(str(f.get("reason", ""))[:80]))})</span></div></div>'
            f'<span class="font-mono small text-muted">{esc(f["time"])}</span></div>'
            for f in reversed(failovers))
        hist_body = f'<div class="list-group list-group-flush">{hist_items}</div>'
    else:
        hist_body = f'<div class="card-body text-secondary small">{tr(lang, "timeline_empty")}</div>'

    qerr = db_quota_errors()
    if qerr:
        q_items = []
        for e in qerr[:12]:
            st = str(e.get("status", "")).strip()
            st = str(int(st)) if st.lstrip("-").isdigit() else (st or "?")
            q_items.append(
                f'<div class="list-group-item"><span class="oc-status bad me-2"><span class="sdot"></span>HTTP {esc(st)}</span>'
                f'<span class="small">{esc(e.get("message", ""))}</span>'
                f'{("<div class=small style=color:#b45309;margin-top:4px>" + esc(e.get("reset", "")) + "</div>") if e.get("reset") else ""}</div>')
        q_body = f'<div class="list-group list-group-flush">{"".join(q_items)}</div>'
    else:
        q_body = f'<div class="card-body text-secondary small">{tr(lang, "quota_empty")}</div>'

    watch_status = (f'<span id="watchBadge" class="oc-status ok"><span class="sdot"></span>{tr(lang, "watch_active_badge")}</span>'
                    if watching else
                    f'<span id="watchBadge" class="oc-status info"><span class="sdot"></span>{tr(lang, "watch_off_badge")}</span>')
    watch_btn = tr(lang, "watch_off") if watching else tr(lang, "watch_on")
    note_text = clean_label(localize_note(note, lang)) or tr(lang, "idle_note")
    last_switch = esc((failovers[-1].get("time") if failovers else "") or tr(lang, "no_switch"))
    qr_ok = qr_png(lan_url()) is not None
    phone_btn = (f'<button class="btn btn-sm btn-outline-secondary" onclick="openPhone(this)">{ICO_QR}{tr(lang, "phone_open")}</button>'
                 if qr_ok else "")
    js_strings = {k: tr(lang, k) for k in ("stale_title", "stale_desc", "stale_close", "stale_reload",
                                           "watch_active_badge", "watch_off_badge", "watch_on", "watch_off",
                                           "last_op", "order_saved", "order_default", "close", "copied",
                                           "testing_btn", "testing_toast", "update_check", "update_menu",
                                           "update_checking", "update_latest", "update_available",
                                           "update_error", "update_title", "update_current", "update_latest_v",
                                           "update_now", "update_dl_exe", "update_dl_apk", "update_downloading",
                                           "update_installing", "update_available_hint", "update_web_hint",
                                           "update_failed", "update_err_no_asset", "update_err_not_exe",
                                           "update_err_already_running", "update_ok_toast",
                                           "update_auto_label", "update_auto_hint", "update_auto_on",
                                           "update_auto_off", "update_auto_downloading",
                                           "update_auto_installing", "update_auto_done", "update_mobile_hint",
                                           "update_both_hint", "update_pc_hint", "update_pc_now",
                                           "update_phone_hint", "update_phone_downloading",
                                           "update_phone_downloaded", "update_phone_installing",
                                           "update_phone_permission", "update_phone_err",
                                           "auto_sort_done", "auto_sorting", "pin_unpin", "pinned",
                                           "source_saved", "phone_tunnel_connecting", "save",
                                           "about_platform_win", "about_platform_web", "about_platform_android",
                                           "api_err_base", "api_probe_err", "api_fetching", "api_fetched",
                                           "api_phase_chat", "api_phase_adding", "api_phase_testing",
                                           "api_phase_diagnosing", "api_phase_done", "api_phase_error",
                                           "api_busy", "api_confirm_del", "api_test", "api_del",
                                           "api_list_empty", "api_save", "api_test_hint")}
    js_strings["app_version"] = APP_VERSION
    js_strings["is_exe"] = bool(getattr(sys, "frozen", False))

    html = f"""<!DOCTYPE html><html lang="{lang}" data-bs-theme="light"><head><meta charset="UTF-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <meta name="theme-color" content="#ea580c">
    <link rel="manifest" href="/manifest.webmanifest">
    <title>{tr(lang, "title")}</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/@tabler/core@1.2.0/dist/css/tabler.min.css">
    {CSS}
    {THEME_INIT_JS}
    </head>
    <body>
    <div id="ocShell" class="oc-shell">
      <div id="ocBackdrop" class="oc-backdrop" onclick="closeDrawer()"></div>
      <aside id="ocSidebar" class="oc-sidebar" aria-label="Sidebar Navigation">
        <div class="oc-brand-row">
          <a class="oc-brand" href="#models" onclick="event.preventDefault();setView('models')">
            <span class="oc-brand-mark" aria-hidden="true">OC</span>
            <span class="oc-brand-text">
              <span class="oc-brand-name">{tr(lang, "brand")}</span>
              <span class="oc-brand-sub">{tr(lang, "brand_sub")}</span>
            </span>
          </a>
          <button type="button" id="collapseBtn" class="oc-collapse-btn" aria-expanded="true" aria-label="{esc(tr(lang, 'collapse_sidebar'))}" title="{esc(tr(lang, 'collapse_sidebar'))}" onclick="toggleSidebar()">
            {ICO_COLLAPSE}
          </button>
        </div>

        <nav class="oc-nav" aria-label="Primary">
          <div class="oc-nav-group-title">{tr(lang, "nav_group_ops")}</div>
          <button type="button" class="oc-nav-btn active" data-nav="models" aria-current="page" title="{esc(tr(lang, 'nav_models'))}" onclick="setView('models')">
            {ICO_CPU}
            <span class="oc-nav-label">{tr(lang, "nav_models")}</span>
            <span class="oc-nav-count">{len(models)}</span>
          </button>
          <button type="button" class="oc-nav-btn" data-nav="order" title="{esc(tr(lang, 'nav_order'))}" onclick="setView('order')">
            {ICO_SORT}
            <span class="oc-nav-label">{tr(lang, "nav_order")}</span>
          </button>
          <button type="button" class="oc-nav-btn" data-nav="chats" title="{esc(tr(lang, 'nav_chats'))}" onclick="setView('chats')">
            {ICO_CHAT}
            <span class="oc-nav-label">{tr(lang, "nav_chats")}</span>
            <span class="oc-nav-count">{len(recent)}</span>
          </button>
          <button type="button" class="oc-nav-btn" data-nav="history" title="{esc(tr(lang, 'nav_history'))}" onclick="setView('history')">
            {ICO_HIST}
            <span class="oc-nav-label">{tr(lang, "nav_history")}</span>
            <span class="oc-nav-count">{len(failovers)}</span>
          </button>
          <button type="button" class="oc-nav-btn" data-nav="api" title="{esc(tr(lang, 'nav_api'))}" onclick="setView('api')">
            {ICO_KEY}
            <span class="oc-nav-label">{tr(lang, "nav_api")}</span>
          </button>
          <div class="oc-nav-group-title">{tr(lang, "nav_group_sys")}</div>
          <button type="button" class="oc-nav-btn" data-nav="about" title="{esc(tr(lang, 'nav_about'))}" onclick="setView('about')">
            {ICO_INFO}
            <span class="oc-nav-label">{tr(lang, "nav_about")}</span>
            <span class="oc-nav-count">v{APP_VERSION}</span>
          </button>
        </nav>

        <div class="oc-side-foot">
          <div class="oc-side-foot-full">
            <div class="oc-watch-row mb-2">
              <span>{tr(lang, "watch_label")}</span>
              <label class="form-check form-switch m-0">
                <input class="form-check-input" type="checkbox" {'checked' if watching else ''} onchange="toggleWatch()" aria-label="{esc(tr(lang, 'watch_label'))}">
              </label>
            </div>
            <div class="oc-util-row">
              <div class="oc-seg" role="group" aria-label="Language">
                <a class="{'on' if lang == 'tr' else ''}" href="?lang=tr" onclick="setLang('tr')">TR</a>
                <a class="{'on' if lang == 'en' else ''}" href="?lang=en" onclick="setLang('en')">EN</a>
              </div>
              <div class="oc-seg" role="group" aria-label="Theme">
                <button data-theme-btn="light" class="on" aria-label="{esc(tr(lang, 'theme_light'))}" title="{esc(tr(lang, 'theme_light'))}" onclick="setTheme('light')">{ICO_SUN}</button>
                <button data-theme-btn="dark" aria-label="{esc(tr(lang, 'theme_dark'))}" title="{esc(tr(lang, 'theme_dark'))}" onclick="setTheme('dark')">{ICO_MOON}</button>
              </div>
            </div>
          </div>
        </div>
      </aside>

      <div class="oc-main">
        <div class="oc-mobile-bar">
          <button type="button" class="btn btn-sm btn-outline-secondary" aria-label="{esc(tr(lang, 'open_menu'))}" onclick="openDrawer(this)">{ICO_MENU}</button>
          <span class="fw-bold">{tr(lang, "brand")} {tr(lang, "brand_sub")}</span>
          <div class="oc-seg" role="group" aria-label="Theme">
            <button data-theme-btn="light" class="on" aria-label="{esc(tr(lang, 'theme_light'))}" onclick="setTheme('light')">{ICO_SUN}</button>
            <button data-theme-btn="dark" aria-label="{esc(tr(lang, 'theme_dark'))}" onclick="setTheme('dark')">{ICO_MOON}</button>
          </div>
        </div>

        <header class="oc-header">
          <div class="oc-header-top">
            <div>
              <h1>{tr(lang, "h1")}</h1>
              <div class="oc-header-sub">
                {watch_status}
                <span>{tr(lang, "open_chat")}: <strong class="font-mono">{esc(active_name)}</strong></span>
                <span class="text-muted">{tr(lang, "last_check")}: {esc(wcheck or '—')}{(' · ' + esc(werror)) if werror else ''}</span>
                <span id="tstate" class="text-muted">{esc(note_text)}</span>
              </div>
            </div>
            <div class="d-flex align-items-center gap-2 flex-wrap">
              <button class="btn btn-primary btn-sm" onclick="nextModel()">{ICO_NEXT}{tr(lang, "next_model")}</button>
              <button id="watchBtn" class="btn btn-outline-secondary btn-sm" onclick="toggleWatch()">{watch_btn}</button>
              <button class="btn btn-outline-danger btn-sm" onclick="stopTest()">{tr(lang, "stop")}</button>
              {phone_btn}
            </div>
          </div>
          <div class="oc-datagrid">
            <div class="oc-dg-item">
              <div class="oc-dg-title">{tr(lang, "kpi_working")}</div>
              <div class="oc-dg-val">{counts.get('ok',0)}<span class="denom">/{len(models)}</span></div>
            </div>
            <div class="oc-dg-item">
              <div class="oc-dg-title">{tr(lang, "kpi_quota")}</div>
              <div class="oc-dg-val">{counts.get('quota',0)}</div>
            </div>
            <div class="oc-dg-item">
              <div class="oc-dg-title">{tr(lang, "kpi_chats")}</div>
              <div class="oc-dg-val">{len(recent)}</div>
            </div>
            <div class="oc-dg-item">
              <div class="oc-dg-title">{tr(lang, "kpi_last_switch")}</div>
              <div class="oc-dg-val sm font-mono">{last_switch}</div>
            </div>
          </div>
          <div class="oc-progress-bar-wrap"><div id="bar" class="oc-progress-fill"></div></div>
        </header>

        <main class="oc-body">
          <section class="oc-view active" data-view="models">
            <div class="oc-filter-bar">
              <div class="oc-filter-pills">
                <button class="oc-fbtn on" data-f="all" onclick="setFilter('all')">{tr(lang, "f_all")} ({len(models)})</button>
                <button class="oc-fbtn" data-f="ok" onclick="setFilter('ok')">{tr(lang, "f_ok")} ({counts.get('ok',0)})</button>
                <button class="oc-fbtn" data-f="quota" onclick="setFilter('quota')">{tr(lang, "f_quota")} ({counts.get('quota',0)})</button>
                <button class="oc-fbtn" data-f="other" onclick="setFilter('other')">{tr(lang, "f_other")} ({counts.get('other',0)})</button>
                <button class="oc-fbtn" data-f="untested" onclick="setFilter('untested')">{tr(lang, "f_untested")} ({counts.get('untested',0)})</button>
                <span class="oc-fsep" aria-hidden="true"></span>
                <button class="oc-fbtn" data-extra="free" onclick="toggleExtra(this,'free')">{tr(lang, "f_free")}</button>
                <button class="oc-fbtn" data-extra="media" onclick="toggleExtra(this,'media')">{tr(lang, "f_media")}</button>
              </div>
              <div class="input-icon oc-search-box">
                <span class="input-icon-addon">{ICO_SEARCH}</span>
                <input id="searchInput" class="form-control form-control-sm" type="search" placeholder="{esc(tr(lang, 'search_placeholder'))}" aria-label="{esc(tr(lang, 'search_placeholder'))}">
              </div>
            </div>
            {cards}
            <div id="filterEmptyState" class="card" style="display:none">
              <div class="empty py-4">
                <p class="empty-subtitle text-secondary mb-3">{tr(lang, "filter_empty")}</p>
                <button class="btn btn-sm btn-outline-secondary" onclick="resetFilters()">{tr(lang, "filter_reset")}</button>
              </div>
            </div>
          </section>

          <section class="oc-view" data-view="order">
            <div class="card">
              <div class="card-header d-flex justify-content-between align-items-center flex-wrap gap-2">
                <div>
                  <h2 class="card-title">{tr(lang, "order_title")}</h2>
                  <div class="text-secondary small mt-1">{tr(lang, "order_desc")}</div>
                  <div class="text-secondary small mt-1">{tr(lang, "auto_sort_desc")}</div>
                </div>
                <div class="d-flex align-items-center gap-2 flex-wrap">
                  <span id="orderStatus" class="small fw-semibold" style="color:#15803d" role="status" aria-live="polite"></span>
                  <button class="btn btn-outline-primary btn-sm" id="autoSortBtn" onclick="autoSort()">{tr(lang, "auto_sort")}</button>
                  <button class="btn btn-primary btn-sm" onclick="saveOrder()">{tr(lang, "save_order")}</button>
                  <button class="btn btn-outline-secondary btn-sm" onclick="resetOrder()">{tr(lang, "reset_order")}</button>
                </div>
              </div>
              <div class="card-body border-bottom py-3">
                <div class="row g-2 align-items-end">
                  <div class="col-md-8">
                    <label class="form-label small mb-1" for="scoreSourceUrl">{tr(lang, "score_source")}</label>
                    <input id="scoreSourceUrl" class="form-control form-control-sm" type="url" value="{esc(score_source_url)}" placeholder="{esc(tr(lang, 'score_source_ph'))}">
                    <div class="form-hint small mt-1">{tr(lang, "score_source_hint")}</div>
                  </div>
                  <div class="col-md-4">
                    <label class="form-check form-switch m-0">
                      <input class="form-check-input" type="checkbox" id="autoSortDaily" {'checked' if auto_sort_daily else ''} onchange="saveScoreSource()">
                      <span class="form-check-label small">{tr(lang, "auto_sort_daily")}</span>
                    </label>
                    <button class="btn btn-sm btn-outline-secondary mt-2" onclick="saveScoreSource()">{tr(lang, "save")}</button>
                  </div>
                </div>
              </div>
              <div id="orderList">{order_items}</div>
            </div>
          </section>

          <section class="oc-view" data-view="chats">
            <div class="card">
              <div class="card-header d-flex justify-content-between align-items-center">
                <h2 class="card-title">{tr(lang, "sessions_title")}</h2>
                <span class="text-muted small fw-semibold">{tr(lang, "sessions_badge", n=len(recent))}</span>
              </div>
              <div class="table-responsive">
                <table class="table table-vcenter table-hover card-table mb-0">
                  <thead><tr><th>{tr(lang, "col_chat")}</th><th>{tr(lang, "col_active_model")}</th><th>{tr(lang, "col_last_activity")}</th></tr></thead>
                  <tbody>{sess_rows or f'<tr><td colspan="3" class="text-center text-secondary py-4">{tr(lang, "no_chat")}</td></tr>'}</tbody>
                </table>
              </div>
            </div>
          </section>

          <section class="oc-view" data-view="api">
            <div class="row g-3">
              <div class="col-lg-7">
                <div class="card">
                  <div class="card-body">
                    <h2 class="card-title">{tr(lang, "api_title")}</h2>
                    <p class="text-secondary small mb-3">{tr(lang, "api_desc")}</p>
                    <div class="mb-2">
                      <label class="form-label" for="apiBase">{tr(lang, "api_base_url")}</label>
                      <input class="form-control" id="apiBase" type="url" autocomplete="off" spellcheck="false" placeholder="{esc(tr(lang, 'api_base_ph'))}">
                    </div>
                    <div class="mb-3">
                      <label class="form-label" for="apiKey">{tr(lang, "api_key")}</label>
                      <input class="form-control font-mono" id="apiKey" type="password" autocomplete="off" spellcheck="false" placeholder="{esc(tr(lang, 'api_key_ph'))}">
                    </div>
                    <div class="d-flex gap-2 flex-wrap mb-3">
                      <button type="button" class="btn btn-outline-secondary btn-sm" id="apiFetchBtn" onclick="apiProbe()">{ICO_SYNC}{tr(lang, "api_fetch")}</button>
                    </div>
                    <div class="mb-2">
                      <label class="form-label" for="apiModel">{tr(lang, "api_models")}</label>
                      <select class="form-select" id="apiModel"></select>
                      <div class="form-hint small text-secondary">{tr(lang, "api_models_hint")}</div>
                    </div>
                    <div class="mb-3">
                      <label class="form-label" for="apiManual">{tr(lang, "api_manual")}</label>
                      <input class="form-control font-mono" id="apiManual" type="text" autocomplete="off" spellcheck="false" placeholder="{esc(tr(lang, 'api_manual_ph'))}">
                    </div>
                    <div class="row g-2 mb-3">
                      <div class="col-sm-6">
                        <label class="form-label" for="apiProv">{tr(lang, "api_provider")}</label>
                        <input class="form-control font-mono" id="apiProv" type="text" autocomplete="off" spellcheck="false">
                      </div>
                      <div class="col-sm-6">
                        <label class="form-label" for="apiProvName">{tr(lang, "api_provider_name")}</label>
                        <input class="form-control" id="apiProvName" type="text" autocomplete="off">
                      </div>
                      <div class="col-12"><div class="form-hint small text-secondary">{tr(lang, "api_provider_hint")}</div></div>
                    </div>
                    <div class="d-flex align-items-center gap-2 flex-wrap">
                      <button type="button" class="btn btn-primary btn-sm" id="apiSaveBtn" onclick="apiSave()">{tr(lang, "api_save")}</button>
                      <span id="apiStatus" class="small text-secondary" role="status" aria-live="polite"></span>
                    </div>
                    <p class="small text-secondary mt-3 mb-0">{tr(lang, "api_working_note")}</p>
                    <div id="apiDiagHost"></div>
                  </div>
                </div>
              </div>
              <div class="col-lg-5">
                <div class="card">
                  <div class="card-body">
                    <h3 class="card-title" style="font-size:15px">{tr(lang, "api_list_title")}</h3>
                    <div id="apiListEmpty" class="small text-secondary">{tr(lang, "api_list_empty")}</div>
                    <div id="apiList" class="d-flex flex-column gap-2"></div>
                  </div>
                </div>
              </div>
            </div>
          </section>

          <section class="oc-view" data-view="about">
            <div class="row g-3">
              <div class="col-lg-8">
                <div class="card">
                  <div class="card-body">
                    <div class="d-flex align-items-center gap-3 mb-3">
                      <span class="oc-brand-mark" style="width:40px;height:40px;font-size:15px" aria-hidden="true">OC</span>
                      <div>
                        <h2 class="card-title mb-0">{tr(lang, "brand")} {tr(lang, "brand_sub")}</h2>
                        <div class="text-secondary small">v{APP_VERSION} · {tr(lang, "about_title")}</div>
                      </div>
                    </div>
                    <p class="text-secondary mb-3">{tr(lang, "about_desc")}</p>
                    <div class="oc-update-row"><span>{tr(lang, "about_version")}</span><b>v{APP_VERSION}</b></div>
                    <div class="oc-update-row"><span>{tr(lang, "about_platform")}</span><b id="aboutPlatform">—</b></div>
                    <p class="small text-secondary mt-3 mb-3">{tr(lang, "about_update_hint")}</p>
                    <div class="d-flex gap-2 flex-wrap">
                      <button class="btn btn-primary btn-sm" id="updBtn" onclick="openUpdate()">{ICO_SYNC}{tr(lang, "about_update_btn")}</button>
                      <a class="btn btn-outline-secondary btn-sm" href="https://github.com/balyiyen/opencode-failover-dashboard" target="_blank" rel="noopener">{tr(lang, "about_source")}</a>
                      <a class="btn btn-outline-secondary btn-sm" href="{TELEGRAM_URL}" target="_blank" rel="noopener">{ICO_TG}{tr(lang, "telegram")}</a>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>
        </main>

        <footer class="oc-footer">
          <span>{tr(lang, "footer", models=len(models), providers=len(grouped), ok=counts.get('ok',0), quota=counts.get('quota',0), chats=len(recent))} · {tr(lang, "no_api_before_error")} · v{APP_VERSION}</span>
          <div class="d-flex gap-2 flex-wrap">
            <a class="btn btn-sm btn-outline-secondary" href="{TELEGRAM_URL}" target="_blank" rel="noopener">{ICO_TG}{tr(lang, "telegram")}</a>
          </div>
        </footer>
      </div>
    </div>

    <div id="updateModal" class="oc-modal" role="dialog" aria-modal="true" aria-labelledby="updateModalTitle" onclick="if(event.target===this)closeUpdate()">
      <div class="oc-modal-box" style="text-align:left;max-width:440px">
        <h2 id="updateModalTitle" class="h3 mb-1">{tr(lang, "update_title")}</h2>
        <div class="oc-update-row"><span>{tr(lang, "update_current")}</span><b id="updCurrent">v{APP_VERSION}</b></div>
        <div class="oc-update-row"><span>{tr(lang, "update_latest_v")}</span><b id="updLatest">—</b></div>
        <div class="form-check form-switch mt-3 mb-0">
          <input class="form-check-input" type="checkbox" id="updAuto" checked onchange="setAutoUpdate(this.checked)">
          <label class="form-check-label small" for="updAuto">{tr(lang, "update_auto_label")}</label>
        </div>
        <p class="small text-secondary" style="margin:4px 0 10px">{tr(lang, "update_auto_hint")}</p>
        <div id="updProgressWrap" style="display:none;margin:12px 0">
          <div class="progress" style="height:8px"><div id="updProgress" class="progress-bar" style="width:0%"></div></div>
        </div>
        <p id="updMsg" class="small text-secondary" style="margin:12px 0 14px"></p>
        <div class="d-flex gap-2 justify-content-center flex-wrap">
          <button id="updApplyBtn" type="button" class="btn btn-primary btn-sm" style="display:none" onclick="runUpdate()">{tr(lang, "update_now")}</button>
          <button id="updPhoneBtn" type="button" class="btn btn-primary btn-sm" style="display:none" onclick="runPhoneUpdate()">{tr(lang, "update_phone_now")}</button>
          <a id="updDlExe" class="btn btn-outline-secondary btn-sm" style="display:none" target="_blank" rel="noopener">{tr(lang, "update_dl_exe")}</a>
          <a id="updDlApk" class="btn btn-outline-secondary btn-sm" style="display:none" target="_blank" rel="noopener">{tr(lang, "update_dl_apk")}</a>
          <button type="button" class="btn btn-outline-secondary btn-sm" onclick="closeUpdate()">{tr(lang, "close")}</button>
        </div>
        <p id="updPhoneGuide" class="small text-secondary" style="display:none;margin:12px 0 0;padding:8px 10px;border:1px solid var(--tblr-border-color);border-radius:8px;background:var(--tblr-bg-surface-secondary)">{tr(lang, "update_phone_guide")}</p>
      </div>
    </div>

    <div id="phoneModal" class="oc-modal" role="dialog" aria-modal="true" aria-labelledby="phoneModalTitle" onclick="if(event.target===this)closePhone()">
      <div class="oc-modal-box">
        <h2 id="phoneModalTitle" class="h3 mb-1">{tr(lang, "phone_title")}</h2>
        <p class="text-secondary small mb-3">{tr(lang, "phone_hint")}</p>
        <img src="/qr.png" width="200" height="200" alt="QR">
        <code id="phoneUrl">{esc(lan_url())}</code>
        <div class="d-flex gap-2 justify-content-center">
          <button class="btn btn-primary btn-sm" onclick="copyPhoneUrl(this)">{tr(lang, "copy")}</button>
          <button class="btn btn-outline-secondary btn-sm" onclick="closePhone()">{tr(lang, "close")}</button>
        </div>
        {f'''<div class="mt-3 pt-3 border-top">
          <div class="small text-secondary mb-2">{tr(lang, "phone_tailscale")}</div>
          <img src="/qr.png?u=ts" width="170" height="170" alt="QR">
          <code id="phoneTailscaleUrl">{esc(od.tailscale_url())}</code>
          <div class="mt-2"><button class="btn btn-outline-secondary btn-sm" data-target="phoneTailscaleUrl" onclick="copyPhoneUrl(this)">{tr(lang, "copy")}</button></div>
        </div>''' if od.tailscale_url() and od.tailscale_url() != lan_url() else ''}
        <div id="phoneTunnelBox" class="mt-3 pt-3 border-top">
          <div class="small text-secondary mb-2">{tr(lang, "phone_tunnel")}</div>
          <div id="phoneTunnelState" class="small text-secondary mb-2">{tr(lang, "phone_tunnel_connecting")}</div>
          <img id="phoneTunnelQr" src="/qr.png?u=tunnel" width="170" height="170" alt="QR" style="display:none">
          <code id="phoneTunnelUrl" style="display:none"></code>
          <div class="mt-2 oc-tunnel-copy" style="display:none"><button class="btn btn-outline-secondary btn-sm" data-target="phoneTunnelUrl" onclick="copyPhoneUrl(this)">{tr(lang, "copy")}</button></div>
        </div>
      </div>
    </div>
    <div id="toast" role="status" aria-live="polite"><span id="toastText"></span><button onclick="closeToast()" aria-label="{esc(tr(lang, 'close'))}">✕</button></div>
    <script>const LANG={json.dumps(lang)};const T={json.dumps(js_strings, ensure_ascii=False)};</script>
    <script>{JS}</script>
    <script defer src="https://cdn.jsdelivr.net/npm/@tabler/core@1.2.0/dist/js/tabler.min.js"></script>
    </body></html>"""
    return html.encode("utf-8")
