package com.example.weatherwidget

import android.Manifest
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import android.widget.RemoteViews
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale
import java.util.concurrent.Executors

class WeatherWidgetProvider : AppWidgetProvider() {
    companion object {
        const val ACTION_REFRESH = "com.example.weatherwidget.REFRESH"
        private val executor = Executors.newSingleThreadExecutor()
    }

    override fun onUpdate(
        context: Context,
        manager: AppWidgetManager,
        ids: IntArray
    ) {
        ids.forEach { updateWeather(context, manager, it) }
    }

    override fun onReceive(context: Context, intent: Intent) {
        super.onReceive(context, intent)
        if (intent.action == ACTION_REFRESH) {
            val manager = AppWidgetManager.getInstance(context)
            val ids = manager.getAppWidgetIds(
                ComponentName(context, WeatherWidgetProvider::class.java)
            )
            ids.forEach { updateWeather(context, manager, it) }
        }
    }

    private fun updateWeather(
        context: Context,
        manager: AppWidgetManager,
        widgetId: Int
    ) {
        val views = RemoteViews(context.packageName, R.layout.weather_widget)
        val openApp = PendingIntent.getActivity(
            context,
            widgetId,
            Intent(context, MainActivity::class.java),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
        )
        views.setOnClickPendingIntent(R.id.widget_root, openApp)
        views.setTextViewText(R.id.weather_description, "Обновляю…")
        manager.updateAppWidget(widgetId, views)

        executor.execute {
            try {
                val location = findLocation(context)
                if (location == null) {
                    views.setTextViewText(R.id.weather_description, "Откройте приложение для геолокации")
                    manager.updateAppWidget(widgetId, views)
                    return@execute
                }

                val lat = String.format(Locale.US, "%.4f", location.latitude)
                val lon = String.format(Locale.US, "%.4f", location.longitude)
                val url = URL(
                    "https://api.open-meteo.com/v1/forecast" +
                        "?latitude=$lat&longitude=$lon" +
                        "&current=temperature_2m,weather_code&timezone=auto"
                )
                val connection = url.openConnection() as HttpURLConnection
                connection.connectTimeout = 10000
                connection.readTimeout = 10000

                val json = connection.inputStream.bufferedReader().use {
                    JSONObject(it.readText())
                }
                connection.disconnect()

                val current = json.getJSONObject("current")
                val temperature = current.getDouble("temperature_2m").toInt()
                val code = current.getInt("weather_code")

                views.setTextViewText(R.id.weather_place, "Погода рядом")
                views.setTextViewText(R.id.weather_temperature, "$temperature°")
                views.setTextViewText(R.id.weather_description, describe(code))
                manager.updateAppWidget(widgetId, views)
            } catch (_: Exception) {
                views.setTextViewText(R.id.weather_description, "Нет соединения — нажмите обновить")
                manager.updateAppWidget(widgetId, views)
            }
        }
    }

    private fun findLocation(context: Context): Location? {
        val fine = context.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED
        val coarse = context.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED
        if (!fine && !coarse) return null

        val manager = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
        return try {
            manager.getProviders(true)
                .mapNotNull { manager.getLastKnownLocation(it) }
                .maxByOrNull { it.time }
        } catch (_: SecurityException) {
            null
        }
    }

    private fun describe(code: Int): String = when (code) {
        0 -> "Ясно"
        1, 2 -> "Малооблачно"
        3 -> "Облачно"
        45, 48 -> "Туман"
        51, 53, 55, 56, 57 -> "Морось"
        61, 63, 65, 66, 67 -> "Дождь"
        71, 73, 75, 77 -> "Снег"
        80, 81, 82 -> "Ливень"
        85, 86 -> "Снегопад"
        95, 96, 99 -> "Гроза"
        else -> "Погода обновлена"
    }
}
