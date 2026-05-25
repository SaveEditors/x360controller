package com.x360controller.remote

data class ConnectionEndpoint(
    val host: String,
    val port: Int,
)

object ConnectionEndpointValidator {
    const val hostErrorMessage = "Enter a valid IPv4 address."
    const val portErrorMessage = "Port must be between 1 and 65535."

    fun normalizeHost(hostText: String): String? {
        val parts = hostText.trim().split('.')
        if (parts.size != 4) return null

        val octets = ArrayList<String>(4)
        for (part in parts) {
            if (part.isEmpty() || part.any { !it.isDigit() }) {
                return null
            }
            val value = part.toIntOrNull() ?: return null
            if (value !in 0..255) {
                return null
            }
            octets.add(value.toString())
        }
        return octets.joinToString(".")
    }

    fun normalizePort(portText: String): Int? {
        val port = portText.trim().toIntOrNull() ?: return null
        return port.takeIf { it in 1..65535 }
    }

    fun validate(hostText: String, portText: String): ConnectionEndpoint? {
        val host = normalizeHost(hostText) ?: return null
        val port = normalizePort(portText) ?: return null
        return ConnectionEndpoint(host = host, port = port)
    }
}
