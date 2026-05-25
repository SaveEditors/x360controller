package com.x360controller.remote

data class StickPosition(
    val x: Int = 0,
    val y: Int = 0,
)

data class ControllerInputState(
    val leftStick: StickPosition = StickPosition(),
    val rightStick: StickPosition = StickPosition(),
    val a: Boolean = false,
    val b: Boolean = false,
    val x: Boolean = false,
    val y: Boolean = false,
    val dpadUp: Boolean = false,
    val dpadDown: Boolean = false,
    val dpadLeft: Boolean = false,
    val dpadRight: Boolean = false,
    val lb: Boolean = false,
    val rb: Boolean = false,
    val back: Boolean = false,
    val start: Boolean = false,
    val guide: Boolean = false,
    val ls: Boolean = false,
    val rs: Boolean = false,
    val lt: Int = 0,
    val rt: Int = 0,
)

object InputEncoder {
    fun encodeHostFrame(input: ControllerInputState, slot: Int): String {
        require(slot in 0..3) { "slot must be between 0 and 3" }
        return buildString(20) {
            append('0')
            append(slot)
            append(axisToHex(input.leftStick.x))
            append(axisToHex(input.leftStick.y, inverted = true))
            append(axisToHex(input.rightStick.x))
            append(axisToHex(input.rightStick.y, inverted = true))
            append(byteToHex(buttonNibble(input)))
            append(byteToHex(systemBits(input)))
            append(byteToHex(if (input.guide) 0x01 else 0x00))
            append(byteToHex(clampByte(input.lt)))
            append(byteToHex(clampByte(input.rt)))
        }
    }

    fun encodeLegacyRemoteFrame(input: ControllerInputState, slot: Int): String {
        return "R:" + encodeHostFrame(input, slot)
    }

    private fun buttonNibble(input: ControllerInputState): Int {
        val face = buildFaceBits(input)
        val hat = hatFromButtons(input.dpadUp, input.dpadDown, input.dpadLeft, input.dpadRight)
        return face or (hat and 0x0F)
    }

    private fun buildFaceBits(input: ControllerInputState): Int {
        var value = 0
        if (input.x) value = value or 0x10
        if (input.a) value = value or 0x20
        if (input.b) value = value or 0x40
        if (input.y) value = value or 0x80
        return value
    }

    private fun systemBits(input: ControllerInputState): Int {
        var value = 0
        if (input.lb) value = value or 0x01
        if (input.rb) value = value or 0x02
        if (input.lt > 0) value = value or 0x04
        if (input.rt > 0) value = value or 0x08
        if (input.back) value = value or 0x10
        if (input.start) value = value or 0x20
        if (input.ls) value = value or 0x40
        if (input.rs) value = value or 0x80
        return value
    }

    private fun hatFromButtons(up: Boolean, down: Boolean, left: Boolean, right: Boolean): Int {
        if (up && right) return 1
        if (down && right) return 3
        if (down && left) return 5
        if (up && left) return 7
        if (up) return 0
        if (right) return 2
        if (down) return 4
        if (left) return 6
        return 8
    }

    private fun axisToHex(value: Int, inverted: Boolean = false): String {
        val byteValue = if (inverted) yAxisToByte(value) else axisToByte(value)
        return byteToHex(byteValue)
    }

    private fun axisToByte(value: Int): Int {
        val clamped = value.coerceIn(-32768, 32767)
        return if (clamped >= 0) {
            128 + Math.floorDiv(clamped * 127, 32767)
        } else {
            128 + Math.floorDiv(clamped * 128, 32768)
        }
    }

    private fun yAxisToByte(value: Int): Int {
        val clamped = value.coerceIn(-32768, 32767)
        return if (clamped >= 0) {
            127 - Math.floorDiv(clamped * 127, 32767)
        } else {
            127 - Math.floorDiv(clamped * 128, 32768)
        }
    }

    private fun clampByte(value: Int): Int = value.coerceIn(0, 255)

    private fun byteToHex(value: Int): String = value.coerceIn(0, 255).toString(16).padStart(2, '0')
}
