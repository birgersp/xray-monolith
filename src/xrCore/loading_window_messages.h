#pragma once

#include "xrCore_platform.h"

inline void service_loading_window_messages()
{
    static thread_local DWORD last_service = 0;
    const DWORD now = GetTickCount();
    if (now - last_service < 100)
        return;

    last_service = now;
    // Let Windows and Wine service the window without removing queued input
    // or dispatching gameplay events from inside a loader.
    MSG message;
    PeekMessageW(&message, nullptr, 0, 0, PM_NOREMOVE);
}
