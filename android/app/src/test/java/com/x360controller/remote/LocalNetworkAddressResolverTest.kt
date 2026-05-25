package com.x360controller.remote

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.net.InetAddress

class LocalNetworkAddressResolverTest {
    @Test
    fun prefersAPrivateIpv4AddressOverLoopback() {
        val privateAddress = InetAddress.getByAddress(byteArrayOf(10, 0, 0, 50))
        val chosen = LocalNetworkAddressResolver.choosePreferredAddress(
            sequenceOf(
                InetAddress.getByName("127.0.0.1"),
                InetAddress.getByName("169.254.10.2"),
                privateAddress,
            ),
        )

        assertEquals(privateAddress, chosen)
    }

    @Test
    fun summarizesPrimaryAndOtherIpv4Addresses() {
        val primaryAddress = InetAddress.getByAddress(byteArrayOf(10, 0, 0, 50))
        val otherAddress = InetAddress.getByAddress(byteArrayOf(10, 0, 0, 8))
        val summary = LocalNetworkAddressResolver.summarizeIpv4Addresses(
            sequenceOf(
                InetAddress.getByName("127.0.0.1"),
                primaryAddress,
                otherAddress,
            ),
        )

        assertEquals(primaryAddress.hostAddress, summary.primaryAddress)
        assertTrue(summary.otherAddresses.contains(otherAddress.hostAddress))
        assertTrue(summary.allAddresses.contains(primaryAddress.hostAddress))
    }
}
