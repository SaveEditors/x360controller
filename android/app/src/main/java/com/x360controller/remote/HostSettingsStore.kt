package com.x360controller.remote

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.longPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private const val HOST_SETTINGS_DATASTORE_NAME = "host_settings"

val Context.hostSettingsDataStore: DataStore<Preferences> by preferencesDataStore(name = HOST_SETTINGS_DATASTORE_NAME)

data class HostSettingsSnapshot(
    val portText: String = "3000",
    val slot: SlotOption = SlotOption.Slot0,
    val autoStartServer: Boolean = false,
    val rememberLastConsole: Boolean = true,
    val lastConsoleIp: String = "",
    val lastConsoleSeenMs: Long = 0L,
)

fun HostSettingsSnapshot.withRememberLastConsole(enabled: Boolean): HostSettingsSnapshot {
    return if (enabled) {
        copy(rememberLastConsole = true)
    } else {
        copy(
            rememberLastConsole = false,
            lastConsoleIp = "",
            lastConsoleSeenMs = 0L,
        )
    }
}

class HostSettingsStore(private val dataStore: DataStore<Preferences>) {
    val settingsFlow: Flow<HostSettingsSnapshot> = dataStore.data.map { preferences ->
        HostSettingsSnapshot(
            portText = preferences[PORT_TEXT_KEY] ?: "3000",
            slot = SlotOption.fromValue(preferences[SLOT_KEY] ?: 0),
            autoStartServer = preferences[AUTO_START_KEY] ?: false,
            rememberLastConsole = preferences[REMEMBER_LAST_CONSOLE_KEY] ?: true,
            lastConsoleIp = preferences[LAST_CONSOLE_IP_KEY] ?: "",
            lastConsoleSeenMs = preferences[LAST_CONSOLE_SEEN_MS_KEY] ?: 0L,
        )
    }

    suspend fun saveConfig(
        portText: String,
        slot: SlotOption,
        autoStartServer: Boolean,
        rememberLastConsole: Boolean,
    ) {
        dataStore.edit { preferences ->
            preferences[PORT_TEXT_KEY] = portText
            preferences[SLOT_KEY] = slot.value
            preferences[AUTO_START_KEY] = autoStartServer
            preferences[REMEMBER_LAST_CONSOLE_KEY] = rememberLastConsole
            if (!rememberLastConsole) {
                preferences.remove(LAST_CONSOLE_IP_KEY)
                preferences.remove(LAST_CONSOLE_SEEN_MS_KEY)
            }
        }
    }

    suspend fun setPort(portText: String) {
        dataStore.edit { preferences ->
            preferences[PORT_TEXT_KEY] = portText
        }
    }

    suspend fun setSlot(slot: SlotOption) {
        dataStore.edit { preferences ->
            preferences[SLOT_KEY] = slot.value
        }
    }

    suspend fun setAutoStartServer(enabled: Boolean) {
        dataStore.edit { preferences ->
            preferences[AUTO_START_KEY] = enabled
        }
    }

    suspend fun setRememberLastConsole(enabled: Boolean) {
        dataStore.edit { preferences ->
            preferences[REMEMBER_LAST_CONSOLE_KEY] = enabled
            if (!enabled) {
                preferences.remove(LAST_CONSOLE_IP_KEY)
                preferences.remove(LAST_CONSOLE_SEEN_MS_KEY)
            }
        }
    }

    suspend fun recordLastConsole(ip: String, seenMs: Long) {
        dataStore.edit { preferences ->
            preferences[LAST_CONSOLE_IP_KEY] = ip
            preferences[LAST_CONSOLE_SEEN_MS_KEY] = seenMs
        }
    }
}

private val PORT_TEXT_KEY = stringPreferencesKey("port_text")
private val SLOT_KEY = intPreferencesKey("slot")
private val AUTO_START_KEY = booleanPreferencesKey("auto_start_server")
private val REMEMBER_LAST_CONSOLE_KEY = booleanPreferencesKey("remember_last_console")
private val LAST_CONSOLE_IP_KEY = stringPreferencesKey("last_console_ip")
private val LAST_CONSOLE_SEEN_MS_KEY = longPreferencesKey("last_console_seen_ms")
