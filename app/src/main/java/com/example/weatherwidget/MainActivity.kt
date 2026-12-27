package com.example.weatherwidget

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.location.LocationListener
import android.location.LocationManager
import android.os.Bundle
import android.os.Looper
import android.widget.TextView

class MainActivity : Activity() {
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        status = TextView(this).apply {
            textSize = 18f
            setPadding(32, 48, 32, 32)
            text = "Виджет погоды. Разрешите доступ к местоположению."
        }
        setContentView(status)

        if (hasLocationPermission()) {
            refreshLocation()
        } else {
            requestPermissions(
                arrayOf(
                    Manifest.permission.ACCESS_FINE_LOCATION,
                    Manifest.permission.ACCESS_COARSE_LOCATION
                ),
                10
            )
        }
    }

    private fun hasLocationPermission() =
        checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED ||
        checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED

    private fun refreshLocation() {
        status.text = "Определяю местоположение…"
        sendWidgetRefresh()

        try {
            val manager = getSystemService(LOCATION_SERVICE) as LocationManager
            val provider = listOf(
                LocationManager.NETWORK_PROVIDER,
                LocationManager.GPS_PROVIDER
            ).firstOrNull { manager.isProviderEnabled(it) }

            if (provider == null) {
                status.text = "Включите геолокацию на телефоне."
                return
            }

            manager.requestSingleUpdate(provider, LocationListener {
                sendWidgetRefresh()
                status.text = "Готово! Виджет обновлён."
            }, Looper.getMainLooper())
        } catch (_: SecurityException) {
            status.text = "Нет разрешения на геолокацию."
        } catch (_: Exception) {
            status.text = "Не удалось определить местоположение."
        }
    }

    private fun sendWidgetRefresh() {
        sendBroadcast(
            Intent(this, WeatherWidgetProvider::class.java)
                .setAction(WeatherWidgetProvider.ACTION_REFRESH)
        )
    }

    override fun onRequestPermissionsResult(
        requestCode: Int,
        permissions: Array<out String>,
        grantResults: IntArray
    ) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 10 && grantResults.any {
                it == PackageManager.PERMISSION_GRANTED
            }) {
            refreshLocation()
        } else {
            status.text = "Для погоды нужно разрешить доступ к местоположению."
        }
    }
}
