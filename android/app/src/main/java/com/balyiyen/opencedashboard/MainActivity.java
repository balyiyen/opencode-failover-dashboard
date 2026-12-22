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
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.EditText;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/** PC'de calisan OpenCode panelini telefonunda tam ekran acan minimal WebView uygulamasi. */
public class MainActivity extends Activity {
    private static final String PREFS = "ocd";
    private static final String KEY_URL = "url";
    private static final String DEFAULT_URL = "http://192.168.1.130:8089";

    private WebView web;
    private SharedPreferences prefs;
    private File pendingApk;
    private boolean apkBusy;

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
        });
        web.addJavascriptInterface(new Bridge(), "Android");

        String url = prefs.getString(KEY_URL, "");
        if (url.isEmpty()) {
            askUrl(DEFAULT_URL, true);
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

    private void askUrl(String current, boolean first) {
        final EditText input = new EditText(this);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        input.setText(current);
        new AlertDialog.Builder(this)
                .setTitle(first ? "OpenCode panel adresi" : "Adresi degistir")
                .setMessage("PC'de dashboard acik olmali. Ornek: http://192.168.1.130:8089")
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
        return true;
    }

    @Override
    public boolean onOptionsItemSelected(MenuItem item) {
        askUrl(prefs.getString(KEY_URL, DEFAULT_URL), false);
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
