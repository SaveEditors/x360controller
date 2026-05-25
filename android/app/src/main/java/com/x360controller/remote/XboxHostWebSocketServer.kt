package com.x360controller.remote

import org.java_websocket.WebSocket
import org.java_websocket.handshake.ClientHandshake
import org.java_websocket.server.WebSocketServer
import java.net.InetSocketAddress
import java.time.Instant

class XboxHostWebSocketServer(
    port: Int,
    private val currentFrame: () -> String,
    private val onClientCountChanged: (Int) -> Unit,
    private val onVibrationMessage: (String) -> Unit,
    private val onClientConnected: (String, Long) -> Unit,
    private val onServerEvent: (String) -> Unit,
    private val onStarted: (Int) -> Unit,
    private val onErrorText: (String) -> Unit,
) : WebSocketServer(InetSocketAddress(port)) {
    private val listeningPort = port

    init {
        setConnectionLostTimeout(0)
    }

    fun connectionCount(): Int = connections.size

    override fun onStart() {
        onServerEvent("Listening on port $listeningPort.")
        onStarted(listeningPort)
        onClientCountChanged(connectionCount())
    }

    override fun onOpen(conn: WebSocket, handshake: ClientHandshake) {
        onClientCountChanged(connectionCount())
        val remoteAddress = conn.remoteSocketAddress?.address?.hostAddress.orEmpty()
        onServerEvent(
            if (remoteAddress.isNotBlank()) {
                "Client connected from $remoteAddress."
            } else {
                "Client connected."
            },
        )
        onClientConnected(remoteAddress, Instant.now().toEpochMilli())
        runCatching {
            conn.send(currentFrame())
        }.onFailure {
            onErrorText(it.message?.takeIf { text -> text.isNotBlank() } ?: "Failed to send initial frame.")
        }
    }

    override fun onClose(conn: WebSocket, code: Int, reason: String, remote: Boolean) {
        val reasonText = reason.trim()
        onServerEvent(formatClientDisconnectMessage(code, reasonText))
        onClientCountChanged(connectionCount())
    }

    override fun onMessage(conn: WebSocket, message: String) {
        val text = message.trim()
        if (text.startsWith("V:")) {
            onVibrationMessage(text)
        }
    }

    override fun onError(conn: WebSocket?, ex: Exception) {
        val message = formatServerErrorMessage(ex.message)
        onServerEvent("Server error: $message")
        onErrorText(message)
    }
}
