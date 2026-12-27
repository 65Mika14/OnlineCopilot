package com.example.weatherwidget

import android.Manifest
import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.location.Location
import android.location.LocationManager
import android.widget.RemoteViews
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

class WeatherWidgetProvider : AppWidgetProvider() {
    companion object {
        const val ACTION_REFRESH = "com.example.weatherwidget.REFRESH"
        private val executor = Executors.newSingleThreadExecutor()
    }

    override fun onUpdate(
        context: Context,
        manager: AppWidgetManager,
        widgetIds: IntArray
    ) {
        updateWidgets(context, manager, widgetIds)
    }

    override fun onReceive(context: Context, intent: Intent) {
        super.onReceive(context, intent)
        if (intent.action == ACTION_REFRESH) {
            val manager = AppWidgetManager.getInstance(context)
            val ids = manager.getAppWidgetIds(
                android.content.ComponentName(context, WeatherWidgetProvider::class.java)
            )
            updateWidgets(context, manager, ids)
        }
    }

    private fun updateWidgets(
        context: Context,
        manager: AppWidgetManager,
        widgetIds: IntArray
    ) {
        widgetIds.forEach { id ->
            val views = RemoteViews(context.packageName, R.layout.weather_widget)
            views.setTextViewText(R.id.weather_temperature, "Обновляем…")

            val refreshIntent = Intent(context, WeatherWidgetProvider::class.java)
                .setAction(ACTION_REFRESH)
            val pendingIntent = PendingIntent.getBroadcast(
                context,
                id,
                refreshIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
            views.setOnClickPendingIntent(R.id.widget_root, pendingIntent)
            manager.updateAppWidget(id, views)
        }

        executor.execute {
            val location = getLastLocation(context)
            val result = if (location == null) {
                "Нет координат" to "Включите геолокацию и откройте приложение"
            } else {
                try {
                    fetchWeather(location.latitude, location.longitude)
                } catch (_: Exception) {
                    "Не удалось загрузить погоду" to "Нажмите, чтобы повторить"
                }
            }

            widgetIds.forEach { id ->
                val views = RemoteViews(context.packageName, R.layout.weather_widget)
                views.setTextViewText(R.id.weather_place, "Погода рядом")
                views.setTextViewText(R.id.weather_temperature, result.first)
                views.setTextViewText(R.id.weather_description, result.second)

                val refreshIntent = Intent(context, WeatherWidgetProvider::class.java)
                    .setAction(ACTION_REFRESH)
                val pendingIntent = PendingIntent.getBroadcast(
                    context, id, refreshIntent,
                    PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
                )
                views.setOnClickPendingIntent(R.id.widget_root, pendingIntent)
                manager.updateAppWidget(id, views)
            }
        }
    }

    private fun getLastLocation(context: Context): Location? {
        val allowed =
            context.checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) ==
                PackageManager.PERMISSION_GRANTED ||
            context.checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) ==
                PackageManager.PERMISSION_GRANTED
        if (!allowed) return null

        val manager = context.getSystemService(Context.LOCATION_SERVICE) as LocationManager
        return manager.allProviders
            .mapNotNull { provider ->
                try {
                    manager.getLastKnownLocation(provider)
                } catch (_: SecurityException) {
                    null
                }
            }
            .maxByOrNull { it.time }
    }

    private fun fetchWeather(latitude: Double, longitude: Double): Pair<String, String> {
        val url = URL(
            "https://api.open-meteo.com/v1/forecast" +
                "?latitude=$latitude&longitude=$longitude" +
                "&current=temperature_2m,weather_code&timezone=auto"
        )
        val connection = url.openConnection() as HttpURLConnection
        connection.connectTimeout = 7000
        connection.readTimeout = 7000

        val body = connection.inputStream.bufferedReader().use { it.readText() }
        connection.disconnect()

        val current = JSONObject(body).getJSONObject("current")
        val temperature = current.getDouble("temperature_2m").toInt()
        val code = current.getInt("weather_code")

        val description = when (code) {
            0 -> "Ясно"
            1, 2 -> "Малооблачно"
            3 -> "Облачно"
            45, 48 -> "Туман"
            in 51..67 -> "Дождь"
            in 71..77 -> "Снег"
            in 80..82 -> "Ливень"
            in 95..99 -> "Гроза"
            else -> "Погода обновлена"
        }

        return "$temperature °C" to description
    }
}
