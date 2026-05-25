package com.x360controller.remote

import android.content.Context
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.flow.updateAndGet
import kotlinx.coroutines.launch
import java.util.concurrent.atomic.AtomicBoolean

private const val WAIT_TIMEOUT_MS = 25_000L
private const val CONSOLE_CONFIRMATION_MS = 2_500L

class ControllerConnectionManager(context: Context) : AutoCloseable {
    private val appContext = context.applicationContext
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val settingsStore = HostSettingsStore(appContext.hostSettingsDataStore)
    private val autoStartHandled = AtomicBoolean(false)

    @Volatile
    private var hostServer: XboxHostWebSocketServer? = null

    @Volatile
    private var broadcastLoop: Job? = null

    @Volatile
    private var waitTimeoutJob: Job? = null

    @Volatile
    private var consoleConfirmationJob: Job? = null

    @Volatile
    private var pendingConsoleIp: String? = null

    @Volatile
    private var pendingConsoleSeenMs: Long = 0L

    private val _state = MutableStateFlow(ControllerAppState())
    val state: StateFlow<ControllerAppState> = _state.asStateFlow()

    init {
        scope.launch {
            val initial = settingsStore.settingsFlow.first()
            applyPersistedSettings(initial)
            if (initial.autoStartServer && autoStartHandled.compareAndSet(false, true)) {
                startHosting()
            }
            settingsStore.settingsFlow.collect { snapshot ->
                applyPersistedSettings(snapshot)
            }
        }
        refreshPhoneIp()
    }

    fun updateConfig(transform: (ConnectionConfig) -> ConnectionConfig) {
        val updated = _state.updateAndGet { current ->
            current.copy(config = transform(current.config))
        }

        scope.launch {
            settingsStore.saveConfig(
                portText = updated.config.portText,
                slot = updated.config.slot,
                autoStartServer = updated.config.autoStartServer,
                rememberLastConsole = updated.config.rememberLastConsole,
            )
        }

        if (!updated.config.rememberLastConsole) {
            cancelPendingConsoleConfirmation()
            _state.update { current ->
                current.copy(
                    host = current.host.copy(
                        lastConsoleIp = "",
                        lastConsoleSeenMs = 0L,
                    ),
                )
            }
        }

        if (updated.host.phase.isRunning) {
            broadcastCurrentFrame()
        }
    }

    fun updateInput(transform: (ControllerInputState) -> ControllerInputState) {
        val updated = _state.updateAndGet { current ->
            current.copy(input = transform(current.input))
        }
        if (updated.host.phase.isRunning) {
            broadcastCurrentFrame(updated)
        }
    }

    fun refreshPhoneIp() {
        scope.launch {
            val addressSummary = LocalNetworkAddressResolver.currentIpv4Addresses()
            _state.update { current ->
                current.copy(
                    host = current.host.copy(
                        phoneIpText = addressSummary.primaryAddress.orEmpty(),
                        localIpv4Addresses = addressSummary.allAddresses,
                    ),
                )
            }
        }
    }

    fun startStopHosting() {
        when (_state.value.host.phase) {
            HostingPhase.Starting,
            HostingPhase.WaitingForXbox,
            HostingPhase.ConnectedToXbox,
            HostingPhase.Stopping -> stopHosting()
            else -> startHosting()
        }
    }

    fun connectListening() {
        val config = _state.value.config
        val port = ConnectionEndpointValidator.normalizePort(config.portText)
        if (port == null) {
            setHostStatus(
                phase = HostingPhase.Error,
                message = "Enter a port from 1 to 65535.",
            )
            return
        }

        scope.launch {
            clearTransientConnectionState()
            val server = hostServer
            if (server != null) {
                setHostStatus(
                    phase = HostingPhase.Stopping,
                    message = "Restarting listening on port $port...",
                    clientCount = 0,
                    waitingTimedOut = false,
                )
                stopBroadcastLoop()
                runCatching {
                    server.stop()
                }
                hostServer = null
            }
            launchHostingServer(port, "Starting server on port $port...")
        }
    }

    private fun startHosting() {
        val config = _state.value.config
        val port = ConnectionEndpointValidator.normalizePort(config.portText)
        if (port == null) {
            setHostStatus(
                phase = HostingPhase.Error,
                message = "Enter a port from 1 to 65535.",
            )
            return
        }

        if (hostServer != null) {
            return
        }

        launchHostingServer(port, "Starting server on port $port...")
    }

    private fun stopHosting() {
        clearWaitTimeout()
        cancelPendingConsoleConfirmation()
        val server = hostServer
        if (server == null) {
            setHostStatus(
                phase = HostingPhase.Stopped,
                message = "Stopped.",
                clientCount = 0,
                waitingTimedOut = false,
            )
            return
        }

        scope.launch {
            setHostStatus(
                phase = HostingPhase.Stopping,
                message = "Stopping server...",
                waitingTimedOut = false,
            )
            clearWaitTimeout()
            stopBroadcastLoop()
            runCatching {
                server.stop()
            }
            updateServerEvent("Server stopped.")
            hostServer = null
            _state.update { current ->
                current.copy(
                    host = current.host.copy(
                        phase = HostingPhase.Stopped,
                        message = "Stopped.",
                        clientCount = 0,
                        waitingTimedOut = false,
                    ),
                )
            }
        }
    }

    private fun launchHostingServer(port: Int, startingMessage: String) {
        if (hostServer != null) {
            return
        }

        scope.launch {
            updateServerEvent("Starting server on port $port.")
            setHostStatus(
                phase = HostingPhase.Starting,
                message = startingMessage,
                clientCount = 0,
                waitingTimedOut = false,
            )

            val server = buildHostServer(port)
            hostServer = server
            try {
                server.start()
            } catch (t: Throwable) {
                hostServer = null
                clearWaitTimeout()
                cancelPendingConsoleConfirmation()
                stopBroadcastLoop()
                val message = t.message?.takeIf { it.isNotBlank() } ?: "Could not start server."
                updateServerEvent(message)
                setHostStatus(
                    phase = HostingPhase.Error,
                    message = message,
                    waitingTimedOut = false,
                )
            }
        }
    }

    private fun buildHostServer(port: Int): XboxHostWebSocketServer {
        return XboxHostWebSocketServer(
            port = port,
            currentFrame = { currentFrameForState(_state.value) },
            onClientCountChanged = { count ->
                if (count == 0) {
                    cancelPendingConsoleConfirmation()
                }
                val phase = if (count > 0) HostingPhase.ConnectedToXbox else HostingPhase.WaitingForXbox
                val message = if (count > 0) {
                    formatConnectedClientCount(count)
                } else {
                    "Waiting for connection on port $port."
                }
                setHostStatus(
                    phase = phase,
                    message = message,
                    clientCount = count,
                    waitingTimedOut = false,
                )
                if (count > 0) {
                    clearWaitTimeout()
                } else {
                    startWaitTimeout()
                }
            },
            onVibrationMessage = { text ->
                val vibrationMessage = text.trim().takeIf { value -> value.isNotBlank() && value != "V: none" }.orEmpty()
                _state.update { current ->
                    current.copy(
                        host = current.host.copy(
                            vibrationMessage = vibrationMessage,
                        ),
                    )
                }
            },
            onClientConnected = { ip, seenMs ->
                trackPotentialConsoleConnection(ip, seenMs)
            },
            onServerEvent = { text ->
                updateServerEvent(text)
            },
            onStarted = { listeningPort ->
                val count = hostServer?.connectionCount() ?: 0
                val phase = if (count > 0) HostingPhase.ConnectedToXbox else HostingPhase.WaitingForXbox
                val message = if (count > 0) {
                    formatConnectedClientCount(count)
                } else {
                    "Listening on port $listeningPort."
                }
                setHostStatus(
                    phase = phase,
                    message = message,
                    clientCount = count,
                    waitingTimedOut = false,
                )
                if (count > 0) {
                    clearWaitTimeout()
                } else {
                    startWaitTimeout()
                }
                startBroadcastLoop()
            },
            onErrorText = { text ->
                val message = formatServerErrorMessage(text)
                updateServerEvent("Server error: $message")
                setHostStatus(
                    phase = HostingPhase.Error,
                    message = message,
                    waitingTimedOut = false,
                )
            },
        )
    }

    private fun startBroadcastLoop() {
        stopBroadcastLoop()
        broadcastLoop = scope.launch {
            while (true) {
                val state = _state.value
                if (!state.host.phase.isRunning) {
                    break
                }
                broadcastCurrentFrame(state)
                delay(16L)
            }
        }
    }

    private fun stopBroadcastLoop() {
        broadcastLoop?.cancel()
        broadcastLoop = null
    }

    private fun startWaitTimeout() {
        clearWaitTimeout()
        waitTimeoutJob = scope.launch {
            delay(WAIT_TIMEOUT_MS)
            val current = _state.value
            if (hostServer == null) {
                return@launch
            }
            if (current.host.phase != HostingPhase.WaitingForXbox || current.host.clientCount > 0) {
                return@launch
            }
            setHostStatus(
                phase = HostingPhase.WaitingForXbox,
                message = formatWaitingTimeoutMessage(),
                clientCount = 0,
                waitingTimedOut = true,
            )
        }
    }

    private fun clearWaitTimeout() {
        waitTimeoutJob?.cancel()
        waitTimeoutJob = null
    }

    private fun cancelPendingConsoleConfirmation() {
        consoleConfirmationJob?.cancel()
        consoleConfirmationJob = null
        pendingConsoleIp = null
        pendingConsoleSeenMs = 0L
    }

    private fun clearTransientConnectionState() {
        clearWaitTimeout()
        cancelPendingConsoleConfirmation()
        _state.update { current ->
            current.copy(
                host = current.host.copy(
                    waitingTimedOut = false,
                    lastServerEvent = "",
                ),
            )
        }
    }

    private fun trackPotentialConsoleConnection(ip: String, seenMs: Long) {
        if (ip.isBlank()) {
            return
        }
        pendingConsoleIp = ip
        pendingConsoleSeenMs = seenMs
        consoleConfirmationJob?.cancel()
        consoleConfirmationJob = scope.launch {
            delay(CONSOLE_CONFIRMATION_MS)
            val currentIp = pendingConsoleIp
            val currentSeenMs = pendingConsoleSeenMs
            val current = _state.value
            if (currentIp.isNullOrBlank() || currentSeenMs <= 0L) {
                return@launch
            }
            if (!current.config.rememberLastConsole) {
                return@launch
            }
            if (hostServer == null || current.host.clientCount <= 0) {
                return@launch
            }
            _state.update { snapshot ->
                snapshot.copy(
                    host = snapshot.host.copy(
                        lastConsoleIp = currentIp,
                        lastConsoleSeenMs = currentSeenMs,
                    ),
                )
            }
            settingsStore.recordLastConsole(currentIp, currentSeenMs)
        }
    }

    private fun broadcastCurrentFrame(state: ControllerAppState = _state.value) {
        val server = hostServer ?: return
        if (!state.host.phase.isRunning) {
            return
        }
        server.broadcast(currentFrameForState(state))
    }

    private fun currentFrameForState(state: ControllerAppState): String {
        return InputEncoder.encodeHostFrame(state.input, state.config.slot.value)
    }

    private fun applyPersistedSettings(snapshot: HostSettingsSnapshot) {
        val updated = _state.updateAndGet { current ->
            current.copy(
                config = current.config.copy(
                    portText = snapshot.portText,
                    slot = snapshot.slot,
                    autoStartServer = snapshot.autoStartServer,
                    rememberLastConsole = snapshot.rememberLastConsole,
                ),
                host = current.host.copy(
                    lastConsoleIp = snapshot.lastConsoleIp,
                    lastConsoleSeenMs = snapshot.lastConsoleSeenMs,
                ),
            )
        }

        if (!updated.config.rememberLastConsole && (snapshot.lastConsoleIp.isNotBlank() || snapshot.lastConsoleSeenMs != 0L)) {
            _state.update { current ->
                current.copy(
                    host = current.host.copy(
                        lastConsoleIp = "",
                        lastConsoleSeenMs = 0L,
                    ),
                )
            }
        }
    }

    private fun setHostStatus(
        phase: HostingPhase,
        message: String,
        clientCount: Int? = null,
        waitingTimedOut: Boolean? = null,
    ) {
        _state.update { current ->
            current.copy(
                host = current.host.copy(
                    phase = phase,
                    message = message,
                    clientCount = clientCount ?: current.host.clientCount,
                    waitingTimedOut = waitingTimedOut ?: current.host.waitingTimedOut,
                ),
            )
        }
    }

    private fun updateServerEvent(message: String) {
        if (message.isBlank()) {
            return
        }
        _state.update { current ->
            current.copy(
                host = current.host.copy(
                    lastServerEvent = message,
                ),
            )
        }
    }

    override fun close() {
        clearWaitTimeout()
        cancelPendingConsoleConfirmation()
        stopBroadcastLoop()
        val server = hostServer
        hostServer = null
        if (server != null) {
            runCatching { server.stop() }
        }
        scope.cancel()
    }
}
