package com.x360controller.remote

import android.content.Context

object ControllerConnectionManagerHolder {
    @Volatile
    private var manager: ControllerConnectionManager? = null

    fun get(context: Context): ControllerConnectionManager {
        return manager ?: synchronized(this) {
            manager ?: ControllerConnectionManager(context.applicationContext).also { created ->
                manager = created
            }
        }
    }
}
