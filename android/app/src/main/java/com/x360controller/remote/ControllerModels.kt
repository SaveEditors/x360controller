package com.x360controller.remote

enum class HostingPhase {
    Stopped,
    Starting,
    WaitingForXbox,
    ConnectedToXbox,
    Stopping,
    Error,
}

val HostingPhase.isRunning: Boolean
    get() = this == HostingPhase.Starting || this == HostingPhase.WaitingForXbox || this == HostingPhase.ConnectedToXbox

enum class SlotOption(val value: Int) {
    Slot0(0),
    Slot1(1),
    Slot2(2),
    Slot3(3),
    ;

    companion object {
        fun fromValue(value: Int): SlotOption = entries.firstOrNull { it.value == value } ?: Slot0
        val all: List<SlotOption> = entries.toList()
    }
}

data class ConnectionConfig(
    val portText: String = "3000",
    val slot: SlotOption = SlotOption.Slot0,
    val autoStartServer: Boolean = false,
    val rememberLastConsole: Boolean = true,
)

data class HostStatusState(
    val phase: HostingPhase = HostingPhase.Stopped,
    val message: String = "Stopped",
    val vibrationMessage: String = "",
    val clientCount: Int = 0,
    val waitingTimedOut: Boolean = false,
    val phoneIpText: String = "",
    val localIpv4Addresses: List<String> = emptyList(),
    val lastConsoleIp: String = "",
    val lastConsoleSeenMs: Long = 0L,
    val lastServerEvent: String = "",
)

data class ControllerAppState(
    val config: ConnectionConfig = ConnectionConfig(),
    val host: HostStatusState = HostStatusState(),
    val input: ControllerInputState = ControllerInputState(),
)
