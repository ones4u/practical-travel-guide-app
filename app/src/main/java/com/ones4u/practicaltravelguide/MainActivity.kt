package com.ones4u.practicaltravelguide

import android.annotation.SuppressLint
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.content.res.Configuration
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.SystemClock
import android.os.VibrationEffect
import android.os.Vibrator
import android.os.VibratorManager
import android.util.Log
import android.view.View
import android.webkit.JavascriptInterface
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.webkit.WebViewAssetLoader
import com.google.android.gms.ads.AdRequest
import com.google.android.gms.ads.AdSize
import com.google.android.gms.ads.AdView
import com.google.android.gms.ads.FullScreenContentCallback
import com.google.android.gms.ads.LoadAdError
import com.google.android.gms.ads.MobileAds
import com.google.android.gms.ads.interstitial.InterstitialAd
import com.google.android.gms.ads.interstitial.InterstitialAdLoadCallback
import com.google.android.ump.ConsentInformation
import com.google.android.ump.ConsentRequestParameters
import com.google.android.ump.FormError
import com.google.android.ump.UserMessagingPlatform

/**
 * Practical Travel Guide — native shell for the 100% offline guide bundle.
 *
 *  - The whole UI is bundled in assets/www and served from
 *    https://appassets.androidplatform.net/assets/www/index.html through WebViewAssetLoader,
 *    so no network connection is ever required for the guides or tools.
 *  - AdMob (Google Mobile Ads SDK) adds a bottom adaptive banner and an interstitial shown
 *    on every 4th guide opened. UMP gathers GDPR consent before any ad request.
 *  - All AdMob IDs live in res/values/admob.xml (currently Google's official test IDs).
 */
class MainActivity : AppCompatActivity() {

    private lateinit var root: View
    private lateinit var statusBarBackdrop: View
    private lateinit var navigationBarBackdrop: View
    private lateinit var bannerContainer: FrameLayout
    private lateinit var webView: WebView

    private var bannerAd: AdView? = null
    private var interstitialAd: InterstitialAd? = null

    private var adsInitializing = false
    private var adsInitialized = false

    private var guideOpenCount = 0
    private var lastInterstitialAtMs = 0L

    private val consentInformation: ConsentInformation by lazy {
        UserMessagingPlatform.getConsentInformation(this)
    }

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        WindowCompat.setDecorFitsSystemWindows(window, false)
        setContentView(R.layout.activity_main)

        root = findViewById(R.id.root)
        statusBarBackdrop = findViewById(R.id.statusBarBackdrop)
        navigationBarBackdrop = findViewById(R.id.navigationBarBackdrop)
        bannerContainer = findViewById(R.id.bannerContainer)
        webView = findViewById(R.id.webView)

        applyEdgeToEdge()
        setupWebView()
        setupBackHandler()

        if (savedInstanceState == null) {
            webView.loadUrl(ASSET_URL)
        } else {
            webView.restoreState(savedInstanceState)
        }

        requestConsentAndStartAds()
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        webView.saveState(outState)
    }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        updateSystemBarIconColors()
    }

    // ------------------------------------------------------------------ //
    // Edge-to-edge: native backdrops behind the transparent system bars
    // ------------------------------------------------------------------ //
    private fun applyEdgeToEdge() {
        window.statusBarColor = Color.TRANSPARENT
        window.navigationBarColor = Color.TRANSPARENT
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            window.isNavigationBarContrastEnforced = false
            window.isStatusBarContrastEnforced = false
        }
        updateSystemBarIconColors()

        ViewCompat.setOnApplyWindowInsetsListener(root) { _, insets ->
            val bars = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout()
            )
            val ime = insets.getInsets(WindowInsetsCompat.Type.ime())
            statusBarBackdrop.layoutParams = statusBarBackdrop.layoutParams.apply { height = bars.top }
            navigationBarBackdrop.layoutParams = navigationBarBackdrop.layoutParams.apply {
                height = maxOf(bars.bottom, ime.bottom)
            }
            insets
        }
    }

    private fun updateSystemBarIconColors() {
        val controller = WindowInsetsControllerCompat(window, window.decorView)
        controller.isAppearanceLightStatusBars = false // white icons on the navy top bar
        val night = (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) ==
            Configuration.UI_MODE_NIGHT_YES
        controller.isAppearanceLightNavigationBars = !night
    }

    // ------------------------------------------------------------------ //
    // WebView + local asset loader
    // ------------------------------------------------------------------ //
    @SuppressLint("SetJavaScriptEnabled")
    private fun setupWebView() {
        val assetLoader = WebViewAssetLoader.Builder()
            .addPathHandler("/assets/", WebViewAssetLoader.AssetsPathHandler(this))
            .build()

        webView.setBackgroundColor(ContextCompat.getColor(this, R.color.app_background))
        webView.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            allowFileAccess = false
            allowContentAccess = false
            setSupportZoom(false)
            builtInZoomControls = false
            displayZoomControls = false
            mediaPlaybackRequiresUserGesture = true
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            cacheMode = WebSettings.LOAD_DEFAULT
        }
        webView.webChromeClient = WebChromeClient()
        webView.webViewClient = object : WebViewClient() {
            override fun shouldInterceptRequest(
                view: WebView,
                request: WebResourceRequest
            ): WebResourceResponse? = assetLoader.shouldInterceptRequest(request.url)

            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                val url = request.url
                if (url.host == ASSET_HOST) return false // stay inside the offline bundle
                val scheme = url.scheme?.lowercase()
                if (scheme == "http" || scheme == "https" || scheme == "tel" || scheme == "mailto") {
                    openExternal(url.toString())
                }
                return true
            }
        }
        webView.addJavascriptInterface(Bridge(), "Android")
    }

    private fun setupBackHandler() {
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                webView.evaluateJavascript(BACK_SCRIPT) { raw ->
                    val handled = raw != null && raw.contains("handled")
                    if (!handled) {
                        isEnabled = false
                        onBackPressedDispatcher.onBackPressed()
                    }
                }
            }
        })
    }

    // ------------------------------------------------------------------ //
    // AdMob + UMP consent
    // ------------------------------------------------------------------ //
    private fun requestConsentAndStartAds() {
        val params = ConsentRequestParameters.Builder()
            .setTagForUnderAgeOfConsent(false)
            .build()

        consentInformation.requestConsentInfoUpdate(
            this,
            params,
            object : ConsentInformation.OnConsentInfoUpdateSuccessListener {
                override fun onConsentInfoUpdateSuccess() {
                    UserMessagingPlatform.loadAndShowConsentFormIfRequired(this@MainActivity) { error ->
                        if (error != null) {
                            Log.w(TAG, "UMP consent form error: ${error.message} (${error.errorCode})")
                        }
                        if (consentInformation.canRequestAds()) initializeMobileAds()
                    }
                }
            },
            object : ConsentInformation.OnConsentInfoUpdateFailureListener {
                override fun onConsentInfoUpdateFailure(error: FormError) {
                    Log.w(TAG, "UMP consent update failed: ${error.message} (${error.errorCode})")
                    if (consentInformation.canRequestAds()) initializeMobileAds()
                }
            }
        )

        // Consent from an earlier launch may already allow ad requests.
        if (consentInformation.canRequestAds()) initializeMobileAds()
    }

    private fun initializeMobileAds() {
        if (adsInitialized || adsInitializing) return
        adsInitializing = true
        MobileAds.initialize(this) {
            adsInitializing = false
            adsInitialized = true
            runOnUiThread {
                loadBanner()
                loadInterstitial()
            }
        }
    }

    private fun loadBanner() {
        if (!adsInitialized) return
        bannerAd?.destroy()
        val widthDp = (resources.displayMetrics.widthPixels / resources.displayMetrics.density).toInt()
        val adView = AdView(this)
        adView.setAdSize(AdSize.getCurrentOrientationAnchoredAdaptiveBannerAdSize(this, widthDp))
        adView.adUnitId = getString(R.string.admob_banner_id)
        bannerAd = adView
        bannerContainer.removeAllViews()
        bannerContainer.addView(adView)
        adView.loadAd(AdRequest.Builder().build())
    }

    private fun loadInterstitial() {
        if (!adsInitialized) return
        InterstitialAd.load(
            this,
            getString(R.string.admob_interstitial_id),
            AdRequest.Builder().build(),
            object : InterstitialAdLoadCallback() {
                override fun onAdLoaded(ad: InterstitialAd) {
                    interstitialAd = ad
                }

                override fun onAdFailedToLoad(adError: LoadAdError) {
                    interstitialAd = null
                    Log.w(TAG, "Interstitial failed to load: ${adError.message}")
                }
            }
        )
    }

    /** Called from the web UI (Bridge.onGuideOpened) whenever a guide is opened. */
    private fun onGuideOpened() {
        guideOpenCount++
        if (guideOpenCount % INTERSTITIAL_EVERY != 0) return
        val ad = interstitialAd ?: run {
            loadInterstitial()
            return
        }
        val now = SystemClock.elapsedRealtime()
        if (now - lastInterstitialAtMs < MIN_INTERSTITIAL_GAP_MS) return
        lastInterstitialAtMs = now
        interstitialAd = null
        ad.fullScreenContentCallback = object : FullScreenContentCallback() {
            override fun onAdDismissedFullScreenContent() = loadInterstitial()
            override fun onAdFailedToShowFullScreenContent(adError: com.google.android.gms.ads.AdError) {
                loadInterstitial()
            }
        }
        ad.show(this)
    }

    private fun showPrivacyOptionsForm() {
        if (consentInformation.privacyOptionsRequirementStatus ==
            ConsentInformation.PrivacyOptionsRequirementStatus.REQUIRED
        ) {
            UserMessagingPlatform.showPrivacyOptionsForm(this) { error ->
                if (error != null) Log.w(TAG, "UMP privacy options error: ${error.message}")
            }
        }
    }

    // ------------------------------------------------------------------ //
    // External links, sharing, clipboard, haptics
    // ------------------------------------------------------------------ //
    private fun openExternal(url: String) {
        try {
            val uri = Uri.parse(url)
            val intent = when (uri.scheme?.lowercase()) {
                "tel" -> Intent(Intent.ACTION_DIAL, uri)
                "mailto" -> Intent(Intent.ACTION_SENDTO, uri)
                else -> Intent(Intent.ACTION_VIEW, uri)
            }
            startActivity(intent)
        } catch (e: ActivityNotFoundException) {
            Toast.makeText(this, R.string.link_unavailable, Toast.LENGTH_SHORT).show()
        }
    }

    private fun shareText(text: String) {
        val send = Intent(Intent.ACTION_SEND).apply {
            type = "text/plain"
            putExtra(Intent.EXTRA_TEXT, text)
        }
        startActivity(Intent.createChooser(send, getString(R.string.share_chooser)))
    }

    private fun copyToClipboard(label: String, text: String) {
        val clipboard = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
        clipboard.setPrimaryClip(ClipData.newPlainText(label, text))
        if (Build.VERSION.SDK_INT <= Build.VERSION_CODES.S_V2) {
            Toast.makeText(this, R.string.copied, Toast.LENGTH_SHORT).show()
        }
    }

    private fun lightHaptic() {
        val vibrator: Vibrator = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
            val manager = getSystemService(Context.VIBRATOR_MANAGER_SERVICE) as VibratorManager
            manager.defaultVibrator
        } else {
            @Suppress("DEPRECATION")
            getSystemService(Context.VIBRATOR_SERVICE) as Vibrator
        }
        if (!vibrator.hasVibrator()) return
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            vibrator.vibrate(VibrationEffect.createOneShot(12L, VibrationEffect.DEFAULT_AMPLITUDE))
        } else {
            @Suppress("DEPRECATION")
            vibrator.vibrate(12L)
        }
    }

    private fun appVersionName(): String = try {
        @Suppress("DEPRECATION")
        val info = packageManager.getPackageInfo(packageName, 0)
        info.versionName ?: "1.0.0"
    } catch (e: Exception) {
        "1.0.0"
    }

    /** Methods exposed to the bundled web UI as window.Android */
    inner class Bridge {
        @JavascriptInterface
        fun onGuideOpened(id: String) {
            runOnUiThread { onGuideOpened() }
        }

        @JavascriptInterface
        fun share(text: String) {
            runOnUiThread { shareText(text) }
        }

        @JavascriptInterface
        fun openUrl(url: String) {
            runOnUiThread { openExternal(url) }
        }

        @JavascriptInterface
        fun copy(text: String): Boolean {
            runOnUiThread { copyToClipboard(getString(R.string.app_name), text) }
            return true
        }

        @JavascriptInterface
        fun haptic() {
            runOnUiThread { lightHaptic() }
        }

        @JavascriptInterface
        fun openPrivacyOptions() {
            runOnUiThread { showPrivacyOptionsForm() }
        }

        @JavascriptInterface
        fun version(): String = appVersionName()
    }

    companion object {
        private const val TAG = "PracticalTravelGuide"
        private const val ASSET_HOST = "appassets.androidplatform.net"
        private const val ASSET_URL = "https://appassets.androidplatform.net/assets/www/index.html"
        private const val INTERSTITIAL_EVERY = 4
        private const val MIN_INTERSTITIAL_GAP_MS = 45_000L
        private const val BACK_SCRIPT =
            "(function(){try{return window.onAndroidBack?window.onAndroidBack():'exit'}catch(e){return 'exit'}})()"
    }
}
