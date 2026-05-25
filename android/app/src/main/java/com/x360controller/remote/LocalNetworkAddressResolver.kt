package com.x360controller.remote

import java.net.Inet4Address
import java.net.InetAddress
import java.net.NetworkInterface

data class LocalIpv4AddressSummary(
    val primaryAddress: String? = null,
    val otherAddresses: List<String> = emptyList(),
) {
    val allAddresses: List<String>
        get() = listOfNotNull(primaryAddress) + otherAddresses
}

object LocalNetworkAddressResolver {
    fun currentIpv4Address(): String? {
        return currentIpv4Addresses().primaryAddress
    }

    fun currentIpv4Addresses(): LocalIpv4AddressSummary {
        val interfaces = NetworkInterface.getNetworkInterfaces() ?: return LocalIpv4AddressSummary()
        val addresses = sequence {
            while (interfaces.hasMoreElements()) {
                val networkInterface = interfaces.nextElement()
                val inetAddresses = networkInterface.inetAddresses
                while (inetAddresses.hasMoreElements()) {
                    yield(inetAddresses.nextElement())
                }
            }
        }.toList()
        return summarizeIpv4Addresses(addresses)
    }

    internal fun summarizeIpv4Addresses(addresses: Iterable<InetAddress>): LocalIpv4AddressSummary {
        val allAddresses = addresses.toList()
        val primary = choosePreferredAddress(allAddresses)?.hostAddress
        val ipv4Addresses = allAddresses
            .filterIsInstance<Inet4Address>()
            .mapNotNull { it.hostAddress }
            .distinct()
        val otherAddresses = ipv4Addresses.filterNot { it == primary }
        return LocalIpv4AddressSummary(
            primaryAddress = primary,
            otherAddresses = otherAddresses,
        )
    }

    internal fun summarizeIpv4Addresses(addresses: Sequence<InetAddress>): LocalIpv4AddressSummary {
        return summarizeIpv4Addresses(addresses.asIterable())
    }

    internal fun choosePreferredAddress(addresses: Iterable<InetAddress>): InetAddress? {
        val ipv4 = addresses.filterIsInstance<Inet4Address>().toList()
        return ipv4.firstOrNull { it.isSiteLocalAddress && !it.isLoopbackAddress && !it.isLinkLocalAddress }
            ?: ipv4.firstOrNull { !it.isLoopbackAddress && !it.isLinkLocalAddress }
            ?: ipv4.firstOrNull()
    }

    internal fun choosePreferredAddress(addresses: Sequence<InetAddress>): InetAddress? {
        return choosePreferredAddress(addresses.asIterable())
    }
}
