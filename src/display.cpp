#include "display.hpp"
#include "catalog.hpp"

#include <algorithm>
#include <cstdlib>

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define CloseWindow DinerWinCloseWindow
#define ShowCursor DinerWinShowCursor
#define DrawText DinerWinDrawText
#define DrawTextEx DinerWinDrawTextEx
#define LoadImage DinerWinLoadImage
#define PlaySound DinerWinPlaySound
#define Rectangle DinerWinRectangle
#include <windows.h>
#undef Rectangle
#undef PlaySound
#undef LoadImage
#undef DrawTextEx
#undef DrawText
#undef ShowCursor
#undef CloseWindow

namespace diner {
namespace {

bool coversMonitor() {
    const auto window = static_cast<HWND>(GetWindowHandle());
    if (!window || (GetWindowLongPtrW(window, GWL_STYLE) & (WS_CAPTION | WS_THICKFRAME)))
        return false;
    MONITORINFO monitor{};
    monitor.cbSize = sizeof(monitor);
    RECT client{};
    POINT origin{};
    if (!GetMonitorInfoW(MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST), &monitor) ||
        !GetClientRect(window, &client) || !ClientToScreen(window, &origin))
        return false;
    // DPI conversions can round a window edge by one pixel.
    const auto& rect = monitor.rcMonitor;
    return std::abs(origin.x - rect.left) <= 1 && std::abs(origin.y - rect.top) <= 1 &&
           std::abs(origin.x + client.right - rect.right) <= 1 &&
           std::abs(origin.y + client.bottom - rect.bottom) <= 1;
}

void centerOnMonitor(int monitor, int windowWidth, int windowHeight) {
    const auto pos = GetMonitorPosition(monitor);
    SetWindowPosition(static_cast<int>(pos.x) + std::max(0, (GetMonitorWidth(monitor) - windowWidth) / 2),
                      static_cast<int>(pos.y) + std::max(0, (GetMonitorHeight(monitor) - windowHeight) / 2));
}

} // namespace

bool configureDisplay(const DisplayMode& mode) {
    if (GetMonitorCount() == 0)
        return false;
    const int monitor = std::max(0, GetCurrentMonitor());
    const bool borderless = IsWindowState(FLAG_BORDERLESS_WINDOWED_MODE);
    if (mode.fullscreen && borderless && coversMonitor())
        return true;
    if (borderless)
        ToggleBorderlessWindowed();
    if (IsWindowMaximized() || IsWindowMinimized())
        RestoreWindow();

    if (!mode.fullscreen) {
        SetWindowSize(mode.width, mode.height);
        centerOnMonitor(monitor, mode.width, mode.height);
        return !IsWindowState(FLAG_BORDERLESS_WINDOWED_MODE);
    }

    // Windows can lose the exclusive video mode on focus or resolution changes.
    // Keep the monitor mode and let the renderer handle the resolution preset.
    centerOnMonitor(monitor, GetScreenWidth(), GetScreenHeight());
    ToggleBorderlessWindowed();
    if (coversMonitor()) {
        ClearWindowState(FLAG_WINDOW_TOPMOST);
        return true;
    }
    ToggleBorderlessWindowed();
    return false;
}

} // namespace diner
