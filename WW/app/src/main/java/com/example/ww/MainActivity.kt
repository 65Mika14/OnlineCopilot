package com.example.ww

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.pm.PackageManager
import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.Priority
import com.google.android.gms.tasks.CancellationTokenSource
import java.util.concurrent.TimeUnit

class MainActivity : Activity() {
    private lateinit var status: TextView

    private val permissionRequest =
        registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { result ->
            if (result.values.any { it }) {
                loadLocation()
            } else {
                status.text = "Разреши доступ к местоположению, чтобы показать погоду."
            }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        status = TextView(this).apply {
            text = "Погода поблизости — в неоновом стиле."
            textSize = 18f
            setTextColor(0xFFEAFBFF.toInt())
            gravity = Gravity.CENTER
        }

        val button = Button(this).apply {
            text = "Обновить погоду"
            setOnClickListener { requestLocation() }
        }

        setContentView(
            LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                gravity = Gravity.CENTER
                setPadding(32, 32, 32, 32)
                setBackgroundColor(0xFF101522.toInt())
                addView(status)
                addView(button)
            }
        )

        requestLocation()
    }

    private fun requestLocation() {
        val allowed =
            ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_COARSE_LOCATION) ==
                PackageManager.PERMISSION_GRANTED ||
            ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) ==
                PackageManager.PERMISSION_GRANTED

        if (allowed) {
            loadLocation()
        } else {
            permissionRequest.launch(
                arrayOf(
                    Manifest.permission.ACCESS_COARSE_LOCATION,
                    Manifest.permission.ACCESS_FINE_LOCATION
                )
            )
        }
    }

    @SuppressLint("MissingPermission")
    private fun loadLocation() {
        status.text = "Определяю местоположение…"
        val client = LocationServices.getFusedLocationProviderClient(this)

        client.getCurrentLocation(
            Priority.PRIORITY_BALANCED_POWER_ACCURACY,
            CancellationTokenSource().token
        ).addOnSuccessListener { location ->
            if (location != null) {
                saveLocation(location.latitude, location.longitude)
            } else {
                client.lastLocation.addOnSuccessListener { last ->
                    if (last != null) {
                        saveLocation(last.latitude, last.longitude)
                    } else {
                        status.text = "Не удалось определить местоположение. Попробуй ещё раз."
                    }
                }
            }
        }.addOnFailureListener {
            status.text = "Ошибка определения местоположения."
        }
    }

    private fun saveLocation(latitude: Double, longitude: Double) {
        getSharedPreferences("weather_prefs", MODE_PRIVATE)
            .edit()
            .putFloat("latitude", latitude.toFloat())
            .putFloat("longitude", longitude.toFloat())
            .apply()

        status.text = "Местоположение сохранено. Загружаю прогноз…"

        val workManager = WorkManager.getInstance(this)
        workManager.enqueue(OneTimeWorkRequestBuilder<WeatherWorker>().build())
        workManager.enqueueUniquePeriodicWork(
            "weather_refresh",
            ExistingPeriodicWorkPolicy.UPDATE,
            PeriodicWorkRequestBuilder<WeatherWorker>(30, TimeUnit.MINUTES).build()
        )
    }
}
