import os
import json
from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, 
                             QWidget, QStackedWidget, QPushButton, QFrame, QScrollArea, QGraphicsOpacityEffect, QMenu)
from PyQt6.QtCore import (Qt, QTimer, QPoint, QEvent, QPropertyAnimation, QEasingCurve, QParallelAnimationGroup, QObject)
from PyQt6.sip import isdeleted
from main import OverlayWindow
from PyQt6.QtGui import QAction, QGuiApplication, QCursor
from AppKit import (NSEvent, NSKeyDownMask, NSUserDefaults, NSApp, 
                    NSWindowCollectionBehaviorCanJoinAllSpaces,
                    NSWindowCollectionBehaviorMoveToActiveSpace,
                    NSWindowCollectionBehaviorStationary,
                    NSWindowCollectionBehaviorIgnoresCycle,
                    NSWindowCollectionBehaviorFullScreenAuxiliary,
                    NSStatusWindowLevel)
import objc
import Quartz

def get_theme(is_dark):
    bg = "transparent"
    text = "#ffffff" if is_dark else "#000000"
    nav_text = "rgba(255, 255, 255, 120)" if is_dark else "rgba(0, 0, 0, 120)"
    border = "rgba(255, 255, 255, 30)" if is_dark else "rgba(0, 0, 0, 30)"
    sub_text = "rgba(255, 255, 255, 150)" if is_dark else "rgba(0, 0, 0, 150)"
    scroll_handle = "rgba(255, 255, 255, 50)" if is_dark else "rgba(0, 0, 0, 50)"
    scroll_hover = "rgba(255, 255, 255, 70)" if is_dark else "rgba(0, 0, 0, 70)"
    menu_bg = "transparent"
    item_hover = "rgba(255, 255, 255, 20)" if is_dark else "rgba(0, 0, 0, 10)"
    btn_hover = "rgba(255, 255, 255, 20)" if is_dark else "rgba(0, 0, 0, 10)"
    
    return f"""
    QFrame#MainContainer {{
        background: {bg};
        border-radius: 24px;
        border: 1px solid {border};
    }}
    QStackedWidget {{
        background: transparent;
    }}
    QLineEdit {{
        background: rgba(128, 128, 128, 40);
        border-radius: 12px;
        padding: 10px 15px;
        color: {text};
        font-family: 'Menlo';
        border: none;
    }}
    QLabel {{ color: {text}; font-family: 'Menlo'; }}
    QPushButton#NavBtn {{
        color: {nav_text};
        background: transparent;
        border: none;
        font-family: 'Menlo';
        font-size: 14px;
        padding: 8px 12px;
        border-bottom: 2px solid transparent;
        margin: 0px 2px;
    }}
    QPushButton#NavBtn:checked {{ 
        color: {text}; 
        border-bottom: 2px solid {text};
    }}
    QLabel#ClipLabel {{
        color: {sub_text};
        font-size: 13px;
    }}
    QLabel#SearchHint {{
        color: {sub_text};
        font-size: 11px;
        margin-bottom: 30px;
    }}
    QScrollBar:vertical {{
        border: none;
        background: transparent;
        width: 8px;
        margin: 0px 2px 0px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {scroll_handle};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {scroll_hover};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
        background: none;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: none;
    }}
    QScrollBar:horizontal {{
        height: 0px;
    }}

    QPushButton#LaunchBtn {{
        text-align: left;
        padding: 10px 15px;
        color: {text};
        background: transparent;
        border-radius: 10px;
        font-family: 'Menlo';
        font-size: 14px;
        border: none;
    }}
    QPushButton#LaunchBtn:hover {{
        background: {btn_hover};
    }}

    QMenu {{
        background-color: {menu_bg};
        color: {text};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 5px;
        font-family: 'Menlo';
    }}
    QMenu::item {{
        padding: 6px 25px 6px 20px;
        background-color: transparent;
        color: {text};
        border-radius: 4px;
        font-family: 'Menlo';
    }}
    QMenu::item:selected {{
        background-color: {item_hover};
    }}
    QMenu::item:disabled {{
        color: {sub_text};
    }}
    QMenu::separator {{
        height: 1px;
        background: {border};
        margin: 4px 10px;
    }}
    """

class KToolsMenuFilter(QObject):
    def eventFilter(self, obj, event):
        if isinstance(obj, QMenu):
            if event.type() == QEvent.Type.Polish:
                if not getattr(obj, "_ktools_flags_set", False):
                    obj._ktools_flags_set = True
                    obj.setWindowFlags(obj.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
                    obj.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
                    defaults = NSUserDefaults.standardUserDefaults()
                    is_dark = defaults.stringForKey_("AppleInterfaceStyle") == "Dark" if defaults else True
                    obj.setStyleSheet(get_theme(is_dark))
            elif event.type() == QEvent.Type.Show:
                try:
                    from main import apply_liquid_glass
                    QTimer.singleShot(0, lambda o=obj: apply_liquid_glass(o, radius=8.0, force=True) if (o is not None and not isdeleted(o) and o.isVisible()) else None)
                except Exception:
                    pass
                for act in obj.actions():
                    t = act.text()
                    if "&" in t:
                        t = t.replace("&", "")
                    clean = t.strip().lower()
                    if clean and act.text() != clean:
                        if "(" in t and ")" in t:
                            base, rest = t.split("(", 1)
                            clean = f"{base.strip().lower()} ({rest}"
                        act.setText(clean)
            elif event.type() in (QEvent.Type.Hide, QEvent.Type.Close):
                obj._glass_applied = False
        return super().eventFilter(obj, event)

class KShell(OverlayWindow):
    def __init__(self, ktools, plugin=None):
        super().__init__(ktools, width=780, height=500)
        self.plugin = plugin
        app_inst = QApplication.instance()
        if app_inst and not getattr(app_inst, "_ktools_menu_filtered", False):
            self.menu_filter = KToolsMenuFilter(self)
            app_inst.installEventFilter(self.menu_filter)
            app_inst._ktools_menu_filtered = True
        self.tabs = []
        self.is_desktop_widget = False
        self.is_overlay_active = False
        self._prevent_deletion = True
        self._last_theme_is_dark = None

        self._tab_slide_pending_old = None
        self._tab_slide_group = QParallelAnimationGroup(self)
        self._tab_anim_in = QPropertyAnimation(self, b"pos", self)
        self._tab_anim_out = QPropertyAnimation(self, b"pos", self)
        for a in (self._tab_anim_in, self._tab_anim_out):
            a.setDuration(250)
            a.setEasingCurve(QEasingCurve.Type.OutQuart)
            self._tab_slide_group.addAnimation(a)
        self._tab_slide_group.finished.connect(self._on_tab_slide_finished)

        self._desktop_anim_callback = None
        self.desktop_anim_group = QParallelAnimationGroup(self)
        self.desktop_pos_anim = QPropertyAnimation(self, b"pos", self)
        self.desktop_opacity_anim = QPropertyAnimation(self, b"windowOpacity", self)
        for a in (self.desktop_pos_anim, self.desktop_opacity_anim):
            a.setDuration(180)
            a.setEasingCurve(QEasingCurve.Type.OutCubic)
            self.desktop_anim_group.addAnimation(a)
        self.desktop_anim_group.finished.connect(self._on_desktop_anim_finished)

        screen = QApplication.primaryScreen().availableGeometry()
        self.end_pos = QPoint(screen.center().x() - 390, screen.center().y() - 250)
        self.start_pos = QPoint(self.end_pos.x(), self.end_pos.y() - 24)
        self.move(self.start_pos)
        
        self.root = QFrame()
        self.root.setObjectName("MainContainer")
        self.main_layout = QVBoxLayout(self.root)
        self.main_layout.setContentsMargins(10, 10, 10, 15)
        
        self.stack = QStackedWidget()
        
        self.nav_scroll = QScrollArea()
        self.nav_scroll.setFixedHeight(45)
        self.nav_scroll.setWidgetResizable(True)
        self.nav_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.nav_scroll.setStyleSheet("background: transparent;")
        self.nav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.nav_scroll.wheelEvent = self.nav_wheel_event
        
        self.nav_container = QWidget()
        self.nav_layout = QHBoxLayout(self.nav_container)
        self.nav_layout.setContentsMargins(10, 0, 10, 0)
        self.nav_layout.setSpacing(5)
        self.nav_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.nav_scroll.setWidget(self.nav_container)
        
        self.stack.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nav_scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.nav_container.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.root.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        
        self.main_layout.addWidget(self.stack)
        self.main_layout.addWidget(self.nav_scroll)
        self.setCentralWidget(self.root)
        
        self.update_system_theme()
        self.installEventFilter(self)

    def has_kpaper(self):
        if hasattr(self, 'plugin') and self.plugin:
            return self.plugin.has_kpaper()
        if hasattr(self, 'ktools') and self.ktools:
            plugins = getattr(self.ktools, 'plugins', None)
            if plugins and isinstance(plugins, dict):
                return plugins.get("kpaper") is not None
        return False

    def deleteLater(self):
        if getattr(self, '_prevent_deletion', False):
            return
        super().deleteLater()

    def nav_wheel_event(self, event):
        delta = event.angleDelta()
        if abs(delta.x()) > abs(delta.y()):
            val = self.nav_scroll.horizontalScrollBar().value() - delta.x()
        else:
            val = self.nav_scroll.horizontalScrollBar().value() - delta.y()
        self.nav_scroll.horizontalScrollBar().setValue(val)

    def register_tab(self, tab_id, display_name, widget):
        self.unregister_tab(tab_id)
        
        btn = QPushButton(display_name)
        btn.setObjectName("NavBtn")
        btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        btn.setCheckable(True)
        btn.clicked.connect(lambda ch, tid=tab_id: self.set_tab_by_id(tid))
        btn.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        btn.customContextMenuRequested.connect(lambda pos, tid=tab_id, b=btn: self.show_tab_context_menu(b, tid, pos))
        
        self.nav_layout.addWidget(btn)
        self.stack.addWidget(widget)
        
        self.tabs.append({
            'id': tab_id,
            'name': display_name,
            'widget': widget,
            'button': btn
        })
        
        mode = 'desktop' if (self.is_desktop_widget and not self.is_overlay_active) else 'overlay'
        target = None
        if self.plugin:
            if mode == 'desktop':
                target = self.plugin.config.get("pinned_desktop_tab") or self.plugin.config.get("last_desktop_tab")
            else:
                target = self.plugin.config.get("pinned_overlay_tab") or self.plugin.config.get("last_overlay_tab")
        if target and (tab_id.lower() == str(target).lower() or display_name.lower() == str(target).lower()):
            self.set_tab_by_id(tab_id, animate=False)
        elif len(self.tabs) == 1:
            self.set_tab_by_id(tab_id, animate=False)

        self.update_tab_buttons_tooltips()
        if hasattr(widget, 'update_display'):
            QTimer.singleShot(10, widget.update_display)
        elif hasattr(widget, 'update_theme'):
            QTimer.singleShot(10, widget.update_theme)

    def unregister_tab(self, tab_id):
        for i, tab in enumerate(self.tabs):
            if tab['id'] == tab_id:
                self.nav_layout.removeWidget(tab['button'])
                tab['button'].deleteLater()
                self.stack.removeWidget(tab['widget'])
                self.tabs.pop(i)
                break
        self.update_tab_buttons_tooltips()

    def set_tab_by_id(self, tab_id, animate=True):
        target = str(tab_id).lower()
        for i, tab in enumerate(self.tabs):
            if tab['id'].lower() == target or tab.get('name', '').lower() == target:
                self.set_tab(i, animate=animate)
                break

    def _on_tab_slide_finished(self):
        w_old = self._tab_slide_pending_old
        self._tab_slide_pending_old = None
        if w_old is not None:
            w_old.hide()
            w_old.move(0, 0)

    def _on_desktop_anim_finished(self):
        cb = self._desktop_anim_callback
        self._desktop_anim_callback = None
        if callable(cb):
            cb()

    def set_tab(self, idx, animate=True):
        if idx < 0 or idx >= len(self.tabs):
            return

        if self.is_desktop_widget and not getattr(self, "is_overlay_active", False):
            self.release_keyboard_focus()

        old_idx = self.stack.currentIndex()

        for i, tab in enumerate(self.tabs):
            tab["button"].setChecked(i == idx)
            if i == idx:
                self.nav_scroll.ensureWidgetVisible(tab["button"], 50, 0)

        curr = self.tabs[idx]["widget"]
        if hasattr(curr, "update_display"):
            curr.update_display()

        if old_idx != idx:
            direction = 1 if old_idx == -1 or idx > old_idx else -1

            if old_idx != -1 and animate:
                if self._tab_slide_group.state() == QParallelAnimationGroup.State.Running:
                    self._tab_slide_group.stop()
                    self._on_tab_slide_finished()

                old_widget = self.stack.widget(old_idx)
                new_widget = curr

                for i in range(self.stack.count()):
                    if i != old_idx and i != idx:
                        w = self.stack.widget(i)
                        w.hide()
                        w.move(0, 0)

                self.stack.setCurrentIndex(idx)

                old_widget.setGeometry(self.stack.rect())
                old_widget.show()
                old_widget.raise_()
                new_widget.raise_()

                start_x = direction * (self.stack.width() or 780)
                self._tab_slide_pending_old = old_widget

                self._tab_anim_in.setTargetObject(new_widget)
                self._tab_anim_in.setStartValue(QPoint(start_x, 0))
                self._tab_anim_in.setEndValue(QPoint(0, 0))

                self._tab_anim_out.setTargetObject(old_widget)
                self._tab_anim_out.setStartValue(QPoint(0, 0))
                self._tab_anim_out.setEndValue(QPoint(-start_x, 0))

                self._tab_slide_group.start()
            else:
                if self._tab_slide_group.state() == QParallelAnimationGroup.State.Running:
                    self._tab_slide_group.stop()
                    self._on_tab_slide_finished()
                for i in range(self.stack.count()):
                    w = self.stack.widget(i)
                    if i != idx:
                        w.hide()
                    w.move(0, 0)
                self.stack.setCurrentIndex(idx)

        if not hasattr(curr, "_filtered"):
            target = getattr(curr, "input", getattr(curr, "display", None))
            if target:
                target.installEventFilter(self)

            curr.installEventFilter(self)
            curr._filtered = True

        self.focus_current()

        if self.plugin and 0 <= idx < len(self.tabs):
            tab_id = self.tabs[idx]["id"]
            mode = "overlay" if (self.is_overlay_active or not self.is_desktop_widget) else "desktop"
            sync_tabs = self.plugin.config.get("sync_tabs", False)
            changed = False
            if mode == "desktop":
                if self.plugin.config.get("last_desktop_tab") != tab_id:
                    self.plugin.config["last_desktop_tab"] = tab_id
                    changed = True
                if sync_tabs and self.plugin.config.get("last_overlay_tab") != tab_id:
                    self.plugin.config["last_overlay_tab"] = tab_id
                    changed = True
            else:
                if self.plugin.config.get("last_overlay_tab") != tab_id:
                    self.plugin.config["last_overlay_tab"] = tab_id
                    changed = True
                if sync_tabs and self.plugin.config.get("last_desktop_tab") != tab_id:
                    self.plugin.config["last_desktop_tab"] = tab_id
                    changed = True
            if changed:
                self.plugin._save_config()

    def restore_mode_tab(self, mode):
        if not self.plugin or not self.tabs:
            return

        sync_tabs = self.plugin.config.get("sync_tabs", False)
        pinned_tab = self.plugin.config.get("pinned_desktop_tab") if mode == "desktop" else self.plugin.config.get("pinned_overlay_tab")
        last_tab = self.plugin.config.get("last_desktop_tab") if mode == "desktop" else self.plugin.config.get("last_overlay_tab")

        desired = pinned_tab if pinned_tab else (last_tab if not sync_tabs else None)
        if not desired:
            return
        cur_idx = self.stack.currentIndex()
        desired_l = str(desired).lower()
        for i, tab in enumerate(self.tabs):
            if tab["id"].lower() == desired_l or tab.get("name", "").lower() == desired_l:
                if i != cur_idx:
                    self.set_tab(i, animate=False)
                break

    def show_tab_context_menu(self, btn, tab_id, pos):
        if not self.plugin:
            return

        menu = QMenu()
        menu.setWindowFlags(menu.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        pinned_d = self.plugin.config.get("pinned_desktop_tab")
        pinned_o = self.plugin.config.get("pinned_overlay_tab")

        tab_obj = next((t for t in self.tabs if t['id'] == tab_id), None)
        tab_name = tab_obj['name'] if tab_obj else tab_id

        is_pinned_d = bool(pinned_d and (tab_id.lower() == str(pinned_d).lower() or tab_name.lower() == str(pinned_d).lower()))
        is_pinned_o = bool(pinned_o and (tab_id.lower() == str(pinned_o).lower() or tab_name.lower() == str(pinned_o).lower()))

        d_text = "unpin from desktop" if is_pinned_d else "pin to desktop"
        o_text = "unpin from overlay" if is_pinned_o else "pin to overlay"

        act_d = QAction(d_text, menu)
        act_o = QAction(o_text, menu)

        act_d.triggered.connect(lambda: self.toggle_pin_tab(tab_id, "desktop"))
        act_o.triggered.connect(lambda: self.toggle_pin_tab(tab_id, "overlay"))

        menu.addAction(act_d)
        menu.addAction(act_o)

        global_pos = btn.mapToGlobal(pos)
        menu.exec(global_pos)
        if self.is_desktop_widget and not getattr(self, "is_overlay_active", False):
            self.release_keyboard_focus()

    def toggle_pin_tab(self, tab_id, mode):
        if not self.plugin:
            return

        key = "pinned_desktop_tab" if mode == "desktop" else "pinned_overlay_tab"
        current_pinned = self.plugin.config.get(key)

        tab_obj = next((t for t in self.tabs if t['id'] == tab_id), None)
        tab_name = tab_obj['name'] if tab_obj else tab_id

        is_currently_pinned = bool(current_pinned and (tab_id.lower() == str(current_pinned).lower() or tab_name.lower() == str(current_pinned).lower()))

        if is_currently_pinned:
            self.plugin.config[key] = None
            msg = f"{mode}: unpinned {tab_name}"
        else:
            self.plugin.config[key] = tab_id
            msg = f"{mode}: pinned {tab_name}"

        self.plugin._save_config()
        self.update_tab_buttons_tooltips()

        if hasattr(self.ktools, 'notify'):
            self.ktools.notify(msg)

    def update_tab_buttons_tooltips(self):
        if not self.plugin:
            return
        pinned_d = self.plugin.config.get("pinned_desktop_tab")
        pinned_o = self.plugin.config.get("pinned_overlay_tab")

        for tab in self.tabs:
            tid = tab['id'].lower()
            tname = tab['name'].lower()
            pins = []
            if pinned_d and (tid == str(pinned_d).lower() or tname == str(pinned_d).lower()):
                pins.append("desktop")
            if pinned_o and (tid == str(pinned_o).lower() or tname == str(pinned_o).lower()):
                pins.append("overlay")

            if pins:
                tab['button'].setToolTip(f"pinned: {', '.join(pins)}")
            else:
                tab['button'].setToolTip("")

    def open_to_tab(self, idx):
        if isinstance(idx, str):
            self.set_tab_by_id(idx)
        else:
            self.set_tab(idx)

        if self.is_desktop_widget:
            if not self.is_overlay_active:
                self.open_overlay()
            else:
                self.raise_()
                self.activateWindow()
            return

        is_hiding = getattr(self, "is_hiding", False)
        if not self.isVisible() or is_hiding or self.windowOpacity() < 0.5:
            closed_other = self.ktools.request_show("kshell")
            delay = 120 if closed_other else 0
            if delay > 0:
                QTimer.singleShot(delay, lambda: self.ktools._execute_show(self, True) if not isdeleted(self) else None)
            else:
                self.ktools._execute_show(self, True)
        else:
            self.raise_()
            self.activateWindow()

    def showEvent(self, event):
        super().showEvent(event)
        if not self.is_desktop_widget or self.is_overlay_active:
            self.restore_mode_tab("overlay")
            self._apply_overlay_native_flags()
            QTimer.singleShot(50, self.focus_current)
            QTimer.singleShot(150, self.focus_current)
            QTimer.singleShot(250, self.focus_current)

    def keyPressEvent(self, event):
        curr = self.stack.currentWidget()
        if curr:
            target = getattr(curr, "input", getattr(curr, "display", None))
            if target and not target.hasFocus():
                target.setFocus()
                from PyQt6.QtCore import QCoreApplication
                QCoreApplication.sendEvent(target, event)
                return
        super().keyPressEvent(event)

    def hideEvent(self, event):
        super().hideEvent(event)
        for tab in self.tabs:
            if hasattr(tab['widget'], 'reset_search'):
                tab['widget'].reset_search()

    def focus_current(self):
        try:
            from PyQt6.sip import isdeleted
            if isdeleted(self) or getattr(self, "_is_unloaded", False):
                return
            if self.is_desktop_widget and not self.is_overlay_active:
                return
            self.activateWindow()
            curr = self.stack.currentWidget()
            if curr:
                target = getattr(curr, "input", getattr(curr, "display", None))
                if target:
                    target.setFocus()
                else:
                    curr.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
                    curr.setFocus()
        except RuntimeError:
            pass

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.KeyPress, QEvent.Type.ShortcutOverride):
            cmd_pressed = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
            
            if cmd_pressed and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
                if event.type() == QEvent.Type.KeyPress and self.tabs:
                    direction = -1 if event.key() == Qt.Key.Key_Left else 1
                    idx = (self.stack.currentIndex() + direction) % len(self.tabs)
                    self.set_tab(idx)
                return True

            if event.type() == QEvent.Type.KeyPress:
                if cmd_pressed:
                    if Qt.Key.Key_1 <= event.key() <= Qt.Key.Key_9:
                        idx = event.key() - Qt.Key.Key_1
                        if idx < len(self.tabs):
                            self.set_tab(idx)
                            return True
                    elif event.key() == Qt.Key.Key_0:
                        if 9 < len(self.tabs):
                            self.set_tab(9)
                            return True
                            
                if event.key() == Qt.Key.Key_Escape:
                    if self.is_desktop_widget:
                        if self.is_overlay_active:
                            self.hide_anim()
                        else:
                            self.release_keyboard_focus(force=True)
                    else:
                        self.ktools.toggle_plugin("kshell")
                    return True
                    
        return super().eventFilter(obj, event)

    def event(self, event):
        try:
            from PyQt6.sip import isdeleted
            if isdeleted(self) or getattr(self, "_is_unloaded", False):
                return super().event(event)
        except RuntimeError:
            return False
        if event.type() in (QEvent.Type.WindowDeactivate, QEvent.Type.ActivationChange):
            if self.is_desktop_widget and not getattr(self, "is_overlay_active", False):
                if QApplication.activePopupWidget() is not None:
                    QTimer.singleShot(150, lambda: self.release_keyboard_focus())
                else:
                    self.release_keyboard_focus(force=True)
        return super().event(event)

    def mousePressEvent(self, event):
        if self.is_desktop_widget and not getattr(self, "is_overlay_active", False):
            child = self.childAt(event.pos())
            from PyQt6.QtWidgets import QLineEdit, QTextEdit
            if not child or not isinstance(child, (QLineEdit, QTextEdit)):
                self.release_keyboard_focus()
        else:
            child = self.childAt(event.pos())
            from PyQt6.QtWidgets import QLineEdit, QTextEdit
            if not child or not isinstance(child, (QLineEdit, QTextEdit)):
                self.focus_current()
        super().mousePressEvent(event)

    def hide_anim(self):
        self.reset_tabs()
        super().hide_anim()

    def reset_tabs(self):
        for tab in self.tabs:
            if hasattr(tab['widget'], 'reset_search'):
                tab['widget'].reset_search()

    def _apply_desktop_native_flags(self):
        if not self.has_kpaper():
            return
        try:
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
            view_ptr = int(self.winId())
            ns_view = objc.objc_object(c_void_p=view_ptr)
            window = ns_view.window()
            if window:
                window.setLevel_(-2147483601)
                window.setIgnoresMouseEvents_(False)
                window.setAcceptsMouseMovedEvents_(True)
                window.setHasShadow_(False)
                window.setHidesOnDeactivate_(False)
                window.setCanHide_(False)
                behavior = (
                    NSWindowCollectionBehaviorCanJoinAllSpaces |
                    NSWindowCollectionBehaviorStationary |
                    NSWindowCollectionBehaviorIgnoresCycle |
                    128
                )
                window.setCollectionBehavior_(behavior)
                window.orderBack_(None)
            from main import apply_liquid_glass
            apply_liquid_glass(self, radius=24.0)
        except Exception as e:
            print(f"kshell: desktop native error: {e}")

    def _apply_overlay_native_flags(self):
        try:
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, False)
            view_ptr = int(self.winId())
            ns_view = objc.objc_object(c_void_p=view_ptr)
            window = ns_view.window()
            if window:
                window.setLevel_(NSStatusWindowLevel + 1)
                window.setIgnoresMouseEvents_(False)
                window.setAcceptsMouseMovedEvents_(True)
                window.setHasShadow_(True)
                window.setHidesOnDeactivate_(False)
                window.setCanHide_(False)
                behavior = (
                    NSWindowCollectionBehaviorMoveToActiveSpace |
                    NSWindowCollectionBehaviorStationary |
                    NSWindowCollectionBehaviorIgnoresCycle |
                    NSWindowCollectionBehaviorFullScreenAuxiliary
                )
                window.setCollectionBehavior_(behavior)
                from AppKit import NSApplication
                app = NSApplication.sharedApplication()
                if app:
                    app.activateIgnoringOtherApps_(True)
                window.makeKeyAndOrderFront_(None)
            self.activateWindow()
            from main import apply_liquid_glass
            apply_liquid_glass(self, radius=24.0)
        except Exception as e:
            print(f"kshell: overlay native error: {e}")

    def request_keyboard_focus(self):
        try:
            from PyQt6.sip import isdeleted
            if isdeleted(self) or getattr(self, "_is_unloaded", False):
                return
            self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, False)
            view_ptr = int(self.winId())
            ns_view = objc.objc_object(c_void_p=view_ptr)
            window = ns_view.window()
            if window:
                window.setLevel_(0)
                from AppKit import NSApplication
                app = NSApplication.sharedApplication()
                if app:
                    app.activateIgnoringOtherApps_(True)
                window.makeKeyAndOrderFront_(None)
            self.activateWindow()
        except RuntimeError:
            pass
        except Exception as e:
            print(f"kshell focus error: {e}")

    def release_keyboard_focus(self, force=False):
        try:
            from PyQt6.sip import isdeleted
            if isdeleted(self) or getattr(self, "_is_unloaded", False):
                return
            if not force and QApplication.activePopupWidget() is not None:
                QTimer.singleShot(150, lambda: self.release_keyboard_focus())
                return
            if not getattr(self, "is_overlay_active", False):
                self.clearFocus()
                view_ptr = int(self.winId())
                ns_view = objc.objc_object(c_void_p=view_ptr)
                window = ns_view.window()
                if window:
                    window.setLevel_(-2147483601)
                    window.orderBack_(None)
                self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        except RuntimeError:
            pass
        except Exception as e:
            print(f"kshell release focus error: {e}")

    def _apply_desktop_mode(self, animate=True):
        if not self.has_kpaper():
            self.is_desktop_widget = False
            if hasattr(self, 'plugin') and self.plugin:
                self.plugin.layer = 'overlay'
            self._finish_disable_desktop_mode()
            return
        if animate:
            self.animate_desktop_appear()
        else:
            self.is_overlay_active = False
            self.auto_hide = False
            if hasattr(self, 'plugin') and self.plugin:
                self.plugin.layer = 'desktop'
            self.restore_mode_tab('desktop')

            kp = self.ktools.plugins.get("kpaper")
            if kp and hasattr(kp, "get_target_screen_geometry"):
                screen_geo = kp.get_target_screen_geometry()
            else:
                screen = QApplication.primaryScreen()
                screen_geo = screen.geometry() if screen else self.geometry()

            target_x = screen_geo.x() + (screen_geo.width() - self.width()) // 2
            target_y = screen_geo.y() + (screen_geo.height() - self.height()) // 2
            self.move(target_x, target_y)
            self.show()
            self._apply_desktop_native_flags()
            self.setWindowOpacity(1.0)
            self.update_system_theme()

            if kp and hasattr(kp, "widgets") and self not in kp.widgets:
                kp.widgets.append(self)

    def animate_desktop_appear(self, on_finished=None):
        if not self.has_kpaper():
            self.is_desktop_widget = False
            if hasattr(self, "plugin") and self.plugin:
                self.plugin.layer = "overlay"
            self._finish_disable_desktop_mode()
            return

        if self.desktop_anim_group.state() == QParallelAnimationGroup.State.Running:
            self._desktop_anim_callback = None
            self.desktop_anim_group.stop()

        self.is_overlay_active = False
        self.auto_hide = False
        if hasattr(self, "plugin") and self.plugin:
            self.plugin.layer = "desktop"
        self.restore_mode_tab("desktop")

        kp = self.ktools.plugins.get("kpaper")
        if kp and hasattr(kp, "get_target_screen_geometry"):
            screen_geo = kp.get_target_screen_geometry()
        else:
            screen = QApplication.primaryScreen()
            screen_geo = screen.geometry() if screen else self.geometry()

        target_x = screen_geo.x() + (screen_geo.width() - self.width()) // 2
        target_y = screen_geo.y() + (screen_geo.height() - self.height()) // 2
        target_pos = QPoint(target_x, target_y)
        start_pos = QPoint(target_x, target_y - 16)

        if not self.isVisible():
            self.move(start_pos)
            self.setWindowOpacity(0.0)
            self.show()
            cur_pos = start_pos
            cur_alpha = 0.0
        else:
            cur_pos = self.pos()
            cur_alpha = float(self.windowOpacity())
        self._apply_desktop_native_flags()

        if kp and hasattr(kp, "widgets") and self not in kp.widgets:
            kp.widgets.append(self)

        self.desktop_pos_anim.setDuration(180)
        self.desktop_pos_anim.setStartValue(cur_pos)
        self.desktop_pos_anim.setEndValue(target_pos)
        self.desktop_opacity_anim.setDuration(180)
        self.desktop_opacity_anim.setStartValue(cur_alpha)
        self.desktop_opacity_anim.setEndValue(1.0)

        def _on_done():
            self.move(target_pos)
            self.setWindowOpacity(1.0)
            self._apply_desktop_native_flags()
            if on_finished:
                on_finished()

        self._desktop_anim_callback = _on_done
        self.desktop_anim_group.start()

    def animate_desktop_disappear(self, on_finished=None):
        if self.desktop_anim_group.state() == QParallelAnimationGroup.State.Running:
            self._desktop_anim_callback = None
            self.desktop_anim_group.stop()

        curr_pos = self.pos()
        end_pos = QPoint(curr_pos.x(), curr_pos.y() - 20)

        self.desktop_pos_anim.setDuration(150)
        self.desktop_pos_anim.setStartValue(curr_pos)
        self.desktop_pos_anim.setEndValue(end_pos)
        self.desktop_opacity_anim.setDuration(150)
        self.desktop_opacity_anim.setStartValue(self.windowOpacity())
        self.desktop_opacity_anim.setEndValue(0.0)

        def _on_done():
            self.setWindowOpacity(0.0)
            if on_finished:
                on_finished()

        self._desktop_anim_callback = _on_done
        self.desktop_anim_group.start()

    def open_overlay(self):
        if self.desktop_anim_group.state() == QParallelAnimationGroup.State.Running:
            self._desktop_anim_callback = None
            self.desktop_anim_group.stop()

        if self.is_desktop_widget and self.isVisible() and self.windowOpacity() > 0.05:
            self.animate_desktop_disappear(on_finished=self._start_overlay_transition)
        else:
            self._start_overlay_transition()

    def _start_overlay_transition(self):
        closed_other = self.ktools.request_show("kshell")
        self.setWindowOpacity(0.0)
        self.is_overlay_active = True
        self.auto_hide = True
        if hasattr(self, "plugin") and self.plugin:
            self.plugin.layer = "overlay"
        self.restore_mode_tab("overlay")

        screen = QGuiApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        if screen:
            screen_geo = screen.availableGeometry()
            target_x = screen_geo.center().x() - int(self.width() / 2)
            target_y = screen_geo.center().y() - int(self.height() / 2)
            self.end_pos = QPoint(target_x, target_y)
            self.start_pos = QPoint(target_x, target_y - 24)
            self.move(self.start_pos)

        delay = 120 if closed_other else 0
        if delay > 0:
            QTimer.singleShot(delay, lambda: self._finish_open_overlay() if not isdeleted(self) else None)
        else:
            self._finish_open_overlay()

    def _finish_open_overlay(self):
        self._apply_overlay_native_flags()
        self.show_anim()
        self.raise_()
        self.activateWindow()

    def set_desktop_widget_mode(self, enabled):
        if enabled and not self.has_kpaper():
            self.is_desktop_widget = False
            if hasattr(self, 'plugin') and self.plugin:
                self.plugin.layer = 'overlay'
                self.plugin.config["desktop_widget"] = False
                self.plugin._save_config()
            if hasattr(self.ktools, 'notify'):
                self.ktools.notify("desktop widget requires kpaper plugin")
            self._finish_disable_desktop_mode()
            return

        self.is_desktop_widget = enabled
        kp = self.ktools.plugins.get("kpaper") if hasattr(self.ktools, 'plugins') else None
        if enabled:
            self.animate_desktop_appear()
        else:
            if kp and hasattr(kp, "widgets") and self in kp.widgets:
                kp.widgets.remove(self)
            if self.isVisible() and self.windowOpacity() > 0.05 and not self.is_overlay_active:
                self.animate_desktop_disappear(on_finished=self._finish_disable_desktop_mode)
            else:
                self._finish_disable_desktop_mode()

    def _finish_disable_desktop_mode(self):
        self.is_overlay_active = False
        self.auto_hide = True
        if hasattr(self, 'plugin') and self.plugin:
            self.plugin.layer = 'overlay'
        if hasattr(self, 'anim_group') and self.anim_group.state() == QParallelAnimationGroup.State.Running:
            self.anim_group.stop()
        if hasattr(self, 'desktop_anim_group') and self.desktop_anim_group.state() == QParallelAnimationGroup.State.Running:
            self.desktop_anim_group.stop()
        self.hide()
        self.setWindowOpacity(0.0)
        self._apply_overlay_native_flags()

    @objc.signature(b"v@:@")
    def update_system_theme(self, notification=None):
        try:
            import AppKit
            defaults = AppKit.NSUserDefaults.standardUserDefaults()
            style = defaults.stringForKey_("AppleInterfaceStyle") if defaults else None
            is_dark = style == "Dark"

            if self._last_theme_is_dark != is_dark:
                self._last_theme_is_dark = is_dark
                self.setStyleSheet(get_theme(is_dark))
                self.root.style().unpolish(self.root)
                self.root.style().polish(self.root)
                self.root.update()
                for tab in self.tabs:
                    btn = tab.get("button")
                    if btn:
                        btn.style().unpolish(btn)
                        btn.style().polish(btn)
                        btn.update()

            from main import apply_liquid_glass
            apply_liquid_glass(self, radius=24.0, force=True)

            for tab in self.tabs:
                widget = tab.get("widget")
                if widget:
                    if hasattr(widget, "update_display"):
                        widget.update_display()
                    elif hasattr(widget, "update_theme"):
                        widget.update_theme()
        except Exception:
            pass

    def _on_anim_finished(self):
        if self.is_hiding:
            self.is_hiding = False
            if self.is_desktop_widget and self.has_kpaper():
                self.ktools.restore_focus()
                self.animate_desktop_appear()
            else:
                self.hide()
                self.setWindowOpacity(0.0) 
                self.ktools.restore_focus()
        else:
            self.focus_current()

    def on_screen_changed(self, target_geom=None):
        try:
            from PyQt6.sip import isdeleted
            if isdeleted(self) or getattr(self, "_is_unloaded", False):
                return
            if self.is_desktop_widget and not getattr(self, "is_overlay_active", False):
                if not self.has_kpaper():
                    self.set_desktop_widget_mode(False)
                    return
                if target_geom is None:
                    kp = self.ktools.plugins.get("kpaper")
                    if kp and hasattr(kp, "get_target_screen_geometry"):
                        target_geom = kp.get_target_screen_geometry()
                    else:
                        screen = QApplication.primaryScreen()
                        target_geom = screen.geometry() if screen else self.geometry()
                target_x = target_geom.x() + (target_geom.width() - self.width()) // 2
                target_y = target_geom.y() + (target_geom.height() - self.height()) // 2
                self.move(target_x, target_y)
            elif getattr(self, "is_overlay_active", False) and self.isVisible():
                screen = QGuiApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
                if screen:
                    screen_geo = screen.availableGeometry()
                    target_x = screen_geo.center().x() - int(self.width() / 2)
                    target_y = screen_geo.center().y() - int(self.height() / 2)
                    self.end_pos = QPoint(target_x, target_y)
                    self.start_pos = QPoint(target_x, target_y - 24)
                    self.move(self.end_pos)
        except Exception:
            pass

class Plugin:
    def __init__(self, ktools):
        self.ktools = ktools
        self.name = "kshell"
        
        self.plugin_dir = os.path.dirname(os.path.abspath(__file__))
        self.config_path = os.path.join(self.plugin_dir, "kshell.json")
        self.config = {}
        self._load_config()

        if hasattr(self.ktools, 'manager') and self.ktools.manager:
            self._orig_mgr_event = self.ktools.manager.event
            def safe_mgr_event(event):
                if event.type() == QEvent.Type.WindowDeactivate:
                    if getattr(self.ktools, 'is_switching', False):
                        return QMainWindow.event(self.ktools.manager, event)
                    if getattr(self.ktools.manager, 'is_hiding', False):
                        return QMainWindow.event(self.ktools.manager, event)
                    if self.ktools.manager.windowOpacity() < 0.95:
                        return QMainWindow.event(self.ktools.manager, event)
                    if QApplication.activePopupWidget() is not None:
                        return QMainWindow.event(self.ktools.manager, event)
                    if self.ktools.manager.isVisible():
                        self.ktools.manager.hide_anim()
                    return QMainWindow.event(self.ktools.manager, event)
                return self._orig_mgr_event(event)
            self._safe_mgr_event = safe_mgr_event
            self.ktools.manager.event = safe_mgr_event

        self.shell = KShell(ktools, plugin=self)
        if self.config.get("desktop_widget", False) and self.has_kpaper():
            self.shell.is_desktop_widget = True
            self.layer = 'desktop'
            def apply_desktop():
                if getattr(self, "shell", None) and hasattr(self.shell, "_apply_desktop_mode"):
                    self.shell._apply_desktop_mode(animate=False)
            QTimer.singleShot(150, apply_desktop)
        else:
            self.shell.is_desktop_widget = False
            self.layer = 'overlay'
        
        self.action = QAction("open kshell (⌘space)", self.ktools.manager)
        self.action.triggered.connect(self.toggle_kshell)

        try:
            from AppKit import NSDistributedNotificationCenter
            self.dist_center = NSDistributedNotificationCenter.defaultCenter()
            self.dist_center.addObserver_selector_name_object_(
                self, "update_system_theme:", "AppleInterfaceThemeChangedNotification", None
            )
        except Exception:
            pass

    def _load_config(self):
        default_config = {
            "desktop_widget": False,
            "sync_tabs": False,
            "pinned_desktop_tab": None,
            "pinned_overlay_tab": None,
            "last_desktop_tab": None,
            "last_overlay_tab": None
        }
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding='utf-8') as f:
                    self.config = json.load(f)
                for k, v in default_config.items():
                    if k not in self.config:
                        self.config[k] = v
            except Exception:
                self.config = default_config
        else:
            self.config = default_config
            self._save_config()

    def _save_config(self):
        try:
            with open(self.config_path, "w", encoding='utf-8') as f:
                json.dump(self.config, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print(f"kshell: failed to save config {e}")

    def has_kpaper(self):
        if not hasattr(self, 'ktools') or not self.ktools:
            return False
        plugins = getattr(self.ktools, 'plugins', None)
        if not plugins or not isinstance(plugins, dict):
            return False
        return plugins.get("kpaper") is not None

    def toggle_desktop_widget(self):
        if not self.has_kpaper():
            self.config["desktop_widget"] = False
            self._save_config()
            if hasattr(self, 'shell') and self.shell and self.shell.is_desktop_widget:
                self.shell.set_desktop_widget_mode(False)
            if hasattr(self.ktools, 'notify'):
                self.ktools.notify("desktop widget requires kpaper plugin")
            return

        new_state = not self.config.get("desktop_widget", False)
        self.config["desktop_widget"] = new_state
        self._save_config()
        if hasattr(self, 'shell') and self.shell:
            self.shell.set_desktop_widget_mode(new_state)
        state_str = "ON" if new_state else "OFF"
        if hasattr(self.ktools, 'notify'):
            self.ktools.notify(f"desktop widget: {state_str}")

    def toggle_tab_sync(self):
        new_state = not self.config.get("sync_tabs", False)
        self.config["sync_tabs"] = new_state
        if new_state and hasattr(self, 'shell') and self.shell and self.shell.tabs:
            idx = self.shell.stack.currentIndex()
            if 0 <= idx < len(self.shell.tabs):
                tid = self.shell.tabs[idx]['id']
                self.config["last_desktop_tab"] = tid
                self.config["last_overlay_tab"] = tid
        self._save_config()
        state_str = "ON" if new_state else "OFF"
        if hasattr(self.ktools, 'notify'):
            self.ktools.notify(f"tab sync: {state_str}")

    def toggle_kshell(self):
        if hasattr(self, "shell") and self.shell and self.shell.is_desktop_widget and self.has_kpaper():
            if self.shell.is_overlay_active and not getattr(self.shell, "is_hiding", False):
                self.shell.hide_anim()
            else:
                self.shell.open_overlay()
        else:
            self.ktools.toggle_plugin("kshell")

    def get_actions(self):
        return [self.action]

    def on_screen_changed(self):
        if hasattr(self, 'shell') and self.shell:
            if self.shell.is_desktop_widget and not self.has_kpaper():
                self.shell.set_desktop_widget_mode(False)
                return
            self.shell.on_screen_changed()
    
    def update_system_theme_(self, notification=None):
        self.update_theme()

    def update_system_theme(self, notification=None):
        self.update_theme()

    def update_theme(self):
        if hasattr(self, 'shell') and self.shell:
            if self.shell.is_desktop_widget and not self.has_kpaper():
                self.shell.set_desktop_widget_mode(False)
            self.shell.update_system_theme()

    def unload(self):
        if hasattr(self.ktools, 'manager') and self.ktools.manager and hasattr(self, '_orig_mgr_event') and self._orig_mgr_event:
            if getattr(self.ktools.manager, 'event', None) == getattr(self, '_safe_mgr_event', None):
                self.ktools.manager.event = self._orig_mgr_event
            self._orig_mgr_event = None
            self._safe_mgr_event = None

        try:
            if hasattr(self, 'dist_center') and self.dist_center:
                self.dist_center.removeObserver_(self)
        except Exception:
            pass
            
        try:
            self.action.triggered.disconnect()
        except Exception:
            pass

        if self.shell:
            self.shell._is_unloaded = True
            self.shell._prevent_deletion = False
            kp = self.ktools.plugins.get("kpaper")
            if kp and hasattr(kp, "widgets") and self.shell in kp.widgets:
                kp.widgets.remove(self.shell)
            if hasattr(self.shell, "anim_group"):
                self.shell.anim_group.stop()
            if hasattr(self.shell, "desktop_anim_group"):
                self.shell.desktop_anim_group.stop()
            self.shell.close()
            self.shell.deleteLater()
            self.shell = None

    def open_to_tab(self, idx):
        if hasattr(self, 'shell') and self.shell:
            self.shell.open_to_tab(idx)
