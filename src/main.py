import locale
import os
import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget, QGridLayout, QLabel

from gamepad import GamepadManager
from core import Database, Player, scan_directory
from ui_view import (
    BackgroundManager, FirstRunView, FileBrowserView, LibraryView,
    VirtualKeyboard, RemoveLibraryView, PlayerView, ErrorPromptView
)

class MainWindow(QMainWindow):
    PLAYBACK_MODES = [
        ("one_shot", "One Shot"),
        ("loop", "Loop"),
        ("playlist", "Playlist"),
    ]

    QUIT_HOLD_SECONDS = 5  # precisa bater com o valor anunciado no README

    def __init__(self):
        super().__init__()
        self.setWindowTitle("CouchLib")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        
        self.setStyleSheet("QMainWindow, QStackedWidget { background: transparent; }")

        self.showFullScreen()
        self.raise_()
        self.activateWindow()

        self.db = Database()

        saved_mode = self.db.get_setting("playback_mode", "one_shot")
        mode_ids = [m[0] for m in self.PLAYBACK_MODES]
        self.playback_mode = saved_mode if saved_mode in mode_ids else "one_shot"

        self._exiting = False

        self.player = Player()
        self.player.end_of_file.connect(self._on_playback_ended)
        self.player.volume_changed.connect(self._on_player_volume_changed)
        self.player.playback_error.connect(self._on_playback_error)

        self.base_widget = QWidget()
        self.base_layout = QGridLayout(self.base_widget)
        self.base_layout.setContentsMargins(0, 0, 0, 0)

        self.bg_manager = BackgroundManager()
        self.stack = QStackedWidget()

        self.base_layout.addWidget(self.bg_manager, 0, 0)
        self.base_layout.addWidget(self.stack, 0, 0)

        self.setCentralWidget(self.base_widget)

        self._quit_overlay = QLabel(self)
        self._quit_overlay.setStyleSheet("""
            background-color: rgba(220, 20, 60, 230);
            color: white;
            font-size: 26px;
            font-weight: bold;
            padding: 15px 25px;
            border-radius: 12px;
            border: 2px solid white;
        """)
        self._quit_overlay.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._quit_overlay.hide()

        self._y_hold_seconds = 0
        self._quit_timer = QTimer(self)
        self._quit_timer.setInterval(1000)
        self._quit_timer.timeout.connect(self._on_quit_timer_tick)

        self.first_run_view = FirstRunView()
        self.file_browser_view = FileBrowserView()
        self.library_view = LibraryView(self.db)
        self.keyboard_view = VirtualKeyboard()
        self.remove_library_view = RemoveLibraryView()
        self.player_view = PlayerView(self.player)
        self.error_view = ErrorPromptView()

        for w in (self.first_run_view, self.file_browser_view, self.library_view, self.keyboard_view, self.remove_library_view, self.player_view, self.error_view):
            self.stack.addWidget(w)

        self.first_run_view.add_library_requested.connect(self._go_to_file_browser)
        self.file_browser_view.library_confirmed.connect(self._add_library_and_open)
        self.file_browser_view.cancelled.connect(self._go_back_to_library_or_first_run)

        self.library_view.video_selected.connect(self._play_video)
        self.library_view.exit_requested.connect(self._go_to_file_browser)
        self.library_view.search_requested.connect(self._open_virtual_keyboard)
        self.library_view.trash_requested.connect(self._open_remove_library_prompt)
        
        self.library_view.path_changed.connect(self._update_background_for_path)

        self.keyboard_view.search_accepted.connect(self._execute_search)
        self.keyboard_view.cancelled.connect(self._close_virtual_keyboard)

        self.remove_library_view.cancelled.connect(lambda: self.stack.setCurrentWidget(self.library_view))
        self.remove_library_view.confirmed.connect(self._remove_library)

        self.player_view.exit_requested.connect(lambda: self._return_to_library(save_position=True))
        self.player_view.mode_cycle_requested.connect(self._cycle_playback_mode)
        self.player_view.skip_requested.connect(self._skip_to_next_video)

        self.error_view.dismissed.connect(self._dismiss_error)

        self.player_view.set_mode_label(dict(self.PLAYBACK_MODES)[self.playback_mode])

        known_gamepad = self.db.get_known_gamepad()
        preferred_guid = known_gamepad["guid"] if known_gamepad else None

        self.gamepad = GamepadManager(preferred_guid=preferred_guid)
        self.gamepad.dpad_up.connect(lambda: self._dispatch("on_up"))
        self.gamepad.dpad_down.connect(lambda: self._dispatch("on_down"))
        self.gamepad.dpad_left.connect(lambda: self._dispatch("on_left"))
        self.gamepad.dpad_right.connect(lambda: self._dispatch("on_right"))
        self.gamepad.button_a.connect(lambda: self._dispatch("on_a"))
        self.gamepad.button_b.connect(lambda: self._dispatch("on_b"))
        self.gamepad.button_x.connect(lambda: self._dispatch("on_x"))
        
        self.gamepad.button_y.connect(self._on_y_pressed)
        self.gamepad.button_y_released.connect(self._on_y_released)
        
        self.gamepad.connected.connect(self._on_gamepad_connected)
        self.gamepad.disconnected.connect(self._on_gamepad_disconnected)
        self.gamepad.start()

        self._decide_initial_screen()

    def _update_background_for_path(self, target_path=None):
        bg_to_use = self.bg_manager.default_bg

        if target_path and hasattr(self.library_view, 'root_path'):
            root = self.library_view.root_path
            curr = target_path
            
            while curr and curr.startswith(root):
                test_bg = os.path.join(curr, "background.png")
                if os.path.isfile(test_bg):
                    bg_to_use = test_bg
                    break
                
                if curr == root:
                    break
                    
                curr = os.path.dirname(curr)

        self.bg_manager.update_background(bg_to_use)

    def _on_y_pressed(self):
        self._dispatch("on_y") 
        self._y_hold_seconds = 0
        self._quit_timer.start(1000)

    def _on_y_released(self):
        self._quit_timer.stop()
        self._quit_overlay.hide()

    def _on_quit_timer_tick(self):
        self._y_hold_seconds += 1
        remaining = self.QUIT_HOLD_SECONDS - self._y_hold_seconds
        if remaining <= 0:
            self.close()
        else:
            unit = "segundo" if remaining == 1 else "segundos"
            self._quit_overlay.setText(f"Fechará em {remaining} {unit}")
            self._quit_overlay.adjustSize()
            
            x_pos = self.width() - self._quit_overlay.width() - 30
            y_pos = 30
            self._quit_overlay.move(x_pos, y_pos)
            self._quit_overlay.show()
            self._quit_overlay.raise_()

    def _on_gamepad_connected(self, name, guid):
        self.db.set_known_gamepad(guid, name)
        print(f"[gamepad] conectado: {name}")

    def _on_gamepad_disconnected(self):
        print("[gamepad] desconectado — aguardando reconexão...")

    def _dispatch(self, method_name):
        current = self.stack.currentWidget()
        method = getattr(current, method_name, None)
        if callable(method):
            method()

    def _decide_initial_screen(self):
        libs = self.db.get_libraries()
        if libs:
            self.library_view.open_library(libs[0]["path"])
            self.stack.setCurrentWidget(self.library_view)
        else:
            self.stack.setCurrentWidget(self.first_run_view)

    def _go_to_file_browser(self):
        self.stack.setCurrentWidget(self.file_browser_view)

    def _go_back_to_library_or_first_run(self):
        libs = self.db.get_libraries()
        if libs:
            self.stack.setCurrentWidget(self.library_view)
        else:
            self.stack.setCurrentWidget(self.first_run_view)

    def _add_library_and_open(self, path):
        self.db.add_library(path)
        self.library_view.open_library(path)
        self.stack.setCurrentWidget(self.library_view)

    def _open_virtual_keyboard(self):
        self.keyboard_view.reset_state()
        self.stack.setCurrentWidget(self.keyboard_view)

    def _close_virtual_keyboard(self):
        self.stack.setCurrentWidget(self.library_view)

    def _execute_search(self, query):
        self.stack.setCurrentWidget(self.library_view)
        self.library_view.perform_search(query)

    def _open_remove_library_prompt(self):
        self.remove_library_view.selected_option = "Não"
        self.remove_library_view.update_focus()
        self.stack.setCurrentWidget(self.remove_library_view)

    def _remove_library(self):
        root_path = getattr(self.library_view, "root_path", None)
        if root_path:
            self.db.remove_library(root_path)
        else:
            self.db.clear_libraries()
        self.stack.setCurrentWidget(self.first_run_view)

    def _play_video(self, path):
        self._exiting = False
        self.player_view.current_video_path = path
        self.player_view.title_label.setText(os.path.basename(path))

        vol_str = self.db.get_setting("volume", "100")
        vol = int(vol_str) if vol_str.isdigit() else 100

        cache = self.db.get_video_cache(path)
        start_pos = cache["resume_position"] if cache and cache["resume_position"] else 0.0

        self.player_view.is_playlist_mode = (self.playback_mode == "playlist")
        self.player_view.skip_prompt.hide()

        # Ocultamos o background para não bloquear o visual do MPV que roda por baixo
        self.bg_manager.hide()
        self.setStyleSheet("QMainWindow, QStackedWidget { background: transparent; }")

        self.player.play(path, start_at=start_pos, volume=vol, loop=(self.playback_mode == "loop"))

        self.stack.setCurrentWidget(self.player_view)
        self.player_view._show_controls()

    def _get_next_video_in_folder(self, path):
        folder = os.path.dirname(path)
        _, videos = scan_directory(folder)
        if path not in videos:
            return None
        idx = videos.index(path)
        if idx + 1 < len(videos):
            return videos[idx + 1]
        return None

    def _skip_to_next_video(self):
        path = self.player_view.current_video_path
        next_path = self._get_next_video_in_folder(path) if path else None

        self.player_view.skip_prompt.hide()

        if next_path:
            self._is_skipping = True
            if path:
                self.db.set_resume_position(path, self.player._current_pos)
            self._play_video(next_path)
        else:
            self._return_to_library(save_position=False)

    def _on_playback_ended(self, reason: str):
        if getattr(self, '_is_skipping', False):
            self._is_skipping = False
            return

        path = self.player_view.current_video_path

        if reason == "eof":
            if path:
                self.db.set_resume_position(path, 0.0)

            if self.playback_mode == "playlist":
                next_path = self._get_next_video_in_folder(path) if path else None
                if next_path:
                    self._play_video(next_path)
                    return

            self._return_to_library(save_position=False)
        else:
            self._return_to_library(save_position=True)

    def _return_to_library(self, save_position: bool):
        if self._exiting:
            return
        self._exiting = True

        if save_position and self.player_view.current_video_path:
            self.db.set_resume_position(self.player_view.current_video_path, self.player._current_pos)

        self.player.stop()

        self.player_view._hide_timer.stop()
        self.player_view.panel.hide()
        self.player_view.skip_prompt.hide()

        # Restauramos o visual do background ao fechar o player
        self.bg_manager.show()
        self.setStyleSheet("QMainWindow, QStackedWidget { background: transparent; }")
        self.stack.setCurrentWidget(self.library_view)
        self.repaint()

    def _cycle_playback_mode(self):
        ids = [m[0] for m in self.PLAYBACK_MODES]
        labels = dict(self.PLAYBACK_MODES)
        current_idx = ids.index(self.playback_mode)
        self.playback_mode = ids[(current_idx + 1) % len(ids)]
        self.db.set_setting("playback_mode", self.playback_mode)
        self.player_view.set_mode_label(labels[self.playback_mode])
        self.player_view.is_playlist_mode = (self.playback_mode == "playlist")

        if self.stack.currentWidget() is self.player_view:
            self.player.set_loop(self.playback_mode == "loop")

    def _on_player_volume_changed(self, vol):
        self.db.set_setting("volume", str(vol))

    def _on_playback_error(self, msg):
        self.error_view.show_message(msg)
        QTimer.singleShot(0, lambda: self.stack.setCurrentWidget(self.error_view))

    def _dismiss_error(self):
        self._return_to_library(save_position=False)

    def closeEvent(self, event):
        self.gamepad.stop()
        self.player.shutdown()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    font = app.font()
    font.setFamily("Sans Serif")
    app.setFont(font)

    locale.setlocale(locale.LC_NUMERIC, "C")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

