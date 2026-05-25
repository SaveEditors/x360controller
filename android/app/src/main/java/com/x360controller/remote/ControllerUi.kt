package com.x360controller.remote

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ContentCopy
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.OutlinedTextFieldDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.onClick
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sqrt
import androidx.compose.foundation.verticalScroll

private val HostColorScheme = darkColorScheme(
    primary = Color(0xFF9BD97A),
    onPrimary = Color(0xFF103A00),
    primaryContainer = Color(0xFF234E0D),
    onPrimaryContainer = Color(0xFFBDF69F),
    secondary = Color(0xFFF6C453),
    onSecondary = Color(0xFF3B2900),
    secondaryContainer = Color(0xFF4F3706),
    onSecondaryContainer = Color(0xFFFFE3A7),
    tertiary = Color(0xFF7CB7FF),
    onTertiary = Color(0xFF061625),
    tertiaryContainer = Color(0xFF15304A),
    onTertiaryContainer = Color(0xFFD7EAFF),
    background = Color(0xFF0A0C0E),
    onBackground = Color(0xFFE2E4E4),
    surface = Color(0xFF101417),
    onSurface = Color(0xFFE2E4E4),
    surfaceVariant = Color(0xFF1F262A),
    onSurfaceVariant = Color(0xFFBFC7CB),
    outline = Color(0xFF404649),
    error = Color(0xFFFF8A7E),
    onError = Color(0xFF3A0908),
    errorContainer = Color(0xFF5E1410),
    onErrorContainer = Color(0xFFFFD2CC),
)

// Reusable surfaces.
@Composable
private fun SectionSurface(
    modifier: Modifier = Modifier,
    contentPadding: PaddingValues = PaddingValues(12.dp),
    content: @Composable ColumnScope.() -> Unit,
) {
    Surface(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        color = HostColorScheme.surface,
        border = BorderStroke(1.dp, HostColorScheme.outline.copy(alpha = 0.55f)),
        tonalElevation = 0.dp,
    ) {
        Column(
            modifier = Modifier.padding(contentPadding),
            verticalArrangement = Arrangement.spacedBy(10.dp),
            content = content,
        )
    }
}

@Composable
fun ControllerApp(manager: ControllerConnectionManager) {
    val state by manager.state.collectAsState()
    val scrollState = rememberScrollState()

    MaterialTheme(colorScheme = HostColorScheme) {
        Surface(
            modifier = Modifier.fillMaxSize(),
            color = HostColorScheme.background,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .safeDrawingPadding()
                    .imePadding()
                    .verticalScroll(scrollState)
                    .padding(horizontal = 12.dp, vertical = 12.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Column(
                    modifier = Modifier.fillMaxWidth().widthIn(max = 720.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    TopBar()
                    StatusBanner(state)
                    HostSetupPanel(
                        state = state,
                        onPortChange = { value -> 
                            manager.updateConfig { current ->
                                current.copy(portText = value.filter(Char::isDigit).take(5))
                            }
                        },
                        onSlotChange = { slot ->
                            manager.updateConfig { current -> current.copy(slot = slot) }
                        },
                        onHostingToggle = manager::startStopHosting,
                        onRefreshPhoneIp = manager::refreshPhoneIp,
                    )
                    SettingsCard(
                        state = state,
                        onAutoStartChange = { enabled ->
                            manager.updateConfig { current -> current.copy(autoStartServer = enabled) }
                        },
                        onRememberLastConsoleChange = { enabled ->
                            manager.updateConfig { current -> current.copy(rememberLastConsole = enabled) }
                        },
                    )
                    LastXboxCard(
                        state = state,
                        onConnectRequested = manager::connectListening,
                    )
                    ControllerField(
                        state = state,
                        onInputChange = { input -> manager.updateInput { input } },
                    )
                    FooterHint()
                }
            }
        }
    }
}

@Composable
private fun TopBar() {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(52.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = "x360 Controller",
            fontSize = 22.sp,
            fontWeight = FontWeight.SemiBold,
            color = HostColorScheme.onBackground,
        )
    }
}

@Composable
private fun StatusBanner(state: ControllerAppState) {
    val phase = state.host.phase
    val banner = when (phase) {
        HostingPhase.Stopped -> StatusCopy("Stopped", "Server is not running", HostColorScheme.onSurfaceVariant, HostColorScheme.outline)
        HostingPhase.Starting -> StatusCopy("Starting", state.host.message.ifBlank { "Starting server." }, HostColorScheme.secondary, Color(0x26F6C453))
        HostingPhase.WaitingForXbox -> StatusCopy(
            if (state.host.waitingTimedOut) "Still waiting" else "Waiting for Xbox",
            state.host.message.ifBlank {
                if (state.host.waitingTimedOut) {
                    "No client has connected yet. Tap Connect to restart listening."
                } else {
                    "Listening on port ${state.config.portText.ifBlank { "3000" }}."
                }
            },
            HostColorScheme.secondary,
            Color(0x26F6C453),
        )
        HostingPhase.ConnectedToXbox -> StatusCopy(
            if (state.host.clientCount <= 1) "Client connected" else "${state.host.clientCount} clients connected",
            "Port ${state.config.portText.ifBlank { "3000" }} · slot ${state.config.slot.value}",
            HostColorScheme.primary,
            Color(0x269BD97A),
        )
        HostingPhase.Stopping -> StatusCopy("Stopping", state.host.message.ifBlank { "Stopping server." }, HostColorScheme.tertiary, Color(0x267CB7FF))
        HostingPhase.Error -> StatusCopy("Error", state.host.message.ifBlank { "Unable to start." }, HostColorScheme.error, Color(0x26FF8A7E))
    }

    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        color = HostColorScheme.surface,
        border = BorderStroke(1.dp, HostColorScheme.outline.copy(alpha = 0.55f)),
        tonalElevation = 0.dp,
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(
                modifier = Modifier
                    .size(38.dp)
                    .background(banner.ring, RoundedCornerShape(999.dp)),
                contentAlignment = Alignment.Center,
            ) {
                Box(
                    modifier = Modifier
                        .size(12.dp)
                        .background(banner.dot, RoundedCornerShape(999.dp)),
                )
            }
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(
                    text = banner.label,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.SemiBold,
                    color = HostColorScheme.onSurface,
                )
                Text(
                    text = banner.sub,
                    fontSize = 12.sp,
                    color = HostColorScheme.onSurfaceVariant,
                )
            }
        }
    }
}

private data class StatusCopy(
    val label: String,
    val sub: String,
    val dot: Color,
    val ring: Color,
)

@Composable
private fun HostSetupPanel(
    state: ControllerAppState,
    onPortChange: (String) -> Unit,
    onSlotChange: (SlotOption) -> Unit,
    onHostingToggle: () -> Unit,
    onRefreshPhoneIp: () -> Unit,
) {
    SectionSurface {
        val controlsEnabled = !state.host.phase.isRunning && state.host.phase != HostingPhase.Stopping
        PhoneAddressRow(
            phoneIpText = state.host.phoneIpText,
            onRefreshPhoneIp = onRefreshPhoneIp,
        )
        HorizontalDivider(color = HostColorScheme.outline.copy(alpha = 0.22f))
        BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
            val slotEnabled = controlsEnabled

            if (maxWidth < 420.dp) {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    PortField(
                        value = state.config.portText,
                        onValueChange = onPortChange,
                        enabled = controlsEnabled,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    SlotDropdown(
                        slot = state.config.slot,
                        onSlotChange = onSlotChange,
                        enabled = slotEnabled,
                        modifier = Modifier.fillMaxWidth(),
                    )
                    HostToggleButton(
                        phase = state.host.phase,
                        onClick = onHostingToggle,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            } else {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp), modifier = Modifier.fillMaxWidth()) {
                        PortField(
                            value = state.config.portText,
                            onValueChange = onPortChange,
                            enabled = controlsEnabled,
                            modifier = Modifier.weight(1f),
                        )
                        SlotDropdown(
                            slot = state.config.slot,
                            onSlotChange = onSlotChange,
                            enabled = slotEnabled,
                            modifier = Modifier.width(148.dp),
                        )
                    }
                    HostToggleButton(
                        phase = state.host.phase,
                        onClick = onHostingToggle,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
        }
    }
}

@Composable
private fun PhoneAddressRow(
    phoneIpText: String,
    onRefreshPhoneIp: () -> Unit,
) {
    val clipboardManager = LocalClipboardManager.current
    val value = phoneIpText.ifBlank { "Detecting..." }

    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(
                text = "Server IP",
                fontSize = 11.sp,
                color = HostColorScheme.onSurfaceVariant,
            )
            Text(
                text = value,
                fontSize = 17.sp,
                fontWeight = FontWeight.SemiBold,
                fontFamily = FontFamily.Monospace,
                color = HostColorScheme.onSurface,
            )
            Text(
                text = "Use this address on the Xbox.",
                fontSize = 12.sp,
                color = HostColorScheme.onSurfaceVariant,
            )
        }
        Row(horizontalArrangement = Arrangement.spacedBy(2.dp), verticalAlignment = Alignment.CenterVertically) {
            IconButton(
                onClick = onRefreshPhoneIp,
                modifier = Modifier.size(40.dp),
            ) {
                Icon(imageVector = Icons.Filled.Refresh, contentDescription = "Refresh phone address")
            }
            IconButton(
                onClick = {
                    if (phoneIpText.isNotBlank()) {
                        clipboardManager.setText(AnnotatedString(phoneIpText))
                    }
                },
                enabled = phoneIpText.isNotBlank(),
                modifier = Modifier.size(40.dp),
            ) {
                Icon(imageVector = Icons.Filled.ContentCopy, contentDescription = "Copy phone address")
            }
        }
    }
}

@Composable
private fun PortField(
    value: String,
    onValueChange: (String) -> Unit,
    enabled: Boolean,
    modifier: Modifier = Modifier,
) {
    val focusManager = LocalFocusManager.current

    LaunchedEffect(enabled) {
        if (!enabled) {
            focusManager.clearFocus(force = true)
        }
    }

    OutlinedTextField(
        modifier = modifier,
        value = value,
        onValueChange = { onValueChange(it.filter(Char::isDigit).take(5)) },
        label = { Text("Port") },
        supportingText = { Text("Default 3000.") },
        enabled = enabled,
        singleLine = true,
        shape = RoundedCornerShape(12.dp),
        colors = OutlinedTextFieldDefaults.colors(
            focusedContainerColor = HostColorScheme.surfaceVariant.copy(alpha = 0.60f),
            unfocusedContainerColor = HostColorScheme.surfaceVariant.copy(alpha = 0.48f),
            disabledContainerColor = HostColorScheme.surfaceVariant.copy(alpha = 0.30f),
            disabledTextColor = HostColorScheme.onSurface.copy(alpha = 0.58f),
            disabledBorderColor = HostColorScheme.outline.copy(alpha = 0.28f),
            disabledLabelColor = HostColorScheme.onSurfaceVariant.copy(alpha = 0.58f),
            disabledSupportingTextColor = HostColorScheme.onSurfaceVariant.copy(alpha = 0.58f),
            disabledPlaceholderColor = HostColorScheme.onSurfaceVariant.copy(alpha = 0.48f),
            focusedBorderColor = HostColorScheme.primary,
            unfocusedBorderColor = HostColorScheme.outline.copy(alpha = 0.55f),
            focusedLabelColor = HostColorScheme.primary,
            unfocusedLabelColor = HostColorScheme.onSurfaceVariant,
            cursorColor = HostColorScheme.primary,
        ),
    )
}

@OptIn(androidx.compose.material3.ExperimentalMaterial3Api::class)
@Composable
private fun SlotDropdown(
    slot: SlotOption,
    onSlotChange: (SlotOption) -> Unit,
    enabled: Boolean,
    modifier: Modifier = Modifier,
) {
    var expanded by remember { mutableStateOf(false) }

    LaunchedEffect(enabled) {
        if (!enabled) {
            expanded = false
        }
    }

    Box(modifier = modifier) {
        val labelColor = if (enabled) HostColorScheme.onSurfaceVariant else HostColorScheme.onSurfaceVariant.copy(alpha = 0.58f)
        val valueColor = if (enabled) HostColorScheme.onSurface else HostColorScheme.onSurface.copy(alpha = 0.62f)
        val arrowColor = if (enabled) HostColorScheme.onSurfaceVariant else HostColorScheme.onSurfaceVariant.copy(alpha = 0.58f)
        val borderColor = if (enabled) HostColorScheme.outline.copy(alpha = 0.55f) else HostColorScheme.outline.copy(alpha = 0.28f)
        val containerColor = if (enabled) HostColorScheme.surfaceVariant else HostColorScheme.surfaceVariant.copy(alpha = 0.72f)

        Surface(
            modifier = Modifier
                .fillMaxWidth()
                .heightIn(min = 60.dp),
            shape = RoundedCornerShape(12.dp),
            color = containerColor,
            contentColor = HostColorScheme.onSurface,
            border = BorderStroke(1.dp, borderColor),
            tonalElevation = 0.dp,
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable(enabled = enabled) { expanded = true }
                    .padding(horizontal = 12.dp, vertical = 10.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text(
                        text = "Slot",
                        fontSize = 11.sp,
                        color = labelColor,
                    )
                    Text(
                        text = slot.value.toString(),
                        fontSize = 18.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = valueColor,
                    )
                    Text(
                        text = "Xbox slot 0-3.",
                        fontSize = 12.sp,
                        color = labelColor,
                    )
                }
                Text(
                    text = "▾",
                    fontSize = 18.sp,
                    fontWeight = FontWeight.Bold,
                    color = arrowColor,
                    maxLines = 1,
                )
            }
        }
        DropdownMenu(
            expanded = expanded,
            onDismissRequest = { expanded = false },
            modifier = Modifier.widthIn(min = 148.dp),
        ) {
            SlotOption.all.forEach { option ->
                DropdownMenuItem(
                    text = { Text(option.value.toString()) },
                    onClick = {
                        onSlotChange(option)
                        expanded = false
                    },
                    enabled = enabled,
                )
            }
        }
    }
}

@Composable
private fun HostToggleButton(
    phase: HostingPhase,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val isRunning = phase.isRunning
    val containerColor = when {
        isRunning -> HostColorScheme.errorContainer
        phase == HostingPhase.Error -> HostColorScheme.primaryContainer
        else -> HostColorScheme.primary
    }
    val contentColor = when {
        isRunning -> HostColorScheme.onErrorContainer
        phase == HostingPhase.Error -> HostColorScheme.onPrimaryContainer
        else -> HostColorScheme.onPrimary
    }

    Button(
        onClick = onClick,
        modifier = modifier.height(46.dp),
        colors = ButtonDefaults.buttonColors(
            containerColor = containerColor,
            contentColor = contentColor,
        ),
        shape = RoundedCornerShape(14.dp),
    ) {
        Icon(
            imageVector = if (isRunning) Icons.Filled.Stop else Icons.Filled.PlayArrow,
            contentDescription = null,
        )
        Spacer(modifier = Modifier.width(8.dp))
        Text(
            text = if (isRunning) "Stop server" else "Start server",
        )
    }
}

@Composable
private fun SettingsCard(
    state: ControllerAppState,
    onAutoStartChange: (Boolean) -> Unit,
    onRememberLastConsoleChange: (Boolean) -> Unit,
) {
    SectionSurface {
        ToggleRow(
            label = "Auto-start on launch",
            hint = "Begin listening when the app opens.",
            checked = state.config.autoStartServer,
            onCheckedChange = onAutoStartChange,
        )
        HorizontalDivider(color = HostColorScheme.outline.copy(alpha = 0.22f))
        ToggleRow(
            label = "Remember last Xbox",
            hint = "Reconnect to the most recent console.",
            checked = state.config.rememberLastConsole,
            onCheckedChange = onRememberLastConsoleChange,
        )
    }
}

@Composable
private fun ToggleRow(
    label: String,
    hint: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            Text(
                text = label,
                fontSize = 14.sp,
                fontWeight = FontWeight.Medium,
                color = HostColorScheme.onSurface,
            )
            Text(
                text = hint,
                fontSize = 12.sp,
                color = HostColorScheme.onSurfaceVariant,
            )
        }
        Switch(
            checked = checked,
            onCheckedChange = onCheckedChange,
        )
    }
}

@Composable
private fun LastXboxCard(
    state: ControllerAppState,
    onConnectRequested: () -> Unit,
) {
    val nowMs = rememberRelativeTimeTicker(state.host.lastConsoleSeenMs)
    val value = remember(state.host.lastConsoleIp, state.host.lastConsoleSeenMs, nowMs) {
        if (state.host.lastConsoleIp.isBlank() || state.host.lastConsoleSeenMs <= 0L) {
            "No Xbox has connected yet."
        } else {
            "${state.host.lastConsoleIp} · ${formatRelativeTime(state.host.lastConsoleSeenMs, nowMs)}"
        }
    }

    Surface(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(12.dp),
        color = HostColorScheme.surface,
        border = BorderStroke(1.dp, HostColorScheme.outline.copy(alpha = 0.55f)),
        tonalElevation = 0.dp,
    ) {
        Row(
            modifier = Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.Top,
        ) {
            Box(
                modifier = Modifier
                    .size(34.dp)
                    .background(HostColorScheme.surfaceVariant, RoundedCornerShape(999.dp)),
                contentAlignment = Alignment.Center,
            ) {
                Text(
                    text = "X",
                    fontSize = 14.sp,
                    fontWeight = FontWeight.Bold,
                    color = HostColorScheme.primary,
                    maxLines = 1,
                )
            }
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(
                    text = "Last Xbox",
                    fontSize = 13.sp,
                    fontWeight = FontWeight.Medium,
                    color = HostColorScheme.onSurface,
                )
                Text(
                    text = value,
                    fontSize = 11.sp,
                    color = HostColorScheme.onSurfaceVariant,
                    fontFamily = FontFamily.Monospace,
                )
                if (state.host.lastConsoleIp.isNotBlank()) {
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Surface(
                            shape = RoundedCornerShape(6.dp),
                            color = HostColorScheme.primaryContainer,
                            contentColor = HostColorScheme.onPrimaryContainer,
                            tonalElevation = 0.dp,
                        ) {
                            Text(
                                text = "Paired",
                                modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp),
                                fontSize = 10.sp,
                                fontWeight = FontWeight.Bold,
                                maxLines = 1,
                            )
                        }
                        Button(
                            onClick = onConnectRequested,
                            modifier = Modifier.height(30.dp),
                            colors = ButtonDefaults.buttonColors(
                                containerColor = HostColorScheme.primary,
                                contentColor = HostColorScheme.onPrimary,
                            ),
                            contentPadding = PaddingValues(horizontal = 10.dp, vertical = 0.dp),
                            shape = RoundedCornerShape(8.dp),
                        ) {
                            Icon(
                                imageVector = Icons.Filled.Refresh,
                                contentDescription = null,
                            )
                            Spacer(modifier = Modifier.width(6.dp))
                            Text(
                                text = "Connect",
                                maxLines = 1,
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun rememberRelativeTimeTicker(seenMs: Long): Long {
    var nowMs by remember(seenMs) { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(seenMs) {
        while (true) {
            nowMs = System.currentTimeMillis()
            delay(60_000L)
        }
    }
    return nowMs
}

private fun formatRelativeTime(seenMs: Long, nowMs: Long): String {
    if (seenMs <= 0L || nowMs <= seenMs) {
        return "just now"
    }
    val deltaMs = nowMs - seenMs
    val minutes = deltaMs / 60_000L
    return when {
        minutes < 1L -> "just now"
        minutes < 60L -> "${minutes}m ago"
        minutes < 24L * 60L -> "${minutes / 60L}h ago"
        else -> "${minutes / (24L * 60L)}d ago"
    }
}

@Composable
private fun ControllerField(
    state: ControllerAppState,
    onInputChange: (ControllerInputState) -> Unit,
) {
    SectionSurface {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = "Input map",
                fontSize = 13.sp,
                fontWeight = FontWeight.SemiBold,
                color = HostColorScheme.onSurface,
            )
            Text(
                text = "XInput · slot ${state.config.slot.value}",
                fontSize = 11.sp,
                color = HostColorScheme.onSurfaceVariant,
                fontFamily = FontFamily.Monospace,
            )
        }

        SystemStrip(
            state = state,
            onInputChange = onInputChange,
            modifier = Modifier.fillMaxWidth(),
        )

        GamepadInputMap(
            state = state,
            onInputChange = onInputChange,
        )
    }
}

@Composable
private fun SystemStrip(
    state: ControllerAppState,
    onInputChange: (ControllerInputState) -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        PressButton(
            label = "Back",
            pressed = state.input.back,
            onPressedChange = { pressed -> onInputChange(state.input.copy(back = pressed)) },
            containerColor = HostColorScheme.surfaceVariant,
            pressedContainerColor = HostColorScheme.primaryContainer,
            contentColor = HostColorScheme.onSurface,
            modifier = Modifier.weight(1f),
        )
        PressButton(
            label = "Guide",
            pressed = state.input.guide,
            onPressedChange = { pressed -> onInputChange(state.input.copy(guide = pressed)) },
            containerColor = Color(0xFF173520),
            pressedContainerColor = Color(0xFF255732),
            contentColor = HostColorScheme.onPrimaryContainer,
            modifier = Modifier.weight(1.15f),
        )
        PressButton(
            label = "Start",
            pressed = state.input.start,
            onPressedChange = { pressed -> onInputChange(state.input.copy(start = pressed)) },
            containerColor = HostColorScheme.surfaceVariant,
            pressedContainerColor = HostColorScheme.primaryContainer,
            contentColor = HostColorScheme.onSurface,
            modifier = Modifier.weight(1f),
        )
    }
}

@Composable
private fun GamepadInputMap(
    state: ControllerAppState,
    onInputChange: (ControllerInputState) -> Unit,
) {
    BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
        val pairSpacing = 16.dp
        val pairedClusterMinWidth = 192.dp
        val pairedStickMinWidth = 192.dp
        val clusterSplit = maxWidth >= pairedClusterMinWidth * 2 + pairSpacing
        val stickSplit = maxWidth >= pairedStickMinWidth * 2 + pairSpacing

        Column(
            modifier = Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(16.dp),
        ) {
            ShoulderRow(
                state = state,
                onInputChange = onInputChange,
            )
            ControlPairRow(
                splitWidth = clusterSplit,
                minItemWidth = pairedClusterMinWidth,
                left = {
                    ControlCluster(
                        title = "D-pad",
                        isFaceButtons = false,
                        topPressed = state.input.dpadUp,
                        leftPressed = state.input.dpadLeft,
                        rightPressed = state.input.dpadRight,
                        bottomPressed = state.input.dpadDown,
                        onTopChange = { pressed -> onInputChange(state.input.copy(dpadUp = pressed)) },
                        onLeftChange = { pressed -> onInputChange(state.input.copy(dpadLeft = pressed)) },
                        onRightChange = { pressed -> onInputChange(state.input.copy(dpadRight = pressed)) },
                        onBottomChange = { pressed -> onInputChange(state.input.copy(dpadDown = pressed)) },
                    )
                },
                right = {
                    ControlCluster(
                        title = "Face buttons",
                        isFaceButtons = true,
                        topPressed = state.input.y,
                        leftPressed = state.input.x,
                        rightPressed = state.input.b,
                        bottomPressed = state.input.a,
                        onTopChange = { pressed -> onInputChange(state.input.copy(y = pressed)) },
                        onLeftChange = { pressed -> onInputChange(state.input.copy(x = pressed)) },
                        onRightChange = { pressed -> onInputChange(state.input.copy(b = pressed)) },
                        onBottomChange = { pressed -> onInputChange(state.input.copy(a = pressed)) },
                    )
                },
            )
            ControlPairRow(
                splitWidth = stickSplit,
                minItemWidth = pairedStickMinWidth,
                left = {
                    StickCluster(
                        title = "Left stick",
                        clickLabel = "L3",
                        position = state.input.leftStick,
                        clicked = state.input.ls,
                        onClickChange = { pressed -> onInputChange(state.input.copy(ls = pressed)) },
                        onStickChange = { position -> onInputChange(state.input.copy(leftStick = position)) },
                    )
                },
                right = {
                    StickCluster(
                        title = "Right stick",
                        clickLabel = "R3",
                        position = state.input.rightStick,
                        clicked = state.input.rs,
                        onClickChange = { pressed -> onInputChange(state.input.copy(rs = pressed)) },
                        onStickChange = { position -> onInputChange(state.input.copy(rightStick = position)) },
                    )
                },
            )
        }
    }
}

@Composable
private fun ShoulderRow(
    state: ControllerAppState,
    onInputChange: (ControllerInputState) -> Unit,
) {
    BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
        val buttonWidth = when {
            maxWidth < 320.dp -> 64.dp
            maxWidth < 420.dp -> 72.dp
            else -> 78.dp
        }

        Column(
            modifier = Modifier.fillMaxWidth(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text(
                text = "Shoulders / triggers",
                fontSize = 11.sp,
                color = HostColorScheme.onSurfaceVariant,
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp, Alignment.CenterHorizontally),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                PressButton(
                    label = "LT",
                    pressed = state.input.lt > 0,
                    onPressedChange = { pressed -> onInputChange(state.input.copy(lt = if (pressed) 255 else 0)) },
                    containerColor = Color(0xFF1F2E37),
                    pressedContainerColor = Color(0xFF35586A),
                    contentColor = HostColorScheme.onSurface,
                    modifier = Modifier.width(buttonWidth),
                )
                PressButton(
                    label = "LB",
                    pressed = state.input.lb,
                    onPressedChange = { pressed -> onInputChange(state.input.copy(lb = pressed)) },
                    containerColor = HostColorScheme.surfaceVariant,
                    pressedContainerColor = HostColorScheme.primaryContainer,
                    contentColor = HostColorScheme.onSurface,
                    modifier = Modifier.width(buttonWidth),
                )
                PressButton(
                    label = "RB",
                    pressed = state.input.rb,
                    onPressedChange = { pressed -> onInputChange(state.input.copy(rb = pressed)) },
                    containerColor = HostColorScheme.surfaceVariant,
                    pressedContainerColor = HostColorScheme.primaryContainer,
                    contentColor = HostColorScheme.onSurface,
                    modifier = Modifier.width(buttonWidth),
                )
                PressButton(
                    label = "RT",
                    pressed = state.input.rt > 0,
                    onPressedChange = { pressed -> onInputChange(state.input.copy(rt = if (pressed) 255 else 0)) },
                    containerColor = Color(0xFF39251E),
                    pressedContainerColor = Color(0xFF6B3D2F),
                    contentColor = HostColorScheme.onSurface,
                    modifier = Modifier.width(buttonWidth),
                )
            }
        }
    }
}

@Composable
private fun ControlPairRow(
    splitWidth: Boolean,
    minItemWidth: Dp,
    left: @Composable () -> Unit,
    right: @Composable () -> Unit,
) {
    if (splitWidth) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(16.dp, Alignment.CenterHorizontally),
            verticalAlignment = Alignment.Top,
        ) {
            Box(
                modifier = Modifier
                    .weight(1f)
                    .widthIn(min = minItemWidth, max = 240.dp),
                contentAlignment = Alignment.TopCenter,
            ) {
                left()
            }
            Box(
                modifier = Modifier
                    .weight(1f)
                    .widthIn(min = minItemWidth, max = 240.dp),
                contentAlignment = Alignment.TopCenter,
            ) {
                right()
            }
        }
    } else {
        Column(
            modifier = Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Box(modifier = Modifier.fillMaxWidth(), contentAlignment = Alignment.TopCenter) {
                left()
            }
            Box(modifier = Modifier.fillMaxWidth(), contentAlignment = Alignment.TopCenter) {
                right()
            }
        }
    }
}

@Composable
private fun ShoulderGroup(
    title: String,
    startLabel: String,
    endLabel: String,
    startPressed: Boolean,
    endPressed: Boolean,
    onStartChange: (Boolean) -> Unit,
    onEndChange: (Boolean) -> Unit,
) {
    Column(
        modifier = Modifier.fillMaxWidth().widthIn(max = 220.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(
            text = title,
            fontSize = 11.sp,
            color = HostColorScheme.onSurfaceVariant,
        )
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
            PressButton(
                label = startLabel,
                pressed = startPressed,
                onPressedChange = onStartChange,
                containerColor = if (startLabel == "RT") Color(0xFF39251E) else HostColorScheme.surfaceVariant,
                pressedContainerColor = if (startLabel == "RT") Color(0xFF6B3D2F) else HostColorScheme.secondaryContainer,
                contentColor = HostColorScheme.onSurface,
                modifier = Modifier.weight(1f),
            )
            PressButton(
                label = endLabel,
                pressed = endPressed,
                onPressedChange = onEndChange,
                containerColor = if (endLabel == "LT") Color(0xFF1F2E37) else HostColorScheme.surfaceVariant,
                pressedContainerColor = if (endLabel == "LT") Color(0xFF35586A) else HostColorScheme.secondaryContainer,
                contentColor = HostColorScheme.onSurface,
                modifier = Modifier.weight(1f),
            )
        }
    }
}

private data class DiamondColors(
    val topContainer: Color,
    val topPressedContainer: Color,
    val leftContainer: Color,
    val leftPressedContainer: Color,
    val rightContainer: Color,
    val rightPressedContainer: Color,
    val bottomContainer: Color,
    val bottomPressedContainer: Color,
    val contentColor: Color,
)

private val NeutralDiamondColors = DiamondColors(
    topContainer = Color(0xFF2E363B),
    topPressedContainer = Color(0xFF5D686E),
    leftContainer = Color(0xFF2E363B),
    leftPressedContainer = Color(0xFF5D686E),
    rightContainer = Color(0xFF2E363B),
    rightPressedContainer = Color(0xFF5D686E),
    bottomContainer = Color(0xFF2E363B),
    bottomPressedContainer = Color(0xFF5D686E),
    contentColor = Color(0xFFF4F7F8),
)

private val FaceDiamondColors = DiamondColors(
    topContainer = Color(0xFF75642A),
    topPressedContainer = Color(0xFF947D34),
    leftContainer = Color(0xFF2A5670),
    leftPressedContainer = Color(0xFF3E748D),
    rightContainer = Color(0xFF74372B),
    rightPressedContainer = Color(0xFF915146),
    bottomContainer = Color(0xFF346241),
    bottomPressedContainer = Color(0xFF4A7D59),
    contentColor = Color.White,
)

@Composable
private fun ControlCluster(
    title: String,
    isFaceButtons: Boolean,
    topPressed: Boolean,
    leftPressed: Boolean,
    rightPressed: Boolean,
    bottomPressed: Boolean,
    onTopChange: (Boolean) -> Unit,
    onLeftChange: (Boolean) -> Unit,
    onRightChange: (Boolean) -> Unit,
    onBottomChange: (Boolean) -> Unit,
) {
    BoxWithConstraints(modifier = Modifier.fillMaxWidth().widthIn(min = 192.dp, max = 240.dp)) {
        val tileSize = when {
            maxWidth < 196.dp -> 50.dp
            maxWidth < 220.dp -> 52.dp
            else -> 54.dp
        }
        val labels = if (isFaceButtons) {
            listOf("Y", "X", "B", "A")
        } else {
            listOf("Up", "Left", "Right", "Down")
        }
        val colors = if (isFaceButtons) FaceDiamondColors else NeutralDiamondColors

        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
        Text(
            text = title,
            fontSize = 11.sp,
            color = HostColorScheme.onSurfaceVariant,
        )
            Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(6.dp)) {
                Row(horizontalArrangement = Arrangement.Center, modifier = Modifier.fillMaxWidth()) {
                    Spacer(modifier = Modifier.requiredSize(tileSize))
                    PadButton(
                        label = labels[0],
                        pressed = topPressed,
                        onPressedChange = onTopChange,
                        containerColor = colors.topContainer,
                        pressedContainerColor = colors.topPressedContainer,
                        contentColor = colors.contentColor,
                        modifier = Modifier.requiredSize(tileSize),
                    )
                    Spacer(modifier = Modifier.requiredSize(tileSize))
                }
                Row(horizontalArrangement = Arrangement.Center, modifier = Modifier.fillMaxWidth()) {
                    PadButton(
                        label = labels[1],
                        pressed = leftPressed,
                        onPressedChange = onLeftChange,
                        containerColor = colors.leftContainer,
                        pressedContainerColor = colors.leftPressedContainer,
                        contentColor = colors.contentColor,
                        modifier = Modifier.requiredSize(tileSize),
                    )
                    Spacer(modifier = Modifier.requiredSize(tileSize))
                    PadButton(
                        label = labels[2],
                        pressed = rightPressed,
                        onPressedChange = onRightChange,
                        containerColor = colors.rightContainer,
                        pressedContainerColor = colors.rightPressedContainer,
                        contentColor = colors.contentColor,
                        modifier = Modifier.requiredSize(tileSize),
                    )
                }
                Row(horizontalArrangement = Arrangement.Center, modifier = Modifier.fillMaxWidth()) {
                    Spacer(modifier = Modifier.requiredSize(tileSize))
                    PadButton(
                        label = labels[3],
                        pressed = bottomPressed,
                        onPressedChange = onBottomChange,
                        containerColor = colors.bottomContainer,
                        pressedContainerColor = colors.bottomPressedContainer,
                        contentColor = colors.contentColor,
                        modifier = Modifier.requiredSize(tileSize),
                    )
                    Spacer(modifier = Modifier.requiredSize(tileSize))
                }
            }
        }
    }
}

@Composable
private fun StickCluster(
    title: String,
    clickLabel: String,
    position: StickPosition,
    clicked: Boolean,
    onClickChange: (Boolean) -> Unit,
    onStickChange: (StickPosition) -> Unit,
) {
    BoxWithConstraints(modifier = Modifier.fillMaxWidth().widthIn(min = 192.dp, max = 240.dp)) {
        val padSize = when {
            maxWidth < 200.dp -> 126.dp
            maxWidth < 220.dp -> 132.dp
            else -> 136.dp
        }

        Column(
            modifier = Modifier.fillMaxWidth(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Text(
                text = title,
                fontSize = 11.sp,
                color = HostColorScheme.onSurfaceVariant,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            StickPad(
                position = position,
                onStickChange = onStickChange,
                modifier = Modifier.requiredSize(padSize),
            )
            PressButton(
                label = clickLabel,
                pressed = clicked,
                onPressedChange = onClickChange,
                containerColor = HostColorScheme.surfaceVariant,
                pressedContainerColor = HostColorScheme.tertiaryContainer,
                contentColor = HostColorScheme.onSurface,
                modifier = Modifier.widthIn(min = 88.dp, max = 112.dp),
            )
        }
    }
}

@Composable
private fun StickPad(
    position: StickPosition,
    onStickChange: (StickPosition) -> Unit,
    modifier: Modifier = Modifier,
) {
    val colorScheme = MaterialTheme.colorScheme
    var padSize by remember { mutableStateOf(IntSize.Zero) }
    val onStickChangeState by rememberUpdatedState(onStickChange)

    Surface(
        modifier = modifier
            .onSizeChanged { padSize = it }
            .pointerInput(Unit) {
                detectDragGestures(
                    onDragStart = { offset -> onStickChangeState(offsetToStick(offset, padSize)) },
                    onDrag = { change, _ -> onStickChangeState(offsetToStick(change.position, padSize)) },
                    onDragEnd = { onStickChangeState(StickPosition()) },
                    onDragCancel = { onStickChangeState(StickPosition()) },
                )
            },
        shape = RoundedCornerShape(16.dp),
        color = colorScheme.surfaceVariant,
        border = BorderStroke(1.dp, colorScheme.outline.copy(alpha = 0.60f)),
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(8.dp),
            contentAlignment = Alignment.Center,
        ) {
            Canvas(modifier = Modifier.fillMaxSize()) {
                val dimension = min(size.width, size.height)
                val radius = (dimension / 2f) - 8f
                val knobRadius = radius * 0.28f
                val center = Offset(size.width / 2f, size.height / 2f)
                val knobOffset = Offset(
                    x = center.x + (position.x / 32767f) * radius * 0.72f,
                    y = center.y - (position.y / 32767f) * radius * 0.72f,
                )

                drawCircle(
                    color = Color(0xFF0D1318),
                    radius = radius,
                    center = center,
                )
                drawCircle(
                    color = colorScheme.outline.copy(alpha = 0.75f),
                    radius = radius,
                    center = center,
                    style = Stroke(width = 3.5f, cap = StrokeCap.Round),
                )
                drawLine(
                    color = colorScheme.outline.copy(alpha = 0.40f),
                    start = Offset(center.x - radius * 0.55f, center.y),
                    end = Offset(center.x + radius * 0.55f, center.y),
                    strokeWidth = 2f,
                    cap = StrokeCap.Round,
                )
                drawLine(
                    color = colorScheme.outline.copy(alpha = 0.40f),
                    start = Offset(center.x, center.y - radius * 0.55f),
                    end = Offset(center.x, center.y + radius * 0.55f),
                    strokeWidth = 2f,
                    cap = StrokeCap.Round,
                )
                drawCircle(
                    color = colorScheme.primary,
                    radius = knobRadius,
                    center = knobOffset,
                )
                drawCircle(
                    color = colorScheme.onPrimary,
                    radius = knobRadius * 0.45f,
                    center = knobOffset,
                )
            }
        }
    }
}

private fun offsetToStick(offset: Offset, size: IntSize): StickPosition {
    if (size.width == 0 || size.height == 0) {
        return StickPosition()
    }
    val width = size.width.toFloat()
    val height = size.height.toFloat()
    val centerX = width / 2f
    val centerY = height / 2f
    val radius = (min(width, height) / 2f) - 8f
    if (radius <= 0f) {
        return StickPosition()
    }
    val dx = (offset.x - centerX).coerceIn(-radius, radius)
    val dy = (offset.y - centerY).coerceIn(-radius, radius)
    val distance = sqrt(dx * dx + dy * dy)
    val scale = if (distance > radius) radius / distance else 1f
    val x = (dx * scale / radius * 32767f).roundToInt().coerceIn(-32768, 32767)
    val y = ((-dy * scale) / radius * 32767f).roundToInt().coerceIn(-32768, 32767)
    return StickPosition(x = x, y = y)
}

@Composable
private fun PadButton(
    label: String,
    pressed: Boolean,
    onPressedChange: (Boolean) -> Unit,
    containerColor: Color,
    pressedContainerColor: Color,
    contentColor: Color,
    modifier: Modifier = Modifier,
) {
    val onPressedChangeState by rememberUpdatedState(onPressedChange)
    Surface(
        modifier = modifier
            .semantics(mergeDescendants = true) {
                role = Role.Button
                onClick(label = label) {
                    onPressedChangeState(true)
                    onPressedChangeState(false)
                    true
                }
            }
            .pointerInput(label) {
                detectTapGestures(
                    onPress = {
                        onPressedChangeState(true)
                        try {
                            tryAwaitRelease()
                        } finally {
                            onPressedChangeState(false)
                        }
                    },
                )
            },
        shape = RoundedCornerShape(10.dp),
        color = if (pressed) pressedContainerColor else containerColor,
        contentColor = contentColor,
        tonalElevation = if (pressed) 3.dp else 0.dp,
        shadowElevation = if (pressed) 1.dp else 0.dp,
        border = BorderStroke(1.dp, HostColorScheme.outline.copy(alpha = 0.60f)),
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 6.dp),
            contentAlignment = Alignment.Center,
        ) {
        Text(
            text = label,
            fontSize = 12.sp,
            fontWeight = FontWeight.SemiBold,
            color = contentColor,
        )
    }
}
}

@Composable
private fun PressButton(
    label: String,
    pressed: Boolean,
    onPressedChange: (Boolean) -> Unit,
    containerColor: Color,
    pressedContainerColor: Color,
    contentColor: Color,
    modifier: Modifier = Modifier,
) {
    PadButton(
        label = label,
        pressed = pressed,
        onPressedChange = onPressedChange,
        containerColor = containerColor,
        pressedContainerColor = pressedContainerColor,
        contentColor = contentColor,
        modifier = modifier.height(48.dp),
    )
}

@Composable
private fun FooterHint() {
    val uriHandler = LocalUriHandler.current

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 2.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        Text(
            text = "Github.com/SaveEditors",
            fontSize = 11.sp,
            fontWeight = FontWeight.Bold,
            fontStyle = FontStyle.Italic,
            color = Color.Green.copy(alpha = 0.2f),
            textAlign = TextAlign.Center,
        )
        Text(
            text = "Support Us On Ko-Fi: ko-fi.com/xecli",
            modifier = Modifier
                .fillMaxWidth()
                .clickable { uriHandler.openUri("https://ko-fi.com/xecli") },
            fontSize = 12.sp,
            fontWeight = FontWeight.SemiBold,
            fontStyle = FontStyle.Italic,
            color = Color.White.copy(alpha = 0.76f),
            textAlign = TextAlign.Center,
        )
        Text(
            text = "All donations go towards development.",
            modifier = Modifier.fillMaxWidth(),
            fontSize = 11.sp,
            fontStyle = FontStyle.Italic,
            color = Color.White.copy(alpha = 0.52f),
            textAlign = TextAlign.Center,
        )
    }
}
