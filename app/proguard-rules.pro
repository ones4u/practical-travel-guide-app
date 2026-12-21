# Keep the JavaScript bridge used by the offline WebView UI.
-keepclassmembers class com.ones4u.practicaltravelguide.MainActivity$Bridge {
    @android.webkit.JavascriptInterface <methods>;
}

# Google Mobile Ads SDK ships its own consumer rules. Nothing else is minified
# (isMinifyEnabled = false for the release build).
