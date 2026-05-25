package com.x360controller.remote

import org.junit.Assert.assertEquals
import org.junit.Test

class ConnectionEventTextTest {
    @Test
    fun pongDisconnectIsNormalizedToShortCopy() {
        assertEquals(
            "Disconnected: no response from client.",
            formatClientDisconnectMessage(
                1006,
                "connection closed because the other endpoint did not respond with a pong in time",
            ),
        )
    }

    @Test
    fun longServerErrorIsTrimmedForDisplay() {
        assertEquals(
            "Socket timeout while waiting for a response from the client endpoint and the diagnostic trace...",
            formatServerErrorMessage(
                "Socket timeout while waiting for a response from the client endpoint and the diagnostic trace kept going beyond the card width",
            ),
        )
    }

    @Test
    fun connectedClientCountLabelHandlesSingularAndPlural() {
        assertEquals("1 client connected", formatConnectedClientCount(1))
        assertEquals("2 clients connected", formatConnectedClientCount(2))
    }
}
