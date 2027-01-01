package com.balyiyen.opencedashboard;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.text.InputType;
import android.view.Menu;
import android.view.MenuItem;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.HttpURLConnection;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.net.URL;
import java.util.ArrayList;
import java.util.Enumeration;
import java.util.List;
import java.util.concurrent.CompletionService;
import java.util.concurrent.ExecutorCompletionService;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;

/** PC'de calisan OpenCode panelini telefonunda tam ekran acan minimal WebView uygulamasi. */
public class MainActivity extends Activity {
    private static final String PREFS = "ocd";
    private static final String KEY_URL = "url";
    private static final String KEY_REMOTE = "remote_url";
    private static final String DEFAULT_URL = "http://192.168.1.130:8089";
    private static final int PANEL_PORT = 8089;

    private WebView web;
    private SharedPreferences prefs;
    private File pendingApk;
    private boolean apkBusy;
    private boolean discovering;
    private String lastAutoFailedHost = "";
    private static final String KEY_AUTO_UPD_VER = "auto_upd_ver";
    private static final String KEY_AUTO_UPD_TIME = "auto_upd_time";
    private static final String RELEASE_API =
            "https://api.github.com/repos/balyiyen/opencode-failover-dashboard/releases/latest";

    private String currentUrl = "";
    private boolean pageLoaded;
    private Runnable loadTimeout;
    private boolean updateCheckBusy;
    private AlertDialog updateStatusDialog;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        prefs = getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        web = new WebView(this);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        // device-width meta etiketi dogru uygulansin; overview mode dokunma
        // koordinatlarini kaydirip menulerin tepki vermemesine yol acabiliyor.
        s.setUseWideViewPort(true);
        s.setLoadWithOverviewMode(false);
        s.setBuiltInZoomControls(false);
        s.setSupportZoom(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setJavaScriptCanOpenWindowsAutomatically(true);
        s.setSupportMultipleWindows(false);

        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if (u == null) {
                    return false;
                }
                // Panelin kendi adresi WebView icinde kalsin; digerleri tarayicida acilsin.
                if (isSameServer(u)) {
                    return false;
                }
                openExternal(u);
                return true;
            }

            @Override
            public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request != null && request.isForMainFrame()) {
                    String failed = request.getUrl() != null ? request.getUrl().toString() : "";
                    handleLoadFailure(failed);
                }
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                if (url == null || currentUrl.isEmpty()) {
                    return;
                }
                try {
                    String h1 = Uri.parse(url).getHost();
                    String h2 = Uri.parse(currentUrl).getHost();
                    if (h1 != null && h1.equalsIgnoreCase(h2)) {
                        pageLoaded = true;
                        clearLoadTimeout();
                    }
                } catch (Exception ignored) {
                }
            }
        });
        web.addJavascriptInterface(new Bridge(), "Android");
        loadInitial();
        // Panel acilmasa bile uygulama kendini GitHub surumlerinden guncelleyebilir.
        mainHandler.postDelayed(() -> checkUpdateFlow(true), 1800);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (updateStatusDialog != null) {
            try {
                updateStatusDialog.dismiss();
            } catch (Exception ignored) {
            }
            updateStatusDialog = null;
        }
        // Kullanici "bilinmeyen kaynak" iznini verip geri donduyse kurulumu ac.
        if (pendingApk != null && pendingApk.exists() && canInstallPackages()) {
            File apk = pendingApk;
            pendingApk = null;
            launchInstaller(apk);
        }
    }

    private class Bridge {
        @JavascriptInterface
        public String getVersion() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (Exception e) {
                return "";
            }
        }

        @JavascriptInterface
        public void checkForUpdate() {
            runOnUiThread(() -> checkUpdateFlow(false));
        }

        @JavascriptInterface
        public void showAddressGuide() {
            runOnUiThread(() -> MainActivity.this.showAddressGuide());
        }

        @JavascriptInterface
        public void saveRemoteUrl(final String url) {
            try {
                if (url == null) {
                    return;
                }
                Uri u = Uri.parse(url);
                String host = u.getHost();
                String scheme = u.getScheme();
                if (host != null && host.endsWith(".opentunnel.xyz")
                        && ("https".equalsIgnoreCase(scheme) || "http".equalsIgnoreCase(scheme))) {
                    if (!url.equals(prefs.getString(KEY_REMOTE, ""))) {
                        prefs.edit().putString(KEY_REMOTE, url).apply();
                    }
                }
            } catch (Exception ignored) {
            }
        }

        @JavascriptInterface
        public void installApk(final String url) {
            runOnUiThread(() -> {
                if (url == null || !(url.startsWith("https://") || url.startsWith("http://"))) {
                    notifyWeb("error", 0, "invalid_url");
                    return;
                }
                if (apkBusy) {
                    return;
                }
                apkBusy = true;
                downloadApk(url);
            });
        }
    }

    private void notifyWeb(final String state, final int percent, final String msg) {
        runOnUiThread(() -> {
            if (web != null) {
                String js = "window.__androidUpdateState&&window.__androidUpdateState("
                        + JSONObject.quote(state) + "," + percent + ","
                        + JSONObject.quote(msg == null ? "" : msg) + ")";
                web.evaluateJavascript(js, null);
            }
            if (updateStatusDialog != null) {
                String text = null;
                if ("downloading".equals(state)) {
                    text = "Yeni sürüm indiriliyor… %" + percent
                            + "\n\nİndirme bitince ekranın altında Android'in kendi kurulum penceresi açılacak. "
                            + "Oradaki 'Güncelle' (veya 'Yükle') düğmesine basın.";
                } else if ("downloaded".equals(state)) {
                    text = "APK indirildi; ekranın altında Android'in kendi kurulum penceresi açılıyor…";
                } else if ("installing".equals(state)) {
                    text = "Ekranın altında Android'in kendi kurulum penceresi açıldı.\n\n"
                            + "Güncellemek için oradaki 'Güncelle' (veya 'Yükle') düğmesine basın. "
                            + "Kurulum bitince uygulama yeniden açılacak.";
                } else if ("error".equals(state)) {
                    text = "Güncelleme hatası: " + (msg == null ? "" : msg);
                }
                if (text != null) {
                    try {
                        updateStatusDialog.setMessage(text);
                    } catch (Exception ignored) {
                    }
                }
            }
        });
    }

    private void downloadApk(final String url) {
        notifyWeb("downloading", 0, "");
        new Thread(() -> {
            HttpURLConnection conn = null;
            try {
                String current = url;
                int code = 0;
                for (int hop = 0; hop < 6; hop++) {
                    URL u = new URL(current);
                    if (!"https".equalsIgnoreCase(u.getProtocol())
                            && !"http".equalsIgnoreCase(u.getProtocol())) {
                        throw new IllegalStateException("bad_url");
                    }
                    conn = (HttpURLConnection) u.openConnection();
                    conn.setInstanceFollowRedirects(false);
                    conn.setConnectTimeout(15000);
                    conn.setReadTimeout(60000);
                    conn.setRequestProperty("User-Agent", "opencode-dashboard");
                    code = conn.getResponseCode();
                    if (code == 301 || code == 302 || code == 303 || code == 307 || code == 308) {
                        String loc = conn.getHeaderField("Location");
                        conn.disconnect();
                        conn = null;
                        if (loc == null || loc.isEmpty()) {
                            throw new IllegalStateException("redirect");
                        }
                        current = new URL(new URL(current), loc).toString();
                        continue;
                    }
                    break;
                }
                if (conn == null || code != 200) {
                    throw new IllegalStateException("http_" + code);
                }
                int total = conn.getContentLength();
                File dir = new File(getFilesDir(), "apk");
                if (!dir.exists() && !dir.mkdirs()) {
                    throw new IllegalStateException("storage");
                }
                File out = new File(dir, "OpenCode.Panel.apk");
                File tmp = new File(dir, "OpenCode.Panel.apk.part");
                try (InputStream in = conn.getInputStream();
                     FileOutputStream fos = new FileOutputStream(tmp)) {
                    byte[] buf = new byte[65536];
                    int got = 0;
                    int lastPct = -1;
                    int n;
                    while ((n = in.read(buf)) > 0) {
                        fos.write(buf, 0, n);
                        got += n;
                        if (total > 0) {
                            int pct = (int) Math.min(99, got * 100L / total);
                            if (pct != lastPct) {
                                lastPct = pct;
                                notifyWeb("downloading", pct, "");
                            }
                        }
                    }
                    if (got < 1000) {
                        throw new IllegalStateException("too_small");
                    }
                }
                if (tmp.length() > 0) {
                    if (out.exists()) {
                        //noinspection ResultOfMethodCallIgnored
                        out.delete();
                    }
                    if (!tmp.renameTo(out)) {
                        throw new IllegalStateException("rename");
                    }
                }
                apkBusy = false;
                notifyWeb("downloaded", 100, "");
                runOnUiThread(() -> {
                    if (!canInstallPackages()) {
                        pendingApk = out;
                        if (updateStatusDialog != null) {
                            try {
                                updateStatusDialog.setMessage("Android izin ekranı açıldı.\n\n"
                                        + "'Bu kaynaktan izin ver' seçeneğini açıp geri dönün; "
                                        + "kurulum penceresi otomatik açılacak.");
                            } catch (Exception ignored) {
                            }
                        }
                        Toast.makeText(this, "İzin ekranı: 'Bu kaynaktan izin ver'i açıp geri dönün",
                                Toast.LENGTH_LONG).show();
                        try {
                            Intent i = new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                    Uri.parse("package:" + getPackageName()));
                            startActivity(i);
                        } catch (Exception e) {
                            notifyWeb("error", 0, "settings");
                        }
                    } else {
                        launchInstaller(out);
                    }
                });
            } catch (Exception e) {
                apkBusy = false;
                notifyWeb("error", 0, String.valueOf(e.getMessage()));
            } finally {
                if (conn != null) {
                    conn.disconnect();
                }
            }
        }).start();
    }

    private boolean canInstallPackages() {
        if (Build.VERSION.SDK_INT >= 26) {
            try {
                return getPackageManager().canRequestPackageInstalls();
            } catch (Exception e) {
                return true;
            }
        }
        return true;
    }

    private void launchInstaller(File apk) {
        try {
            Uri uri = Uri.parse("content://" + getPackageName() + ".apk/" + apk.getName());
            Intent i = new Intent(Intent.ACTION_VIEW);
            i.setDataAndType(uri, "application/vnd.android.package-archive");
            i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(i);
            notifyWeb("installing", 100, "");
        } catch (Exception e) {
            notifyWeb("error", 0, String.valueOf(e.getMessage()));
        }
    }

    private boolean isSameServer(Uri u) {
        try {
            if (u.getHost() == null) {
                return false;
            }
            for (String key : new String[]{KEY_URL, KEY_REMOTE}) {
                Uri base = Uri.parse(prefs.getString(key, ""));
                if (base.getHost() != null && u.getHost().equals(base.getHost())
                        && u.getPort() == base.getPort()) {
                    return true;
                }
            }
            if (!currentUrl.isEmpty()) {
                Uri cur = Uri.parse(currentUrl);
                if (cur.getHost() != null && u.getHost().equals(cur.getHost())) {
                    return true;
                }
            }
        } catch (Exception ignored) {
        }
        return false;
    }

    private void loadInitial() {
        String url = prefs.getString(KEY_URL, "");
        String remote = prefs.getString(KEY_REMOTE, "");
        if (url.isEmpty() && remote.isEmpty()) {
            if (onCellular()) {
                showAddressNeeded();
            } else {
                discoverServer(true);
            }
            return;
        }
        if (url.isEmpty()) {
            url = remote;
        }
        String host = "";
        try {
            host = Uri.parse(url).getHost();
        } catch (Exception ignored) {
        }
        boolean local = isLocalOrTailscaleHost(host);
        if (local && onCellular()) {
            if (!remote.isEmpty()) {
                // Mobil veride yerel adres (Wi-Fi IP) calismaz; kayitli OpenTunnel adresine gec.
                loadWithWatch(remote);
            } else {
                // Bosa white screen bekleme; kullaniciya ne yapmasi gerektigini hemen soyle.
                showMobileNeedsRemote(url);
            }
            return;
        }
        loadWithWatch(url);
    }

    private void loadWithWatch(String url) {
        if (url == null || url.isEmpty()) {
            return;
        }
        clearLoadTimeout();
        currentUrl = url;
        pageLoaded = false;
        lastAutoFailedHost = "";
        web.loadUrl(url);
        final String target = url;
        loadTimeout = () -> {
            if (!pageLoaded && target.equals(currentUrl)) {
                handleLoadFailure(target);
            }
        };
        mainHandler.postDelayed(loadTimeout, onCellular() ? 12000 : 7000);
    }

    private void clearLoadTimeout() {
        if (loadTimeout != null) {
            mainHandler.removeCallbacks(loadTimeout);
            loadTimeout = null;
        }
    }

    private void handleLoadFailure(String failed) {
        if (failed == null || failed.isEmpty()) {
            return;
        }
        String host = "";
        try {
            host = Uri.parse(failed).getHost();
        } catch (Exception ignored) {
        }
        if (host == null) {
            host = "";
        }
        // Eski bir yuklemenin gec gelen hatasiysa yok say.
        if (!currentUrl.isEmpty()) {
            try {
                String curHost = Uri.parse(currentUrl).getHost();
                if (curHost != null && !host.isEmpty() && !curHost.equalsIgnoreCase(host)) {
                    return;
                }
            } catch (Exception ignored) {
            }
        }
        if (!host.isEmpty() && host.equals(lastAutoFailedHost)) {
            return;
        }
        lastAutoFailedHost = host;
        clearLoadTimeout();
        String remote = prefs.getString(KEY_REMOTE, "");
        boolean isRemote = !remote.isEmpty() && remote.equals(failed);
        if (!isRemote && !remote.isEmpty()) {
            // Yerel/Tailscale adres ulasilamadi; kayitli OpenTunnel adresini dene.
            currentUrl = remote;
            pageLoaded = false;
            web.loadUrl(remote);
            final String target = remote;
            loadTimeout = () -> {
                if (!pageLoaded && target.equals(currentUrl)) {
                    showConnectError(target, false);
                }
            };
            mainHandler.postDelayed(loadTimeout, 12000);
            return;
        }
        if (isRemote) {
            showConnectError(failed, false);
        } else if (isLocalOrTailscaleHost(host)) {
            if (onCellular()) {
                showConnectError(failed, true);
            } else {
                // Yerel adres degismis olabilir (DHCP): ayni agda paneli otomatik ara.
                discoverServer(true);
            }
        } else {
            showConnectError(failed, false);
        }
    }

    private boolean onCellular() {
        try {
            ConnectivityManager cm = (ConnectivityManager) getSystemService(Context.CONNECTIVITY_SERVICE);
            if (cm == null) {
                return false;
            }
            Network n = cm.getActiveNetwork();
            if (n == null) {
                return false;
            }
            NetworkCapabilities c = cm.getNetworkCapabilities(n);
            if (c == null) {
                return false;
            }
            return c.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)
                    && !c.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)
                    && !c.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET)
                    && !c.hasTransport(NetworkCapabilities.TRANSPORT_VPN);
        } catch (Exception e) {
            return false;
        }
    }

    private String infoPage(String title, String message) {
        return "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                + "<body style='font-family:sans-serif;padding:28px;color:#333'>"
                + "<h2 style='font-size:20px'>" + title + "</h2>"
                + "<p style='color:#666'>" + message + "</p>"
                + "<div style='display:flex;gap:10px;flex-wrap:wrap;margin-top:18px'>"
                + "<button onclick=\"Android.showAddressGuide()\" style=\"padding:9px 14px;border:1px solid #cbd5e1;border-radius:8px;background:#fff;color:#334155\">Adres nasıl alınır?</button>"
                + "<button onclick=\"Android.checkForUpdate()\" style=\"padding:9px 14px;border:0;border-radius:8px;background:#ea580c;color:#fff\">Uygulamayı güncelle</button>"
                + "</div></body></html>";
    }

    private String currentAppVersion() {
        try {
            String v = getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            return v == null ? "" : v;
        } catch (Exception e) {
            return "";
        }
    }

    private static int cmpVer(String a, String b) {
        String[] x = (a == null ? "" : a).replaceFirst("^[vV]", "").split("[.\\-+]");
        String[] y = (b == null ? "" : b).replaceFirst("^[vV]", "").split("[.\\-+]");
        int n = Math.max(Math.max(x.length, y.length), 4);
        for (int i = 0; i < n; i++) {
            int xi = i < x.length ? parseIntSafe(x[i]) : 0;
            int yi = i < y.length ? parseIntSafe(y[i]) : 0;
            if (xi != yi) {
                return xi > yi ? 1 : -1;
            }
        }
        return 0;
    }

    private static int parseIntSafe(String s) {
        try {
            int i = 0;
            while (i < s.length() && Character.isDigit(s.charAt(i))) {
                i++;
            }
            return i == 0 ? 0 : Integer.parseInt(s.substring(0, i));
        } catch (Exception e) {
            return 0;
        }
    }

    private void showUpdateStatus(String msg) {
        try {
            if (updateStatusDialog == null) {
                updateStatusDialog = new AlertDialog.Builder(this)
                        .setTitle("Uygulama güncelleme")
                        .setMessage(msg)
                        .setNegativeButton("Kapat", null)
                        .create();
                updateStatusDialog.setOnDismissListener(d -> updateStatusDialog = null);
            } else {
                updateStatusDialog.setMessage(msg);
            }
            if (!updateStatusDialog.isShowing()) {
                updateStatusDialog.show();
            }
        } catch (Exception ignored) {
        }
    }

    private void startNativeUpdate(final String url, final String version) {
        if (apkBusy) {
            return;
        }
        apkBusy = true;
        showUpdateStatus("v" + version + " indiriliyor… %0\n\nİndirme bitince ekranın altında Android'in kendi kurulum penceresi açılacak. "
                + "Oradaki 'Güncelle' (veya 'Yükle') düğmesine basın.");
        downloadApk(url);
    }

    private void checkUpdateFlow(final boolean auto) {
        if (updateCheckBusy) {
            return;
        }
        updateCheckBusy = true;
        new Thread(() -> {
            String tag = "";
            String apkUrl = "";
            String err = null;
            HttpURLConnection conn = null;
            try {
                URL u = new URL(RELEASE_API);
                conn = (HttpURLConnection) u.openConnection();
                conn.setConnectTimeout(12000);
                conn.setReadTimeout(15000);
                conn.setRequestProperty("User-Agent", "opencode-dashboard-android");
                conn.setRequestProperty("Accept", "application/vnd.github+json");
                int code = conn.getResponseCode();
                if (code != 200) {
                    throw new IllegalStateException("http_" + code);
                }
                StringBuilder sb = new StringBuilder();
                try (BufferedReader br = new BufferedReader(
                        new InputStreamReader(conn.getInputStream(), "utf-8"))) {
                    char[] buf = new char[2048];
                    int n;
                    while ((n = br.read(buf)) > 0) {
                        sb.append(buf, 0, n);
                        if (sb.length() > 500000) {
                            break;
                        }
                    }
                }
                JSONObject j = new JSONObject(sb.toString());
                tag = j.optString("tag_name", "");
                JSONArray assets = j.optJSONArray("assets");
                if (assets != null) {
                    for (int i = 0; i < assets.length(); i++) {
                        JSONObject a = assets.getJSONObject(i);
                        String name = a.optString("name", "");
                        String dl = a.optString("browser_download_url", "");
                        if (name.startsWith("OpenCode.Panel-") && name.endsWith(".apk") && !dl.isEmpty()) {
                            apkUrl = dl;
                            break;
                        }
                    }
                }
            } catch (Exception e) {
                err = e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage();
            } finally {
                if (conn != null) {
                    conn.disconnect();
                }
            }
            final String ftag = tag;
            final String furl = apkUrl;
            final String ferr = err;
            runOnUiThread(() -> {
                updateCheckBusy = false;
                if (ferr != null || ftag.isEmpty() || furl.isEmpty()) {
                    if (!auto) {
                        Toast.makeText(this, "Güncelleme kontrol edilemedi" + (ferr == null ? "" : ": " + ferr),
                                Toast.LENGTH_LONG).show();
                    }
                    return;
                }
                String latest = ftag.startsWith("v") || ftag.startsWith("V") ? ftag.substring(1) : ftag;
                String cur = currentAppVersion();
                if (cmpVer(latest, cur) <= 0) {
                    if (!auto) {
                        Toast.makeText(this, "Güncel sürüm: v" + cur, Toast.LENGTH_SHORT).show();
                    }
                    return;
                }
                long now = System.currentTimeMillis();
                if (auto) {
                    String seen = prefs.getString(KEY_AUTO_UPD_VER, "");
                    long ts = prefs.getLong(KEY_AUTO_UPD_TIME, 0L);
                    if (latest.equals(seen) && now - ts < 12L * 3600L * 1000L) {
                        return;
                    }
                    prefs.edit().putString(KEY_AUTO_UPD_VER, latest).putLong(KEY_AUTO_UPD_TIME, now).apply();
                    startNativeUpdate(furl, latest);
                } else {
                    new AlertDialog.Builder(this)
                            .setTitle("Uygulama güncelleme")
                            .setMessage("Yeni sürüm hazır: v" + latest + " (mevcut: v" + cur
                                    + "). APK indirilip ekranın altında Android'in kendi kurulum penceresi açılsın mı?\n\n"
                                    + "Açılan pencerede 'Güncelle' (veya 'Yükle') düğmesine basmanız yeterlidir.")
                            .setPositiveButton("Güncelle", (d, w) -> startNativeUpdate(furl, latest))
                            .setNegativeButton("Sonra", null)
                            .show();
                }
            });
        }).start();
    }

    private void showAddressGuide() {
        new AlertDialog.Builder(this)
                .setTitle("Adres nasıl alınır?")
                .setMessage("Uzak bağlantı adresi panel sahibinden alınır:\n\n"
                        + "1) Panel sahibi bilgisayarda dashboard'u açar.\n"
                        + "2) Üstteki telefon/QR simgesine (Telefonda aç) basar.\n"
                        + "3) 'İnternetten bağlan (OpenTunnel...)' bölümündeki adresi kopyalar.\n"
                        + "4) Size gelen adresi burada 'Adresi gir' penceresine yapıştırıp Bağlan'a basarsınız.\n\n"
                        + "Adres https://...opentunnel.xyz/?k=... biçimindedir. Bir kez girilir, sonra hatırlanır. "
                        + "Aynı Wi-Fi'deyseniz panel otomatik bulunur ve adres kendiliğinden kaydedilir.")
                .setPositiveButton("Adresi gir", (d, w) -> askUrl(prefs.getString(KEY_REMOTE, ""), true))
                .setNegativeButton("Kapat", null)
                .show();
    }

    private void showAddressNeeded() {
        web.loadDataWithBaseURL(null,
                infoPage("Sunucu adresi gerekli",
                        "Uzak panel adresini yapistirin (https://...opentunnel.xyz/?k=...). "
                                + "Ayni Wi-Fi agindaysaniz panel otomatik bulunur."),
                "text/html", "utf-8", null);
        if (isFinishing()) {
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle("Sunucu adresi gerekli")
                .setMessage("Uzak panel adresini yapistirin (https://...opentunnel.xyz/?k=...). "
                        + "Adresi panel sahibinden isteyin; 'Adres nasıl alınır?' rehberine bakabilirsiniz. "
                        + "Ayni Wi-Fi agindaysaniz panel otomatik bulunur.")
                .setPositiveButton("Adresi gir", (d, w) -> askUrl(prefs.getString(KEY_REMOTE, ""), true))
                .setNeutralButton("Adres nasıl alınır?", (d, w) -> showAddressGuide())
                .setNegativeButton("Wi-Fi'de ara", (d, w) -> discoverServer(true))
                .setCancelable(true)
                .show();
    }

    private void showMobileNeedsRemote(final String localUrl) {
        web.loadDataWithBaseURL(null,
                infoPage("Mobil veri icin uzak adres gerekli",
                        "Mobil veride Wi-Fi adresine ulasilamaz. Wi-Fi'ye baglanip paneli bir kez acin; "
                                + "uzak adres otomatik kaydedilir. Ya da panelin telefon modalindeki "
                                + "OpenTunnel adresini 'Adresi gir' ile yapistirin."),
                "text/html", "utf-8", null);
        if (isFinishing()) {
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle("Mobil veri icin uzak adres gerekli")
                .setMessage("Wi-Fi'ye baglanip paneli bir kez acin; uzak adres otomatik kaydedilir. "
                        + "Ya da panel sahibinden OpenTunnel adresini isteyip 'Adresi gir' ile yapistirin.")
                .setPositiveButton("Adresi gir", (d, w) -> askUrl("", false))
                .setNeutralButton("Adres nasıl alınır?", (d, w) -> showAddressGuide())
                .setNegativeButton("Tekrar dene", (d, w) -> loadWithWatch(localUrl))
                .setCancelable(true)
                .show();
    }

    private void showConnectError(final String failedUrl, final boolean cellular) {
        if (isFinishing() || discovering) {
            return;
        }
        String message = cellular
                ? "Mobil veride yerel adrese ulasilamadi. Wi-Fi'ye baglanip paneli bir kez acin ya da "
                + "OpenTunnel (https://...opentunnel.xyz) adresini yapistirin."
                : "Adres: " + failedUrl + "\n\nSunucuda panel acik ve internet baglantisi var mi? "
                + "Uzak sunucu icin adresi kontrol et.";
        new AlertDialog.Builder(this)
                .setTitle("Sunucuya ulasilamadi")
                .setMessage(message)
                .setPositiveButton("Tekrar dene", (d, w) -> {
                    lastAutoFailedHost = "";
                    loadWithWatch(failedUrl);
                })
                .setNeutralButton("Adresi degistir", (d, w) -> askUrl(failedUrl, false))
                .setNegativeButton("Kapat", null)
                .show();
    }

    private void openExternal(Uri u) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, u));
        } catch (Exception ignored) {
        }
    }

    private boolean isLocalOrTailscaleHost(String host) {
        if (host == null || host.isEmpty() || host.endsWith(".local")) {
            return true;
        }
        String[] p = host.split("\\.");
        if (p.length != 4) {
            return false;
        }
        try {
            int a = Integer.parseInt(p[0]);
            int b = Integer.parseInt(p[1]);
            if (a == 10 || (a == 192 && b == 168) || (a == 172 && b >= 16 && b <= 31)) {
                return true;
            }
            return a == 100 && b >= 64 && b <= 127;
        } catch (Exception e) {
            return false;
        }
    }

    private boolean isPrivateV4(InetAddress a) {
        if (!(a instanceof Inet4Address)) {
            return false;
        }
        if (a.isSiteLocalAddress()) {
            return true;
        }
        byte[] b = a.getAddress();
        int first = b[0] & 0xff;
        int second = b[1] & 0xff;
        return first == 100 && second >= 64 && second <= 127;
    }

    private void discoverServer(final boolean auto) {
        if (discovering) {
            return;
        }
        discovering = true;
        clearLoadTimeout();
        if (auto) {
            web.loadDataWithBaseURL(null,
                    infoPage("Sunucu aranıyor…",
                            "OpenCode paneli aynı Wi-Fi ağında veya Tailscale üzerinde aranıyor. Birkaç saniye sürebilir."),
                    "text/html", "utf-8", null);
        }
        new Thread(() -> {
            String found = findServerOnLan();
            runOnUiThread(() -> {
                discovering = false;
                if (found != null) {
                    prefs.edit().putString(KEY_URL, found).apply();
                    lastAutoFailedHost = "";
                    loadWithWatch(found);
                    return;
                }
                if (!auto) {
                    Toast.makeText(this, "Sunucu bulunamadı", Toast.LENGTH_SHORT).show();
                    return;
                }
                String remote = prefs.getString(KEY_REMOTE, "");
                if (!remote.isEmpty()) {
                    lastAutoFailedHost = "";
                    loadWithWatch(remote);
                    return;
                }
                web.loadDataWithBaseURL(null,
                        infoPage("Sunucu bulunamadı",
                                "Sunucuda dashboard açık olmalı; telefon aynı Wi-Fi'de ya da Tailscale VPN açık olmalı. "
                                        + "Uzak bağlantı için OpenTunnel adresini 'Elle gir' ile yapıştırın."),
                        "text/html", "utf-8", null);
                new AlertDialog.Builder(this)
                        .setTitle("Sunucu bulunamadı")
                        .setMessage("Sunucuda dashboard açık olmalı; telefon aynı Wi-Fi'de ya da Tailscale VPN açık olmalı. "
                                + "Uzaktan bağlanmak için panel sahibinden OpenTunnel adresini (https://...opentunnel.xyz/?k=...) "
                                + "isteyip 'Elle gir' ile yapıştırın.")
                        .setPositiveButton("Elle gir", (d, w) -> askUrl(prefs.getString(KEY_URL, ""), false))
                        .setNeutralButton("Adres nasıl alınır?", (d, w) -> showAddressGuide())
                        .setNegativeButton("Tekrar dene", (d, w) -> discoverServer(true))
                        .setCancelable(false)
                        .show();
            });
        }).start();
    }

    private String findServerOnLan() {
        List<String> hosts = new ArrayList<>();
        try {
            String saved = Uri.parse(prefs.getString(KEY_URL, "")).getHost();
            if (saved != null && !saved.isEmpty()) {
                hosts.add(saved);
            }
        } catch (Exception ignored) {
        }
        try {
            Enumeration<NetworkInterface> ifs = NetworkInterface.getNetworkInterfaces();
            while (ifs != null && ifs.hasMoreElements()) {
                NetworkInterface ni = ifs.nextElement();
                if (!ni.isUp() || ni.isLoopback()) {
                    continue;
                }
                Enumeration<InetAddress> addrs = ni.getInetAddresses();
                while (addrs.hasMoreElements()) {
                    InetAddress a = addrs.nextElement();
                    if (isPrivateV4(a)) {
                        String ip = a.getHostAddress();
                        int cut = ip.lastIndexOf('.');
                        if (cut <= 0) {
                            continue;
                        }
                        String prefix = ip.substring(0, cut + 1);
                        for (int i = 1; i <= 254; i++) {
                            String h = prefix + i;
                            if (!hosts.contains(h)) {
                                hosts.add(h);
                            }
                        }
                    }
                }
            }
        } catch (Exception ignored) {
        }
        if (hosts.isEmpty()) {
            return null;
        }
        ExecutorService pool = Executors.newFixedThreadPool(64);
        CompletionService<String> done = new ExecutorCompletionService<>(pool);
        for (final String h : hosts) {
            done.submit(() -> probeServer(h) ? ("http://" + h + ":" + PANEL_PORT) : null);
        }
        String found = null;
        long deadline = System.currentTimeMillis() + 8000;
        try {
            for (int i = 0; i < hosts.size(); i++) {
                long left = deadline - System.currentTimeMillis();
                if (left <= 0) {
                    break;
                }
                Future<String> f = done.poll(left, TimeUnit.MILLISECONDS);
                if (f == null) {
                    break;
                }
                String r = f.get();
                if (r != null) {
                    found = r;
                    break;
                }
            }
        } catch (Exception ignored) {
        } finally {
            pool.shutdownNow();
        }
        return found;
    }

    private boolean probeServer(String host) {
        HttpURLConnection conn = null;
        try {
            URL u = new URL("http://" + host + ":" + PANEL_PORT + "/api/version");
            conn = (HttpURLConnection) u.openConnection();
            conn.setConnectTimeout(450);
            conn.setReadTimeout(800);
            conn.setUseCaches(false);
            conn.setRequestProperty("Connection", "close");
            if (conn.getResponseCode() != 200) {
                return false;
            }
            StringBuilder sb = new StringBuilder();
            try (BufferedReader br = new BufferedReader(
                    new InputStreamReader(conn.getInputStream(), "utf-8"))) {
                char[] buf = new char[512];
                int n;
                while ((n = br.read(buf)) > 0 && sb.length() < 2048) {
                    sb.append(buf, 0, n);
                }
            }
            JSONObject j = new JSONObject(sb.toString());
            if (!j.optBoolean("ok")) {
                return false;
            }
            String app = j.optString("app", "");
            if (!app.isEmpty()) {
                return "opencode-dashboard".equals(app);
            }
            return j.optString("version", "").length() > 0;
        } catch (Exception e) {
            return false;
        } finally {
            if (conn != null) {
                conn.disconnect();
            }
        }
    }

    private void askUrl(String current, boolean first) {
        final EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        input.setText(current);
        if (current == null || current.isEmpty()) {
            try {
                ClipboardManager cm = (ClipboardManager) getSystemService(Context.CLIPBOARD_SERVICE);
                if (cm != null && cm.hasPrimaryClip()) {
                    ClipData clip = cm.getPrimaryClip();
                    if (clip != null && clip.getItemCount() > 0) {
                        CharSequence text = clip.getItemAt(0).coerceToText(this);
                        String s = text == null ? "" : text.toString().trim();
                        if (s.startsWith("https://") || s.startsWith("http://")) {
                            input.setText(s);
                        }
                    }
                }
            } catch (Exception ignored) {
            }
        }
        new AlertDialog.Builder(this)
                .setTitle(first ? "OpenCode panel adresi" : "Adresi degistir")
                .setMessage("Ayni Wi-Fi'de otomatik bulunur. Uzaktan icin OpenTunnel adresini (https://...opentunnel.xyz/?k=...) "
                        + "veya Tailscale/alan adi adresini yapistirin.")
                .setView(input)
                .setCancelable(!first)
                .setNeutralButton("Adres nasıl alınır?", (d, w) -> showAddressGuide())
                .setPositiveButton("Baglan", (dialog, which) -> {
                    String u = input.getText().toString().trim();
                    if (!u.startsWith("http://") && !u.startsWith("https://")) {
                        u = "http://" + u;
                    }
                    String host = "";
                    try {
                        host = Uri.parse(u).getHost();
                    } catch (Exception ignored) {
                    }
                    if (host != null && host.endsWith(".opentunnel.xyz")) {
                        prefs.edit().putString(KEY_REMOTE, u).putString(KEY_URL, u).apply();
                    } else {
                        prefs.edit().putString(KEY_URL, u).apply();
                    }
                    lastAutoFailedHost = "";
                    loadWithWatch(u);
                })
                .show();
    }

    @Override
    public boolean onCreateOptionsMenu(Menu menu) {
        menu.add(0, 1, 0, "Adres");
        menu.add(0, 2, 1, "Sunucuyu bul");
        menu.add(0, 3, 2, "Adres nasıl alınır?");
        menu.add(0, 4, 3, "Uygulamayı güncelle");
        return true;
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        int id = item.getItemId();
        if (id == 2) {
            discoverServer(true);
        } else if (id == 3) {
            showAddressGuide();
        } else if (id == 4) {
            checkUpdateFlow(false);
        } else {
            askUrl(prefs.getString(KEY_URL, ""), false);
        }
        return true;
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
