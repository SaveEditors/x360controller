package com.x360controller.remote

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class ConnectionEndpointValidatorTest {
    @Test
    fun normalizeHostTrimsAndCanonicalizesIpv4() {
        assertEquals(
            "192.0.2.135",
            ConnectionEndpointValidator.normalizeHost(" 192.000.002.135 "),
        )
    }

    @Test
    fun normalizeHostRejectsInvalidIpv4() {
        assertNull(ConnectionEndpointValidator.normalizeHost("192.0.2.256"))
        assertNull(ConnectionEndpointValidator.normalizeHost("192.0.2"))
        assertNull(ConnectionEndpointValidator.normalizeHost("192.0.2.135:3000"))
    }

    @Test
    fun normalizePortTrimsAndValidatesRange() {
        assertEquals(3000, ConnectionEndpointValidator.normalizePort(" 3000 "))
        assertNull(ConnectionEndpointValidator.normalizePort("0"))
        assertNull(ConnectionEndpointValidator.normalizePort("70000"))
    }

    @Test
    fun validateReturnsCanonicalEndpoint() {
        assertEquals(
            ConnectionEndpoint("192.0.2.135", 3000),
            ConnectionEndpointValidator.validate(" 192.0.2.135 ", " 3000 "),
        )
    }
}
