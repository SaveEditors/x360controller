package com.x360controller.remote

import androidx.datastore.preferences.core.PreferenceDataStoreFactory
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.util.UUID

class HostSettingsStoreTest {
    @Test
    fun defaultsLoadCleanly() = runBlocking {
        val (store, scope) = testStore()
        try {
            val snapshot = store.settingsFlow.first()

            assertEquals("3000", snapshot.portText)
            assertEquals(SlotOption.Slot0, snapshot.slot)
            assertFalse(snapshot.autoStartServer)
            assertTrue(snapshot.rememberLastConsole)
            assertEquals("", snapshot.lastConsoleIp)
            assertEquals(0L, snapshot.lastConsoleSeenMs)
        } finally {
            scope.cancel()
        }
    }

    @Test
    fun turningOffRememberLastConsoleClearsStoredHintInSnapshot() {
        val snapshot = HostSettingsSnapshot(
            rememberLastConsole = true,
            lastConsoleIp = "192.0.2.50",
            lastConsoleSeenMs = 123_456L,
        ).withRememberLastConsole(false)

        assertFalse(snapshot.rememberLastConsole)
        assertEquals("", snapshot.lastConsoleIp)
        assertEquals(0L, snapshot.lastConsoleSeenMs)
    }

    private fun testStore(): Pair<HostSettingsStore, CoroutineScope> {
        val scope = CoroutineScope(Dispatchers.IO + SupervisorJob())
        val file = File(System.getProperty("java.io.tmpdir"), "host_settings_${UUID.randomUUID()}.preferences_pb")
        val dataStore = PreferenceDataStoreFactory.create(
            scope = scope,
            produceFile = { file },
        )
        return HostSettingsStore(dataStore) to scope
    }
}
