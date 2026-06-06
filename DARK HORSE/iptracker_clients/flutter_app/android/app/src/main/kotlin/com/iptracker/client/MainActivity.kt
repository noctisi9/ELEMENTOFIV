package com.iptracker.client

import android.content.ComponentName
import android.content.pm.PackageManager
import android.os.Bundle
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {

    private val CHANNEL = "iptracker/launcher"

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, CHANNEL)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "hideLauncherIcon" -> {
                        hideLauncherIcon()
                        result.success(null)
                    }
                    else -> result.notImplemented()
                }
            }
    }

    private fun hideLauncherIcon() {
        val aliasName = "${packageName}.LauncherAlias"
        packageManager.setComponentEnabledSetting(
            ComponentName(this, aliasName),
            PackageManager.COMPONENT_ENABLED_STATE_DISABLED,
            PackageManager.DONT_KILL_APP   // <-- critical: service keeps running
        )
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Make window fully transparent so even if activity flashes, nothing is seen
        window.setBackgroundDrawableResource(android.R.color.transparent)
    }
}
