<div align="center">
    <pre>
    __         .__           .__  .__   
    |  | __ ____|  |__   ____ |  | |  |  
    |  |/ // ___\|  |  \_/ __ \|  | |  |  
    |    < \___ \|   Y  \  ___/|  |_|  |__
    |__|_ \/____  >___|  /\___  >____/____/
        \/     \/     \/     \/            
    </pre>
</div>
<p align="center">
    Minimalist Liquid Glass tabbed overlay and desktop shell for macOS.
</p>
<p align="center">
    <img src="https://img.shields.io/badge/python-3.9+-blue?style=flat-square" alt="Python">
    <img src="https://img.shields.io/badge/platform-macOS-lightgrey?style=flat-square" alt="Platform">
    <img src="https://img.shields.io/badge/ktools-2.0.0+-brightgreen?style=flat-square" alt="ktools">
</p>

⠀

## What is kshell?

`kshell` is a tabbed workspace container for `ktools`. It groups installed `kshelladdon_*` plugins (app launcher, dashboard, terminal, clipboard history, web search, color picker) into a single Liquid Glass window that works either as a popup overlay or as a desktop widget when `kpaper` is enabled.

## Screenshots section

<div align="center">
<table>
  <tr>
    <td align="center"><b>Light Mode</b><br><img src="kshell_light.png" alt="Light Mode" width="420"></td>
    <td align="center"><b>Dark Mode</b><br><img src="kshell_dark.png" alt="Dark Mode" width="420"></td>
  </tr>
</table>
</div>

## Features
* **Tabbed Container**: Combines installed `kshell` addon tabs inside one translucent window with a scrollable bottom tab bar.
* **Keyboard Shortcuts**: Open or hide with `⌘Space` (customizable), jump across tabs with `⌘1`–`⌘0` or `⌘←` / `⌘→`, and close with `Esc`.
* **Desktop Widget Mode**: With `kpaper` installed, mount `kshell` persistently on your wallpaper, summon it forward with `⌘Space`, and drop back to the desktop with `Esc`.
* **Tab Pinning & Sync**: Right-click any tab button to **pin to desktop** or **pin to overlay**, or enable **toggle tab sync** to keep both modes on the same tab.
* **Theme Sync**: Updates styling automatically with macOS Dark and Light modes.

⠀

## How to Use (For Users)

1. Open **ktools Plugin Manager → repository manager**, install **kshell**, plus any `kshelladdon_*` plugins (`kshelladdon_klaunchpad`, `kshelladdon_kdash`, `kshelladdon_kterminal`, `kshelladdon_clipbored`, `kshelladdon_ksearch`, `kshelladdon_kpick`).
2. Press `⌘Space` (customizable in **ktools settings → hotkeys**) to toggle the window, or click **open kshell (⌘space)** in the `ktools` tray menu.
3. Switch tabs with `⌘1`–`⌘0`, `⌘←`/`⌘→`, clicking tab buttons, or scrolling across the bottom tab bar.
4. Right-click any tab button to pin a startup tab for overlay mode or desktop mode.
5. Toggle **toggle desktop widget** *(requires `kpaper`)* and **toggle tab sync** in **Plugin Manager → kshell**.

⠀

---

## For Developers

### 1. Architecture & Implementation
* **Window & Layer Switching**: `KShell(OverlayWindow)` (`780x500`, `MainContainer` + `QStackedWidget` + wheel-scrollable `nav_scroll`). Dynamically switches `Plugin.layer` between `"overlay"` and `"desktop"`:
  * Overlay mode (`_apply_overlay_native_flags`): sets `auto_hide = True`, `NSStatusWindowLevel + 1`, `MoveToActiveSpace | Stationary | IgnoresCycle | FullScreenAuxiliary`, and restores focus via `ktools.restore_focus()` on close.
  * Desktop mode (`_apply_desktop_native_flags`, requires `kpaper`): sets `auto_hide = False`, `WA_ShowWithoutActivating = True`, level `-2147483601`, `CanJoinAllSpaces | Stationary | IgnoresCycle | 128` (`FullScreenAuxiliary`), and registers `self.shell` inside `kpaper.widgets`.
* **Animations**: Horizontal slide between `QStackedWidget` tabs via `_tab_slide_group` (`250 ms OutQuart`); desktop <-> overlay transitions via `desktop_anim_group` (`180 ms OutCubic` appear, `150 ms` disappear).
* **Desktop Keyboard Focus**: `request_keyboard_focus()` temporarily raises the desktop-mode window to level `0` and activates the app for text entry; `release_keyboard_focus(force=False)` clears focus, guards active `QMenu` popups (`150 ms`), and restores level `-2147483601` + `orderBack_`.
* **Theme Observer**: Subscribes directly to `NSDistributedNotificationCenter` (`AppleInterfaceThemeChangedNotification`), updates QSS, refreshes `apply_liquid_glass(self, radius=24.0, force=True)`, and invokes `update_display()` (or `update_theme()`) on every registered tab widget.

### 2. Configuration, Dependencies & Hooks
* **Config (`kshell.json`, listed in `preserve`)**: Registered on `self.config_path`. Defaults:
  ```json
  {
      "desktop_widget": false,
      "sync_tabs": false,
      "pinned_desktop_tab": null,
      "pinned_overlay_tab": null,
      "last_desktop_tab": null,
      "last_overlay_tab": null
  }
  ```
* **Dependencies**: None (`dependencies: []`; `kpaper` required only for Desktop Widget Mode).
* **Settings, Hotkeys & Tray Action**:
  * `"toggle desktop widget"` → `Plugin.toggle_desktop_widget()`
  * `"toggle tab sync"` → `Plugin.toggle_tab_sync()`
  * `hotkeys.toggle_kshell`: `cmd+space` → `Plugin.toggle_kshell()`
  * `get_actions()` returns `[QAction("open kshell (⌘space)", ...)]`.
* **Lifecycle Hooks**:
  * `on_screen_changed()` disables desktop mode if `kpaper` was unloaded; otherwise re-centers on `kpaper.get_target_screen_geometry()` (desktop mode) or cursor screen (active overlay).
  * `unload()` restores `ktools.manager.event`, removes `NSDistributedNotificationCenter` observer, removes `self.shell` from `kpaper.widgets`, sets `_is_unloaded = True` and `_prevent_deletion = False`, stops `anim_group`/`desktop_anim_group`, and closes/`deleteLater()`s `self.shell`.

### 3. API & Extending (`kshelladdon_*`)
* **`kshell.shell.register_tab(tab_id, display_name, widget)`** & **`unregister_tab(tab_id)`**: Adds/removes your `QWidget` and bottom tab button dynamically, auto-selecting matching pinned/last tabs and triggering `update_display()`/`update_theme()` after `10 ms`.
* **`kshell.open_to_tab(idx_or_id)`**: Switches to a tab (by `tab_id`, `display_name`, or `int` index) and opens `kshell`.
* **Supported Tab Widget Hooks & Attributes**:
  * **`self.input` / `self.display`**: Focused automatically by `KShell.focus_current()` and forwarded keystrokes from `KShell.keyPressEvent()` + filtered by `KShell.eventFilter`.
  * **`reset_search(self)`**: Called when hiding (`hideEvent` / `hide_anim`) to clear temporary search text.
  * **`update_display(self)` / `update_theme(self)`**: Called when switching to your tab (`update_display`), registering (`10 ms`), or switching macOS Dark/Light theme.
  * **Desktop mode inputs**: Call `self.window().request_keyboard_focus()` on click/`focusInEvent` and `self.window().release_keyboard_focus()` on `focusOutEvent`/`Esc`.
  * **Dismiss & Glass UI**: Dismiss after launching apps/URLs with `self.window().ktools.skip_focus_restore = True` followed by `ktools.toggle_plugin("kshell")`; keep `background: transparent;` and `setFrameShape(QFrame.Shape.NoFrame)`.

### 4. Reference Template: Writing a `kshell` Tab Plugin

```python
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget


class MyTabWidget(QWidget):
    def __init__(self, ktools):
        super().__init__()
        self.ktools = ktools
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        self.input = QLineEdit()
        self.input.setPlaceholderText("type here...")
        self.status = QLabel("")
        self.input.returnPressed.connect(self._on_enter)
        layout.addWidget(self.input)
        layout.addWidget(self.status)

    def _on_enter(self):
        self.status.setText(self.input.text())

    def reset_search(self):
        self.input.clear()

    def update_display(self):
        self.status.update()


class Plugin:
    def __init__(self, ktools):
        self.ktools = ktools
        self.name = "kshelladdon_example"
        self.widget = MyTabWidget(ktools)
        self._unloaded = False
        QTimer.singleShot(250, self._register)

    def _register(self):
        if self._unloaded:
            return
        ks = self.ktools.plugins.get("kshell")
        if ks and getattr(ks, "shell", None):
            ks.shell.register_tab("example", "example", self.widget)
        else:
            QTimer.singleShot(250, self._register)

    def get_actions(self):
        return []

    def update_theme(self):
        if self.widget:
            self.widget.update_display()

    def unload(self):
        self._unloaded = True
        ks = self.ktools.plugins.get("kshell")
        if ks and getattr(ks, "shell", None):
            ks.shell.unregister_tab("example")
        if self.widget:
            self.widget.close()
            self.widget.deleteLater()
            self.widget = None
```
