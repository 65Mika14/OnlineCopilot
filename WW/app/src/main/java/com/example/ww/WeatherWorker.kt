package com.example.ww

import android.content.Context
import androidx.work.Worker
import androidx.work.WorkerParameters
import org.json.JSONObject
import java.net.URL
import kotlin.math.roundToInt

class WeatherWorker(context: Context, params: WorkerParameters) : Worker(context, params) {
    override fun doWork(): Result {
        val prefs = applicationContext.getSharedPreferences("weather_prefs", Context.MODE_PRIVATE)
        if (!prefs.contains("latitude")) return Result.failure()

        val latitude = prefs.getFloat("latitude", 0f).toDouble()
        val longitude = prefs.getFloat("longitude", 0f).toDouble()

        return try {
            val address = URL(
                "https://api.open-meteo.com/v1/forecast" +
                    "?latitude=$latitude&longitude=$longitude" +
                    "&current=temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m" +
                    "&timezone=auto"
            )
            val connection = address.openConnection().apply {
                connectTimeout = 10_000
                readTimeout = 10_000
            }

            val json = JSONObject(connection.getInputStream().bufferedReader().use { it.readText() })
            val current = json.getJSONObject("current")
            val temperature = current.getDouble("temperature_2m").roundToInt()
            val humidity = current.getInt("relative_humidity_2m")
            val wind = current.getDouble("wind_speed_10m").roundToInt()
            val condition = describeWeather(current.getInt("weather_code"))

            WeatherWidgetProvider.updateAll(
                applicationContext,
                "$temperature°",
                condition,
                "Ветер $wind км/ч  •  влажность $humidity%"
            )
            Result.success()
        } catch (_: Exception) {
            WeatherWidgetProvider.updateAll(
                applicationContext,
                "—°",
                "Нет связи с прогнозом",
                "Нажми, чтобы повторить"
            )
            Result.retry()
        }
    }

    private fun describeWeather(code: Int): String = when (code) {
        0 -> "Ясное небо"
        1, 2 -> "Переменная облачность"
        3 -> "Облачно"
        45, 48 -> "Туман"
        in 51..67 -> "Морось или дождь"
        in 71..77 -> "Снег"
        in 80..82 -> "Ливень"
        in 95..99 -> "Гроза"
        else -> "Погода обновлена"
    }
}
