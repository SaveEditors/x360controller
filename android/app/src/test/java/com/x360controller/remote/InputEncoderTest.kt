package com.x360controller.remote

import org.junit.Assert.assertEquals
import org.junit.Test

class InputEncoderTest {
    @Test
    fun neutralPacketMatchesDesktopFormatForSlotZero() {
        assertEquals(
            "00807f807f0800000000",
            InputEncoder.encodeHostFrame(ControllerInputState(), 0),
        )
    }

    @Test
    fun buttonsAndTriggersEncodeIntoTheExpectedBytes() {
        val input = ControllerInputState(
            a = true,
            b = true,
            x = true,
            y = true,
            lb = true,
            rb = true,
            back = true,
            start = true,
            guide = true,
            ls = true,
            rs = true,
            lt = 255,
            rt = 255,
            dpadUp = true,
            dpadRight = true,
        )

        assertEquals(
            "00807f807ff1ff01ffff",
            InputEncoder.encodeHostFrame(input, 0),
        )
    }

    @Test
    fun legacyRemoteFrameKeepsTheRPrefixForTheOldPcBridge() {
        assertEquals(
            "R:00807f807f0800000000",
            InputEncoder.encodeLegacyRemoteFrame(ControllerInputState(), 0),
        )
    }
}
