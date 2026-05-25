package com.x360controller.remote

private const val MAX_CLIENT_DETAIL_CHARS = 72
private const val MAX_ERROR_DETAIL_CHARS = 96

internal fun formatConnectedClientCount(count: Int): String {
    return if (count == 1) "1 client connected" else "$count clients connected"
}

internal fun formatWaitingTimeoutMessage(): String {
    return "No client has connected yet. Tap Connect to restart listening."
}

internal fun formatClientDisconnectMessage(code: Int, reason: String): String {
    val trimmedReason = reason.trim()
    return when {
        trimmedReason.isBlank() -> "Client disconnected."
        trimmedReason.contains("pong", ignoreCase = true) -> "Disconnected: no response from client."
        else -> "Client disconnected: ${trimForDisplay(trimmedReason, MAX_CLIENT_DETAIL_CHARS)}."
    }
}

internal fun formatServerErrorMessage(message: String?): String {
    val trimmed = message?.trim().orEmpty()
    return when {
        trimmed.isBlank() -> "Unexpected server error."
        trimmed.contains("pong", ignoreCase = true) -> "No response from client."
        else -> trimForDisplay(trimmed, MAX_ERROR_DETAIL_CHARS)
    }
}

private fun trimForDisplay(text: String, maxChars: Int): String {
    if (text.length <= maxChars) {
        return text
    }
    return text.take(maxChars - 3).trimEnd() + "..."
}
