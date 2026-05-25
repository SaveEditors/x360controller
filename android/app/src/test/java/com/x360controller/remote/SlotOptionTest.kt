package com.x360controller.remote

import org.junit.Assert.assertEquals
import org.junit.Test

class SlotOptionTest {
    @Test
    fun slotOptionsCoverZeroThroughThree() {
        assertEquals(listOf(0, 1, 2, 3), SlotOption.all.map { it.value })
    }
}
