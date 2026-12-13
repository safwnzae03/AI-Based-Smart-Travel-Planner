package com.smarttravel.planner;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.net.ConnectivityManager;
import android.net.NetworkCapabilities;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.GeolocationPermissions;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

/**
 * Opens the hosted Smart Travel Planner full-screen.
 *
 * - Teal splash screen until the planner has loaded (Streamlit Cloud can take
 *   a while to wake up the first time, so the message changes after 8 s).
 * - "You're offline" panel with a retry button when there is no connection.
 * - Back button goes back inside the planner; press twice to exit.
 * - Links to Google Maps, phone numbers, WhatsApp etc. open in their own apps.
 * - Location permission is passed through for the GPS / SOS features.
 */
public class MainActivity extends Activity {

    private static final int REQ_LOCATION = 42;
    private static final long SLOW_LOAD_MS = 8000;

    private WebView webView;
    private View splash;
    private View offline;
    private ProgressBar progress;
    private TextView splashStatus;

    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean firstLoadDone = false;
    private boolean mainFrameFailed = false;
    private long lastBackPress = 0;

    // Pending web geolocation request while we ask Android for permission.
    private String geoOrigin;
    private GeolocationPermissions.Callback geoCallback;

    private final Runnable slowLoadHint = () -> {
        if (!firstLoadDone && splashStatus != null) {
            splashStatus.setText(R.string.loading_slow);
        }
    };

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        // Switch from the launch theme (instant splash) to the normal theme.
        setTheme(R.style.AppTheme);
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_main);

        webView = findViewById(R.id.webview);
        splash = findViewById(R.id.splash);
        offline = findViewById(R.id.offline);
        progress = findViewById(R.id.progress);
        splashStatus = findViewById(R.id.splash_status);
        getWindow().setStatusBarColor(getColor(R.color.teal));
        getWindow().setNavigationBarColor(getColor(R.color.teal));

        findViewById(R.id.retry).setOnClickListener(v -> retry());

        setUpWebView();

        if (savedInstanceState != null) {
            webView.restoreState(savedInstanceState);
            hideSplash();
        } else if (isOnline()) {
            loadPlanner();
        } else {
            showOffline();
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private void setUpWebView() {
        WebSettings s = webView.getSettings();
        s.setJavaScriptEnabled(true);          // Streamlit is a JavaScript app
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setGeolocationEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);

        CookieManager cookies = CookieManager.getInstance();
        cookies.setAcceptCookie(true);
        cookies.setAcceptThirdPartyCookies(webView, true);

        webView.setOverScrollMode(View.OVER_SCROLL_NEVER);
        webView.setWebViewClient(new PlannerClient());
        webView.setWebChromeClient(new PlannerChrome());
    }

    private void loadPlanner() {
        firstLoadDone = false;
        splash.setVisibility(View.VISIBLE);
        splashStatus.setText(R.string.loading);
        handler.removeCallbacks(slowLoadHint);
        handler.postDelayed(slowLoadHint, SLOW_LOAD_MS);
        webView.loadUrl(BuildConfig.APP_URL);
    }

    private void retry() {
        if (!isOnline()) {
            Toast.makeText(this, R.string.offline_title, Toast.LENGTH_SHORT).show();
            return;
        }
        offline.setVisibility(View.GONE);
        mainFrameFailed = false;
        if (firstLoadDone && webView.getUrl() != null) {
            webView.reload();
        } else {
            loadPlanner();
        }
    }

    private void showOffline() {
        handler.removeCallbacks(slowLoadHint);
        splash.setVisibility(View.GONE);
        offline.setVisibility(View.VISIBLE);
        progress.setVisibility(View.GONE);
        getWindow().setStatusBarColor(getColor(R.color.canvas));
        getWindow().setNavigationBarColor(getColor(R.color.canvas));
        setLightBars(true);
    }

    private void hideSplash() {
        firstLoadDone = true;
        handler.removeCallbacks(slowLoadHint);
        if (splash.getVisibility() == View.VISIBLE) {
            splash.animate().alpha(0f).setDuration(250).withEndAction(() -> {
                splash.setVisibility(View.GONE);
                splash.setAlpha(1f);
            }).start();
        }
        getWindow().setStatusBarColor(getColor(R.color.canvas));
        getWindow().setNavigationBarColor(getColor(R.color.canvas));
        setLightBars(true);
    }

    @SuppressWarnings("deprecation")
    private void setLightBars(boolean light) {
        View decor = getWindow().getDecorView();
        int flags = decor.getSystemUiVisibility();
        int lightFlags = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
        decor.setSystemUiVisibility(light ? (flags | lightFlags) : (flags & ~lightFlags));
    }

    private boolean isOnline() {
        ConnectivityManager cm = getSystemService(ConnectivityManager.class);
        if (cm == null) return true;
        NetworkCapabilities caps = cm.getNetworkCapabilities(cm.getActiveNetwork());
        return caps != null && caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
    }

    /** True for addresses that belong to the planner itself (stay in the app). */
    private boolean isPlannerUrl(Uri uri) {
        String host = uri.getHost();
        if (host == null) return false;
        String appHost = Uri.parse(BuildConfig.APP_URL).getHost();
        return host.equalsIgnoreCase(appHost)
                || host.endsWith(".streamlit.app")
                || host.endsWith("streamlit.io");   // Streamlit Cloud wake-up / auth pages
    }

    private void openExternally(Uri uri) {
        Intent intent;
        if ("intent".equals(uri.getScheme())) {
            try {
                intent = Intent.parseUri(uri.toString(), Intent.URI_INTENT_SCHEME);
            } catch (Exception e) {
                return;
            }
        } else {
            intent = new Intent(Intent.ACTION_VIEW, uri);
        }
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try {
            startActivity(intent);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, R.string.no_app, Toast.LENGTH_SHORT).show();
        }
    }

    private class PlannerClient extends WebViewClient {
        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri uri = request.getUrl();
            String scheme = uri.getScheme() == null ? "" : uri.getScheme();
            if ((scheme.equals("http") || scheme.equals("https")) && isPlannerUrl(uri)) {
                return false;                       // keep the planner inside the app
            }
            if (scheme.equals("about") || scheme.equals("data") || scheme.equals("blob")
                    || scheme.equals("javascript")) {
                return false;
            }
            openExternally(uri);                    // Maps, tel:, WhatsApp, Wikipedia…
            return true;
        }

        @Override
        public void onPageStarted(WebView view, String url, Bitmap favicon) {
            mainFrameFailed = false;
            if (firstLoadDone) progress.setVisibility(View.VISIBLE);
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            progress.setVisibility(View.GONE);
            if (mainFrameFailed) return;
            // Streamlit draws itself with JavaScript after the page "finishes",
            // so give it a moment before the splash fades away.
            handler.postDelayed(() -> {
                if (!mainFrameFailed) hideSplash();
            }, firstLoadDone ? 0 : 1200);
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
            if (request.isForMainFrame()) {
                mainFrameFailed = true;
                showOffline();
            }
        }
    }

    private class PlannerChrome extends WebChromeClient {
        @Override
        public void onProgressChanged(WebView view, int newProgress) {
            progress.setProgress(newProgress);
        }

        @Override
        public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback callback) {
            if (checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                    || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED) {
                callback.invoke(origin, true, false);
                return;
            }
            geoOrigin = origin;
            geoCallback = callback;
            requestPermissions(new String[]{
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_LOCATION);
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != REQ_LOCATION || geoCallback == null) return;
        boolean granted = false;
        for (int r : grantResults) {
            if (r == PackageManager.PERMISSION_GRANTED) granted = true;
        }
        geoCallback.invoke(geoOrigin, granted, false);
        geoCallback = null;
        geoOrigin = null;
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (offline.getVisibility() == View.VISIBLE || splash.getVisibility() == View.VISIBLE) {
            super.onBackPressed();
            return;
        }
        if (webView.canGoBack()) {
            webView.goBack();
            return;
        }
        long now = System.currentTimeMillis();
        if (now - lastBackPress < 2000) {
            super.onBackPressed();
        } else {
            lastBackPress = now;
            Toast.makeText(this, R.string.press_back_again, Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        webView.saveState(outState);
    }

    @Override
    protected void onResume() {
        super.onResume();
        webView.onResume();
    }

    @Override
    protected void onPause() {
        webView.onPause();
        CookieManager.getInstance().flush();
        super.onPause();
    }

    @Override
    protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        webView.destroy();
        super.onDestroy();
    }
}
