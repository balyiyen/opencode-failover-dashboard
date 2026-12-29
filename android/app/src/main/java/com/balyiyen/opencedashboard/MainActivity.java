package com.balyiyen.opencedashboard;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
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
    private static final String DEFAULT_URL = "http://192.168.1.130:8089";
    private static final int PANEL_PORT = 8089;

    private WebView web;
    private SharedPreferences prefs;
    private File pendingApk;
    private boolean apkBusy;
    private boolean discovering;
    private String lastAutoFailedHost = "";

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
                    String host = request.getUrl() != null ? request.getUrl().getHost() : "";
                    String failed = request.getUrl() != null ? request.getUrl().toString() : "";
                    if (host != null && !host.isEmpty() && !host.equals(lastAutoFailedHost)) {
                        lastAutoFailedHost = host;
                        if (isLocalOrTailscaleHost(host)) {
                            // Yerel adres degismis olabilir (DHCP): ayni agda paneli otomatik ara.
                            discoverServer(true);
                        } else {
                            // Uzak sunucu (domain / public IP): yerel tarama yapma, bilgi ver.
                            showRemoteError(failed);
                        }
                    }
                }
            }
        });
        web.addJavascriptInterface(new Bridge(), "Android");

        String url = prefs.getString(KEY_URL, "");
        if (url.isEmpty()) {
            discoverServer(true);
        } else {
            web.loadUrl(url);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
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
            if (web == null) {
                return;
            }
            String js = "window.__androidUpdateState&&window.__androidUpdateState("
                    + JSONObject.quote(state) + "," + percent + ","
                    + JSONObject.quote(msg == null ? "" : msg) + ")";
            web.evaluateJavascript(js, null);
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
            Uri base = Uri.parse(prefs.getString(KEY_URL, DEFAULT_URL));
            return u.getHost() != null && u.getHost().equals(base.getHost())
                    && u.getPort() == base.getPort();
        } catch (Exception e) {
            return false;
        }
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

    private void showRemoteError(final String failedUrl) {
        if (isFinishing() || discovering) {
            return;
        }
        new AlertDialog.Builder(this)
                .setTitle("Sunucuya ulaşılamadı")
                .setMessage("Adres: " + failedUrl + "\n\nSunucuda panel açık ve internet bağlantısı var mı? "
                        + "Uzak sunucu için adresi kontrol et.")
                .setPositiveButton("Tekrar dene", (d, w) -> {
                    lastAutoFailedHost = "";
                    web.loadUrl(failedUrl);
                })
                .setNeutralButton("Adresi değiştir", (d, w) -> askUrl(failedUrl, false))
                .setNegativeButton("Kapat", null)
                .show();
    }

    private void discoverServer(final boolean auto) {
        if (discovering) {
            return;
        }
        discovering = true;
        if (auto) {
            web.loadDataWithBaseURL(null,
                    "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                            + "<body style='font-family:sans-serif;padding:28px;color:#333'>"
                            + "<h2 style='font-size:20px'>Sunucu aranıyor…</h2>"
                            + "<p style='color:#666'>OpenCode paneli aynı Wi-Fi ağında veya Tailscale üzerinde aranıyor. Birkaç saniye sürebilir.</p>"
                            + "</body></html>", "text/html", "utf-8", null);
        }
        new Thread(() -> {
            String found = findServerOnLan();
            runOnUiThread(() -> {
                discovering = false;
                if (found != null) {
                    prefs.edit().putString(KEY_URL, found).apply();
                    lastAutoFailedHost = "";
                    web.loadUrl(found);
                    return;
                }
                if (!auto) {
                    Toast.makeText(this, "Sunucu bulunamadı", Toast.LENGTH_SHORT).show();
                    return;
                }
                web.loadDataWithBaseURL(null,
                        "<html><head><meta name='viewport' content='width=device-width,initial-scale=1'></head>"
                                + "<body style='font-family:sans-serif;padding:28px;color:#333'>"
                                + "<h2 style='font-size:20px'>Sunucu bulunamadı</h2>"
                                + "<p style='color:#666'>Sunucuda dashboard açık olmalı; telefon aynı Wi-Fi'de ya da Tailscale VPN açık olmalı.</p>"
                                + "</body></html>", "text/html", "utf-8", null);
                new AlertDialog.Builder(this)
                        .setTitle("Sunucu bulunamadı")
                        .setMessage("Sunucuda dashboard açık olmalı; telefon aynı Wi-Fi'de ya da Tailscale VPN açık olmalı. Adresi elle girebilirsin.")
                        .setPositiveButton("Elle gir", (d, w) -> askUrl(prefs.getString(KEY_URL, ""), false))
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
        new AlertDialog.Builder(this)
                .setTitle(first ? "OpenCode panel adresi" : "Adresi degistir")
                .setMessage("Ayni Wi-Fi'de otomatik bulunur. Uzaktan icin Tailscale adresi (orn. http://100.64.0.10:8089) veya alan adi girin.")
                .setView(input)
                .setCancelable(!first)
                .setPositiveButton("Baglan", (dialog, which) -> {
                    String u = input.getText().toString().trim();
                    if (!u.startsWith("http://") && !u.startsWith("https://")) {
                        u = "http://" + u;
                    }
                    prefs.edit().putString(KEY_URL, u).apply();
                    web.loadUrl(u);
                })
                .show();
    }

    @Override
    public boolean onCreateOptionsMenu(Menu menu) {
        menu.add(0, 1, 0, "Adres");
        menu.add(0, 2, 1, "Sunucuyu bul");
        return true;
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        if (item.getItemId() == 2) {
            discoverServer(true);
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
