import os
from pathlib import Path

from PySide6.QtCore import (
    Qt, QSize, QTimer, Signal, QPropertyAnimation, QEasingCurve, QRect, Property
)
from PySide6.QtGui import (
    QIcon, QPixmap, QColor, QPainter, QBrush, QPen, QLinearGradient, QPainterPath
)
from PySide6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QLabel, QListView,
    QPushButton, QSlider, QStyledItemDelegate, QVBoxLayout, QWidget
)

from core import Database, Player, SearchSignals, request_search_async, scan_directory
from ui_models import LibraryModel

GRID_ITEM_SIZE = QSize(350, 270)
THUMB_SIZE = QSize(320, 180)

# --- PALETA DE CORES ---
BG_COLOR = "#0f0f13"
CARD_BG = "#1e1e26"
TEXT_MAIN = "#f0f0f0"
TEXT_MUTED = "#8a8a99"

STY_SEARCH_UNFOCUSED = f"""
    background: {CARD_BG}; color: {TEXT_MUTED}; font-size: 20px;
    padding: 15px; border-radius: 12px; border: 2px solid transparent;
"""
STY_SEARCH_FOCUSED = f"""
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2b5876, stop:1 #4e4376);
    color: white; font-size: 20px; font-weight: bold;
    padding: 15px; border-radius: 12px; border: 2px solid white;
"""
STY_TRASH_UNFOCUSED = f"""
    background: {CARD_BG}; color: {TEXT_MUTED}; font-size: 20px;
    padding: 15px; border-radius: 12px; border: 2px solid transparent;
"""
STY_TRASH_FOCUSED = f"""
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #c0392b, stop:1 #e74c3c);
    color: white; font-size: 20px; font-weight: bold;
    padding: 15px; border-radius: 12px; border: 2px solid white;
"""

class ModernMarqueeDelegate(QStyledItemDelegate):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._offset = 0
        self._timer = QTimer(self)
        self._timer.setInterval(60)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self):
        self._offset += 2
        if self.parent() is not None:
            self.parent().viewport().update()

    def paint(self, painter: QPainter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)

        rect = option.rect
        is_folder = index.data(LibraryModel.IS_FOLDER_ROLE)
        name = index.data(Qt.DisplayRole) or ""
        thumb_icon = index.data(Qt.DecorationRole)

        is_selected = bool(option.state & self.parent().style().StateFlag.State_Selected) if self.parent() else False
        is_list_mode = self.parent().viewMode() == QListView.ListMode if self.parent() else False

        card_rect = rect.adjusted(10, 10, -10, -10)

        if is_selected:
            grad = QLinearGradient(card_rect.topLeft(), card_rect.bottomRight())
            grad.setColorAt(0, QColor("#2b5876"))
            grad.setColorAt(1, QColor("#4e4376"))
            painter.setBrush(QBrush(grad))
            painter.setPen(QPen(QColor("#ffffff"), 2))
            card_rect = rect.adjusted(6, 6, -6, -6)
        else:
            painter.setBrush(QColor(CARD_BG))
            painter.setPen(Qt.NoPen)

        painter.drawRoundedRect(card_rect, 14, 14)
        painter.setPen(QColor(TEXT_MAIN))

        if is_list_mode:
            thumb_rect = QRect(card_rect.x() + 10, card_rect.y() + 10, 180, card_rect.height() - 20)
            text_rect = QRect(thumb_rect.right() + 20, card_rect.y(), card_rect.width() - thumb_rect.width() - 40, card_rect.height())

            self._draw_thumbnail(painter, thumb_rect, thumb_icon, is_folder)

            font = painter.font()
            font.setPointSize(16)
            font.setBold(is_selected)
            painter.setFont(font)

            flags = int(Qt.AlignVCenter) | int(Qt.AlignLeft)
            self._draw_marquee_text(painter, text_rect, name, is_selected, flags)
        else:
            thumb_rect = QRect(card_rect.x() + 10, card_rect.y() + 10, card_rect.width() - 20, THUMB_SIZE.height())
            text_rect = QRect(card_rect.x() + 10, thumb_rect.bottom() + 10, card_rect.width() - 20, card_rect.height() - thumb_rect.height() - 20)

            self._draw_thumbnail(painter, thumb_rect, thumb_icon, is_folder)

            font = painter.font()
            font.setPointSize(14)
            font.setBold(is_selected)
            painter.setFont(font)

            flags = int(Qt.AlignVCenter) | int(Qt.AlignHCenter)
            self._draw_marquee_text(painter, text_rect, name, is_selected, flags)

        painter.restore()

    def _draw_thumbnail(self, painter, rect, icon, is_folder):
        painter.save()
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        painter.setClipPath(path)

        if icon and not is_folder:
            icon.paint(painter, rect, Qt.AlignCenter)
        else:
            painter.fillRect(rect, QColor("#2a2a35"))
            font = painter.font()
            font.setPointSize(32)
            painter.setFont(font)
            painter.drawText(rect, Qt.AlignCenter, "📁" if is_folder else "🎬")
        painter.restore()

    def _draw_marquee_text(self, painter, rect, text, selected, alignment_flags):
        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(text)

        if selected and text_width > rect.width():
            shift = int(self._offset % (text_width + 40))
            painter.save()
            painter.setClipRect(rect)

            marquee_flags = int(Qt.AlignVCenter) | int(Qt.AlignLeft) | int(Qt.TextSingleLine)

            rect1 = QRect(rect.x() - shift, rect.y(), text_width + 50, rect.height())
            rect2 = QRect(rect.x() - shift + text_width + 40, rect.y(), text_width + 50, rect.height())

            painter.drawText(rect1, marquee_flags, text)
            painter.drawText(rect2, marquee_flags, text)

            painter.restore()
        else:
            final_flags = alignment_flags | int(Qt.TextSingleLine)
            painter.drawText(rect, final_flags, text)

    def sizeHint(self, option, index):
        if self.parent() and self.parent().viewMode() == QListView.ListMode:
            return QSize(self.parent().viewport().width(), 140)
        return GRID_ITEM_SIZE


class AnimatedWidget(QWidget):
    pass


class VirtualKeyboard(AnimatedWidget):
    search_accepted = Signal(str)
    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.query = ""
        self.current_row = 0
        self.current_col = 0

        self.layout_config = [
            [{'key': 'Q'}, {'key': 'W'}, {'key': 'E'}, {'key': 'R'}, {'key': 'T'}, {'key': 'Y'}, {'key': 'U'}, {'key': 'I'}, {'key': 'O'}, {'key': 'P'}],
            [{'key': 'A', 'ml': 25}, {'key': 'S'}, {'key': 'D'}, {'key': 'F'}, {'key': 'G'}, {'key': 'H'}, {'key': 'J'}, {'key': 'K'}, {'key': 'L'}, {'key': '-'}],
            [{'key': 'Z', 'ml': 45}, {'key': 'X'}, {'key': 'C'}, {'key': 'V'}, {'key': 'B'}, {'key': 'N'}, {'key': 'M'}, {'key': '_'}, {'key': '.'}, {'key': 'Backspace', 'w': 140, 'ml': 15}],
            [{'key': '1'}, {'key': '2'}, {'key': '3'}, {'key': '4'}, {'key': '5'}, {'key': '6'}, {'key': '7'}, {'key': '8'}, {'key': '9'}, {'key': '0'}],
            [{'key': 'Espaço', 'w': 380}, {'key': 'Buscar', 'w': 180, 'ml': 30}, {'key': 'Cancelar', 'w': 180, 'ml': 15}]
        ]

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        self.query_label = QLabel("Digite a pesquisa...")
        self.query_label.setStyleSheet(f"""
            color: white; font-size: 32px; font-weight: bold; background: #1e1e26;
            padding: 20px; border-radius: 12px; border: 2px solid #4e4376; margin-bottom: 30px;
        """)
        self.query_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.query_label)

        v_keyboard_layout = QVBoxLayout()
        v_keyboard_layout.setSpacing(10)
        self.labels = []

        for row_config in self.layout_config:
            h_row_layout = QHBoxLayout()
            h_row_layout.setAlignment(Qt.AlignCenter)
            row_labels = []

            for btn_cfg in row_config:
                lbl = QLabel(btn_cfg['key'])
                lbl.setAlignment(Qt.AlignCenter)

                w = btn_cfg.get('w', 70)
                ml = btn_cfg.get('ml', 5)

                lbl.setFixedSize(w, 70)
                h_row_layout.addSpacing(ml)
                h_row_layout.addWidget(lbl)

                row_labels.append(lbl)

            v_keyboard_layout.addLayout(h_row_layout)
            self.labels.append(row_labels)

        layout.addLayout(v_keyboard_layout)
        self.setStyleSheet(f"VirtualKeyboard {{ background: transparent; }}")
        self.update_focus()

    def update_focus(self):
        for r, row in enumerate(self.labels):
            for c, lbl in enumerate(row):
                if r == self.current_row and c == self.current_col:
                    lbl.setStyleSheet(STY_SEARCH_FOCUSED)
                else:
                    lbl.setStyleSheet(STY_SEARCH_UNFOCUSED)

    def on_up(self):
        self.current_row = max(0, self.current_row - 1)
        self._adjust_col()
        self.update_focus()

    def on_down(self):
        self.current_row = min(len(self.layout_config) - 1, self.current_row + 1)
        self._adjust_col()
        self.update_focus()

    def on_left(self):
        self.current_col = max(0, self.current_col - 1)
        self.update_focus()

    def on_right(self):
        self.current_col = min(len(self.layout_config[self.current_row]) - 1, self.current_col + 1)
        self.update_focus()

    def _adjust_col(self):
        max_col = len(self.layout_config[self.current_row]) - 1
        if self.current_col > max_col:
            self.current_col = max_col

    def on_a(self):
        key = self.layout_config[self.current_row][self.current_col]['key']
        if key == 'Backspace':
            self.query = self.query[:-1]
        elif key == 'Espaço':
            self.query += ' '
        elif key == 'Cancelar':
            self.cancelled.emit()
            return
        elif key == 'Buscar':
            if self.query.strip():
                self.search_accepted.emit(self.query.strip())
            return
        else:
            self.query += key

        self.query_label.setText(self.query if self.query else "Digite a pesquisa...")

    def on_b(self):
        self.cancelled.emit()
    def on_x(self): pass
    def on_y(self): pass

    def reset_state(self):
        self.query = ""
        self.query_label.setText("Digite a pesquisa...")
        self.current_row = 0
        self.current_col = 0
        self.update_focus()


class FirstRunView(AnimatedWidget):
    add_library_requested = Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        title = QLabel("Bem-vindo ao CouchLib")
        title.setStyleSheet(f"font-size: 42px; font-weight: bold; color: {TEXT_MAIN};")
        title.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Sua biblioteca offline de mídia")
        subtitle.setStyleSheet(f"font-size: 20px; color: {TEXT_MUTED}; margin-bottom: 40px;")
        subtitle.setAlignment(Qt.AlignCenter)

        self.button = QLabel("➕  Adicionar Diretório")
        self.button.setAlignment(Qt.AlignCenter)
        self.button.setStyleSheet(f"""
            font-size: 24px; font-weight: bold; color: white;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2b5876, stop:1 #4e4376);
            padding: 20px 50px; border-radius: 16px; border: 2px solid white;
        """)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.button, alignment=Qt.AlignHCenter)
        self.setStyleSheet("FirstRunView { background: transparent; }")

    def on_a(self): self.add_library_requested.emit()
    def on_up(self): pass
    def on_down(self): pass
    def on_left(self): pass
    def on_right(self): pass
    def on_b(self): pass
    def on_y(self): pass


class FileBrowserView(AnimatedWidget):
    library_confirmed = Signal(str)
    cancelled = Signal()
    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_path = str(Path.home())
        self._entries = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(50, 40, 50, 40)

        header = QLabel("Selecione a Pasta da Biblioteca")
        header.setStyleSheet(f"color: {TEXT_MAIN}; font-size: 28px; font-weight: bold;")

        self.path_label = QLabel(self.current_path)
        self.path_label.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 16px; margin-bottom: 10px;")

        self.list_view = QListView()
        self.list_view.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list_view.setStyleSheet(f"""
            QListView {{ background: transparent; color: {TEXT_MAIN}; font-size: 22px; border: none; outline: none; }}
            QListView::item {{ padding: 15px; border-radius: 8px; }}
            QListView::item:selected {{ background: #2b5876; font-weight: bold; border: 1px solid white; }}
        """)

        hint = QLabel("A/✕: Abrir Pasta   •   Y/△: Confirmar (Segure p/ Sair)   •   B/○: Voltar")
        hint.setStyleSheet(f"color:{TEXT_MUTED}; font-size:16px; margin-top: 10px;")
        hint.setAlignment(Qt.AlignCenter)

        layout.addWidget(header)
        layout.addWidget(self.path_label)
        layout.addWidget(self.list_view)
        layout.addWidget(hint)
        self.setStyleSheet("FirstRunView { background: transparent; }")

        from PySide6.QtCore import QStringListModel
        self._model = QStringListModel()
        self.list_view.setModel(self._model)
        self._reload()

    def _reload(self):
        folders, _ = scan_directory(self.current_path)
        self._entries = folders
        names = [f"📁 {os.path.basename(f)}" for f in folders]
        self._model.setStringList(names)
        self.path_label.setText(self.current_path)
        if names: self.list_view.setCurrentIndex(self._model.index(0))

    def on_up(self):
        new_idx = self.list_view.moveCursor(QAbstractItemView.MoveUp, Qt.NoModifier)
        if new_idx.isValid(): self.list_view.setCurrentIndex(new_idx)
    def on_down(self):
        new_idx = self.list_view.moveCursor(QAbstractItemView.MoveDown, Qt.NoModifier)
        if new_idx.isValid(): self.list_view.setCurrentIndex(new_idx)
    def on_left(self): pass
    def on_right(self): pass
    def on_a(self):
        idx = self.list_view.currentIndex()
        if idx.isValid():
            self.current_path = self._entries[idx.row()]
            self._reload()
    def on_b(self):
        parent = os.path.dirname(self.current_path.rstrip("/"))
        if parent and parent != self.current_path:
            self.current_path = parent
            self._reload()
        else:
            self.cancelled.emit()
    def on_y(self): self.library_confirmed.emit(self.current_path)


class RemoveLibraryView(AnimatedWidget):
    confirmed = Signal()
    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.selected_option = "Não"

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        msg = QLabel(
            "Esse botão serve para remover sua bíblioteca principal. "
            "Não se preocupe, isso não vai excluir os seus vídeos, apenas irá resetar a "
            "seleção inicial da sua bíblioteca principal. Deseja remover sua bíblioteca atual?"
        )
        msg.setWordWrap(True)
        msg.setAlignment(Qt.AlignCenter)
        msg.setStyleSheet(f"color: {TEXT_MAIN}; font-size: 26px; padding: 20px; max-width: 900px; margin-bottom: 30px;")

        buttons_layout = QHBoxLayout()
        buttons_layout.setAlignment(Qt.AlignCenter)
        buttons_layout.setSpacing(50)

        self.btn_yes = QLabel("Sim")
        self.btn_yes.setAlignment(Qt.AlignCenter)
        self.btn_yes.setFixedSize(150, 70)

        self.btn_no = QLabel("Não")
        self.btn_no.setAlignment(Qt.AlignCenter)
        self.btn_no.setFixedSize(150, 70)

        buttons_layout.addWidget(self.btn_yes)
        buttons_layout.addWidget(self.btn_no)

        hint = QLabel("Confirme com A/✕")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 18px; margin-top: 40px;")

        layout.addWidget(msg)
        layout.addLayout(buttons_layout)
        layout.addWidget(hint)

        self.setStyleSheet("FirstRunView { background: transparent; }")
        self.update_focus()

    def update_focus(self):
        base_style = "font-size: 26px; font-weight: bold; border-radius: 12px; border: 2px solid transparent;"

        style_yes_unfocus = base_style + " background: rgba(46, 204, 113, 0.15); color: #2ecc71;"
        style_yes_focus = base_style + " background: #2ecc71; color: white; border: 2px solid white;"

        style_no_unfocus = base_style + " background: rgba(231, 76, 60, 0.15); color: #e74c3c;"
        style_no_focus = base_style + " background: #e74c3c; color: white; border: 2px solid white;"

        if self.selected_option == "Sim":
            self.btn_yes.setStyleSheet(style_yes_focus)
            self.btn_no.setStyleSheet(style_no_unfocus)
        else:
            self.btn_yes.setStyleSheet(style_yes_unfocus)
            self.btn_no.setStyleSheet(style_no_focus)

    def on_left(self):
        self.selected_option = "Sim"
        self.update_focus()

    def on_right(self):
        self.selected_option = "Não"
        self.update_focus()

    def on_a(self):
        if self.selected_option == "Sim":
            self.confirmed.emit()
        else:
            self.cancelled.emit()

    def on_b(self):
        self.cancelled.emit()

    def on_up(self): pass
    def on_down(self): pass
    def on_x(self): pass
    def on_y(self): pass


class ErrorPromptView(AnimatedWidget):
    """Tela de erro navegável por gamepad.

    Substitui o antigo QMessageBox.critical(), que era modal e só podia
    ser fechado com mouse/teclado — quebrando a promessa de que o CouchLib
    é operável 100% com gamepad. Aqui, A/✕ ou B/○ dispensam a mensagem.
    """
    dismissed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)

        icon = QLabel("⚠️")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size: 64px; background: transparent;")

        self.msg_label = QLabel("")
        self.msg_label.setWordWrap(True)
        self.msg_label.setAlignment(Qt.AlignCenter)
        self.msg_label.setStyleSheet(
            f"color: {TEXT_MAIN}; font-size: 26px; padding: 20px; max-width: 900px; background: transparent;"
        )

        self.btn_ok = QLabel("OK")
        self.btn_ok.setAlignment(Qt.AlignCenter)
        self.btn_ok.setFixedSize(160, 70)
        self.btn_ok.setStyleSheet("""
            font-size: 26px; font-weight: bold; border-radius: 12px;
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2b5876, stop:1 #4e4376);
            color: white; border: 2px solid white;
        """)

        hint = QLabel("Confirme com A/✕ ou B/○")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 18px; margin-top: 30px; background: transparent;")

        layout.addWidget(icon)
        layout.addWidget(self.msg_label)
        layout.addWidget(self.btn_ok, alignment=Qt.AlignHCenter)
        layout.addWidget(hint)
        self.setStyleSheet("ErrorPromptView { background: transparent; }")

    def show_message(self, text: str):
        self.msg_label.setText(text)

    def on_a(self): self.dismissed.emit()
    def on_b(self): self.dismissed.emit()
    def on_up(self): pass
    def on_down(self): pass
    def on_left(self): pass
    def on_right(self): pass
    def on_x(self): pass
    def on_y(self): pass


class LibraryView(AnimatedWidget):
    video_selected = Signal(str)
    exit_requested = Signal()
    search_requested = Signal()
    trash_requested = Signal()
    path_changed = Signal(str)

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self._history = []
        self.is_search_mode = False
        self.model = LibraryModel(db)

        self._search_signals = SearchSignals()
        self._search_signals.ready.connect(self._on_search_results)
        self._last_query = None

        top_layout = QHBoxLayout()
        self.search_bar = QLabel("🔍 Buscar na Biblioteca...")
        self.search_bar.setAlignment(Qt.AlignCenter)
        self.search_bar.setStyleSheet(STY_SEARCH_UNFOCUSED)

        self.trash_btn = QLabel("🗑️ Remover")
        self.trash_btn.setAlignment(Qt.AlignCenter)
        self.trash_btn.setStyleSheet(STY_TRASH_UNFOCUSED)

        top_layout.addWidget(self.search_bar, 1)
        top_layout.addWidget(self.trash_btn, 0)

        self.view = QListView()
        self.view.setModel(self.model)
        self.view.setItemDelegate(ModernMarqueeDelegate(self.view))
        self.view.setSelectionMode(QAbstractItemView.SingleSelection)
        self.view.setResizeMode(QListView.Adjust)
        self.view.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.view.setStyleSheet("QListView { background: transparent; border: none; outline: none; }")
        self._set_grid_mode(True)

        self.focus_area = "list"

        self.breadcrumb = QLabel("")
        self.breadcrumb.setStyleSheet(f"color: {TEXT_MAIN}; font-size: 24px; font-weight: bold; padding: 20px 20px 0px 30px;")

        hint = QLabel("A/✕: Abrir   •   X/□: Alterar Visualização   •   B/○: Voltar   •   Segure Y/△ p/ Sair")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 16px; padding: 15px;")

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.addLayout(top_layout)
        layout.addWidget(self.breadcrumb)
        layout.addWidget(self.view)
        layout.addWidget(hint)
        self.setStyleSheet("FirstRunView { background: transparent; }")

    def _set_grid_mode(self, grid: bool):
        self.grid_mode = grid
        if grid:
            self.view.setViewMode(QListView.IconMode)
            self.view.setGridSize(GRID_ITEM_SIZE)
            self.view.setFlow(QListView.LeftToRight)
            self.view.setWrapping(True)
        else:
            self.view.setViewMode(QListView.ListMode)
            self.view.setGridSize(QSize())
            self.view.setFlow(QListView.TopToBottom)
            self.view.setWrapping(False)

    def _update_header_focus(self):
        if self.focus_area == "search_bar":
            self.search_bar.setStyleSheet(STY_SEARCH_FOCUSED)
            self.trash_btn.setStyleSheet(STY_TRASH_UNFOCUSED)
        elif self.focus_area == "trash_btn":
            self.search_bar.setStyleSheet(STY_SEARCH_UNFOCUSED)
            self.trash_btn.setStyleSheet(STY_TRASH_FOCUSED)
        else:
            self.search_bar.setStyleSheet(STY_SEARCH_UNFOCUSED)
            self.trash_btn.setStyleSheet(STY_TRASH_UNFOCUSED)

    def open_library(self, root_path: str):
        self.root_path = root_path
        self.current_path = root_path
        self._history = []
        self.is_search_mode = False
        self.focus_area = "list"
        self._update_header_focus()
        self._reload()

    def _reload(self):
        self.model.load(self.current_path)
        display_name = os.path.basename(self.current_path) if self.current_path != self.root_path else "Biblioteca Principal"
        self.breadcrumb.setText(f"📂 {display_name}")
        if self.model.rowCount() > 0: self.view.setCurrentIndex(self.model.index(0, 0))
        
        self.path_changed.emit(self.current_path)

    def perform_search(self, query: str):
        self.focus_area = "list"
        self._update_header_focus()
        self.is_search_mode = True
        self._last_query = query

        self.model.load_search_results([], [])
        self.breadcrumb.setText(f"🔍 Buscando por: '{query}'...")
        request_search_async(self.root_path, query, self._search_signals)

    def _on_search_results(self, query: str, folders: list, videos: list):
        if query != self._last_query:
            return
        self.model.load_search_results(folders, videos)
        self.breadcrumb.setText(f"🔍 Resultados da busca por: '{query}'")
        if self.model.rowCount() > 0:
            self.view.setCurrentIndex(self.model.index(0, 0))

    def on_up(self):
        if self.focus_area in ["search_bar", "trash_btn"]: return
        idx = self.view.currentIndex()
        new_idx = self.view.moveCursor(QAbstractItemView.MoveUp, Qt.NoModifier)
        if new_idx.row() == idx.row() or not new_idx.isValid():
            self.focus_area = "search_bar"
            self._update_header_focus()
            self.view.clearSelection()
        else:
            self.view.setCurrentIndex(new_idx)

    def on_down(self):
        if self.focus_area in ["search_bar", "trash_btn"]:
            self.focus_area = "list"
            self._update_header_focus()
            if self.model.rowCount() > 0:
                self.view.setCurrentIndex(self.model.index(0, 0))
        else:
            new_idx = self.view.moveCursor(QAbstractItemView.MoveDown, Qt.NoModifier)
            if new_idx.isValid(): self.view.setCurrentIndex(new_idx)

    def on_left(self):
        if self.focus_area == "trash_btn":
            self.focus_area = "search_bar"
            self._update_header_focus()
        elif self.focus_area == "list":
            new_idx = self.view.moveCursor(QAbstractItemView.MoveLeft, Qt.NoModifier)
            if new_idx.isValid(): self.view.setCurrentIndex(new_idx)

    def on_right(self):
        if self.focus_area == "search_bar":
            self.focus_area = "trash_btn"
            self._update_header_focus()
        elif self.focus_area == "list":
            new_idx = self.view.moveCursor(QAbstractItemView.MoveRight, Qt.NoModifier)
            if new_idx.isValid(): self.view.setCurrentIndex(new_idx)

    def on_a(self):
        if self.focus_area == "search_bar":
            self.search_requested.emit()
            return

        if self.focus_area == "trash_btn":
            self.trash_requested.emit()
            return

        idx = self.view.currentIndex()
        if not idx.isValid(): return
        is_folder = self.model.data(idx, LibraryModel.IS_FOLDER_ROLE)
        path = self.model.data(idx, LibraryModel.PATH_ROLE)

        if is_folder:
            if not self.is_search_mode:
                self._history.append(self.current_path)
            self.current_path = path
            self.is_search_mode = False
            self._reload()
        else:
            self.video_selected.emit(path)

    def on_b(self):
        if self.focus_area in ["search_bar", "trash_btn"]:
            self.focus_area = "list"
            self._update_header_focus()
            if self.model.rowCount() > 0:
                self.view.setCurrentIndex(self.model.index(0, 0))
            return

        if self.is_search_mode:
            self.is_search_mode = False
            self._reload()
            return

        if self._history:
            self.current_path = self._history.pop()
            self._reload()
        else:
            self.exit_requested.emit()

    def on_x(self): self._set_grid_mode(not self.grid_mode)
    def on_y(self): pass


class PlayerView(QWidget):
    exit_requested = Signal()
    mode_cycle_requested = Signal()
    skip_requested = Signal()

    FOCUS_CONTROLS = "controls"
    FOCUS_VOLUME = "volume"
    FOCUS_SEEKBAR = "seekbar"

    def __init__(self, player: Player, parent=None):
        super().__init__(parent)
        self.player = player
        self.current_video_path = None
        self.focus_area = self.FOCUS_CONTROLS
        self.control_index = 0
        self._duration = 0.0
        self.is_playlist_mode = False

        self.setStyleSheet("PlayerView { background: transparent; }")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(50, 50, 50, 50)

        main_layout.addStretch(1)

        self.skip_prompt = QLabel("Pular para o próximo... (A / ✕)")
        self.skip_prompt.setStyleSheet("""
            background: rgba(43, 88, 118, 230);
            color: white; font-weight: bold; font-size: 20px;
            padding: 15px 25px; border-radius: 12px;
            border: 2px solid white;
        """)
        self.skip_prompt.hide()

        self.panel = QWidget()
        self.panel.setStyleSheet("""
            background: rgba(25, 25, 32, 220);
            border-radius: 20px;
            border: 1px solid rgba(255,255,255, 30);
        """)
        self.panel.setFixedWidth(1000)
        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(30, 30, 30, 30)

        self.title_label = QLabel("Reproduzindo...")
        self.title_label.setStyleSheet(f"color: white; font-size: 36px; font-weight: bold; background: transparent;")

        self.track_label = QLabel("")
        self.track_label.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 16px; background: transparent;")
        self.track_label.setAlignment(Qt.AlignCenter)

        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(100)
        self.volume_slider.setStyleSheet("QSlider::handle:horizontal { background: #2b5876; width: 18px; border-radius: 9px; }")
        self.volume_slider.hide()

        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 1000)
        self.seek_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 8px; background: rgba(255,255,255,40); border-radius: 4px; }
            QSlider::handle:horizontal { background: white; width: 16px; margin: -4px 0; border-radius: 8px; }
            QSlider::sub-page:horizontal { background: #2b5876; border-radius: 4px; }
        """)

        self.btn_play = QPushButton("⏯ Play")
        self.btn_back5 = QPushButton("⏪ -10s")
        self.btn_fwd5 = QPushButton("⏩ +10s")
        self.btn_audio = QPushButton("🎧 Áudio")
        self.btn_subtitle = QPushButton("💬 Legenda")
        self.btn_volume = QPushButton("🔊 Volume")
        self.btn_mode = QPushButton("🔂 Modo")
        self.btn_exit = QPushButton("✕ Sair")

        self.controls = [
            self.btn_play, self.btn_back5, self.btn_fwd5,
            self.btn_audio, self.btn_subtitle, self.btn_volume, self.btn_mode, self.btn_exit
        ]

        controls_row = QHBoxLayout()
        controls_row.setSpacing(12)
        for b in self.controls:
            b.setStyleSheet("""
                QPushButton {
                    font-size: 18px; padding: 14px 10px; color: white;
                    background: rgba(255, 255, 255, 10); border-radius: 12px; border: none;
                }
                QPushButton:focus, QPushButton[active='true'] {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #2b5876, stop:1 #4e4376);
                    font-weight: bold; border: 2px solid white;
                }
            """)
            controls_row.addWidget(b)

        panel_layout.addWidget(self.title_label)
        panel_layout.addSpacing(10)
        panel_layout.addWidget(self.track_label)
        panel_layout.addWidget(self.volume_slider)
        panel_layout.addSpacing(20)
        panel_layout.addWidget(self.seek_slider)
        panel_layout.addSpacing(30)
        panel_layout.addLayout(controls_row)

        bottom_row = QHBoxLayout()
        left_space = QVBoxLayout()
        bottom_row.addLayout(left_space, 1)

        bottom_row.addWidget(self.panel, 0, Qt.AlignBottom | Qt.AlignHCenter)

        right_space = QVBoxLayout()
        right_space.addStretch(1)
        right_space.addWidget(self.skip_prompt, 0, Qt.AlignBottom | Qt.AlignRight)
        bottom_row.addLayout(right_space, 1)

        main_layout.addLayout(bottom_row)

        self._hide_timer = QTimer(self)
        self._hide_timer.setInterval(5000)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self._hide_controls)

        self.player.position_changed.connect(self._on_position)
        self.player.duration_changed.connect(self._on_duration)
        self.player.volume_changed.connect(self._on_volume_changed)

        self._update_control_focus()

    def play_video(self, path: str):
        self.current_video_path = path
        self.title_label.setText(os.path.basename(path))
        self.player.play(path)
        self._show_controls()

    def _refresh_volume_display(self):
        value = self.player._volume
        muted = self.player._mute
        self.volume_slider.setValue(value)
        status = " (Mutado)" if muted else ""
        self.track_label.setText(f"Volume: {value}%{status}")
        self.track_label.show()

    def _on_volume_changed(self, value):
        self.volume_slider.setValue(value)

    def _show_controls(self):
        self.panel.show()
        self._hide_timer.start()

    def _hide_controls(self):
        self.panel.hide()
        self.focus_area = self.FOCUS_CONTROLS
        self.volume_slider.hide()
        self.track_label.hide()

    def _on_position(self, seconds):
        if self._duration > 0:
            self.seek_slider.blockSignals(True)
            self.seek_slider.setValue(int((seconds / self._duration) * 1000))
            self.seek_slider.blockSignals(False)

            if self.is_playlist_mode:
                if (seconds / self._duration) >= 0.90:
                    if self.skip_prompt.isHidden():
                        self.skip_prompt.show()
                else:
                    if not self.skip_prompt.isHidden():
                        self.skip_prompt.hide()

    def _on_duration(self, seconds):
        self._duration = seconds

    def _update_control_focus(self):
        for i, b in enumerate(self.controls):
            b.setProperty("active", i == self.control_index and self.focus_area == self.FOCUS_CONTROLS)
            b.style().unpolish(b)
            b.style().polish(b)

    def _wake_up_if_hidden(self) -> bool:
        if self.panel.isHidden():
            self._show_controls()
            return True
        return False

    def on_up(self):
        if self._wake_up_if_hidden(): return

        if self.focus_area == self.FOCUS_CONTROLS:
            self.focus_area = self.FOCUS_SEEKBAR
        elif self.focus_area == self.FOCUS_VOLUME:
            self.player.change_volume(5)
            self._refresh_volume_display()
        self._show_controls()
        self._update_control_focus()

    def on_down(self):
        if self._wake_up_if_hidden(): return

        if self.focus_area == self.FOCUS_SEEKBAR:
            self.focus_area = self.FOCUS_CONTROLS
        elif self.focus_area == self.FOCUS_VOLUME:
            self.player.change_volume(-5)
            self._refresh_volume_display()
        self._show_controls()
        self._update_control_focus()

    def on_left(self):
        if self.panel.isHidden():
            self.player.seek_relative(-10)
            self._show_controls()
            return

        if self.focus_area == self.FOCUS_CONTROLS:
            self.control_index = (self.control_index - 1) % len(self.controls)
            self._update_control_focus()
        elif self.focus_area == self.FOCUS_SEEKBAR:
            self.player.seek_relative(-10)
        elif self.focus_area == self.FOCUS_VOLUME:
            self.player.change_volume(-5)
            self._refresh_volume_display()
        self._show_controls()

    def on_right(self):
        if self.panel.isHidden():
            self.player.seek_relative(10)
            self._show_controls()
            return

        if self.focus_area == self.FOCUS_CONTROLS:
            self.control_index = (self.control_index + 1) % len(self.controls)
            self._update_control_focus()
        elif self.focus_area == self.FOCUS_SEEKBAR:
            self.player.seek_relative(10)
        elif self.focus_area == self.FOCUS_VOLUME:
            self.player.change_volume(5)
            self._refresh_volume_display()
        self._show_controls()

    def on_a(self):
        if not self.skip_prompt.isHidden() and self.panel.isHidden():
            self.skip_requested.emit()
            return

        if self.panel.isHidden():
            self.player.toggle_pause()
            self._show_controls()
            return

        if self.focus_area == self.FOCUS_VOLUME:
            self.player.toggle_mute()
            self._refresh_volume_display()
            self._show_controls()
            return

        if self.focus_area == self.FOCUS_CONTROLS:
            btn = self.controls[self.control_index]
            if btn is self.btn_play:
                self.player.toggle_pause()
            elif btn is self.btn_back5:
                self.player.seek_relative(-10)
            elif btn is self.btn_fwd5:
                self.player.seek_relative(10)
            elif btn is self.btn_audio:
                self.player.cycle_audio_track()
                self.track_label.setText("Faixa de Áudio Alterada")
                self.track_label.show()
            elif btn is self.btn_subtitle:
                self.player.cycle_subtitle_track()
                self.track_label.setText("Faixa de Legenda Alterada")
                self.track_label.show()
            elif btn is self.btn_volume:
                self.focus_area = self.FOCUS_VOLUME
                self.volume_slider.show()
                self._refresh_volume_display()
            elif btn is self.btn_mode:
                self.mode_cycle_requested.emit()
            elif btn is self.btn_exit:
                self.exit_requested.emit()
        self._show_controls()

    def set_mode_label(self, text: str):
        self.btn_mode.setText(f"🔂 Modo: {text}")
        self.track_label.setText(f"Modo de reprodução: {text}")
        self.track_label.show()

    def on_b(self):
        if self.focus_area != self.FOCUS_CONTROLS:
            self.focus_area = self.FOCUS_CONTROLS
            self.volume_slider.hide()
            self._update_control_focus()
            self._show_controls()
        else:
            self._hide_controls()

    def on_x(self):
        self.player.cycle_aspect_ratio()

    def on_y(self): pass


class BackgroundManager(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.default_bg = os.path.expanduser("~/.local/share/CouchLib/background.png")
        self.current_bg_path = None
        
        self.original_current = QPixmap()
        self.original_next = QPixmap()
        
        self.scaled_current = QPixmap()
        self.scaled_next = QPixmap()
        self.last_size = QSize()
        
        self._fade_value = 0.0

        self.anim = QPropertyAnimation(self, b"fade_value")
        self.anim.setDuration(400)
        self.anim.setStartValue(0.0) 
        self.anim.setEndValue(1.0)
        self.anim.setEasingCurve(QEasingCurve.InOutQuad)
        self.anim.finished.connect(self._on_fade_finished)

    @Property(float)
    def fade_value(self):
        return self._fade_value

    @fade_value.setter
    def fade_value(self, val):
        self._fade_value = val
        self.update()

    def _on_fade_finished(self):
        self.original_current = self.original_next
        self.scaled_current = self.scaled_next
        self._fade_value = 0.0
        self.update()

    def update_background(self, new_path):
        if not new_path or not os.path.exists(new_path):
            new_path = self.default_bg

        if new_path == self.current_bg_path:
            return

        self.current_bg_path = new_path
        self.original_next = QPixmap(new_path)
        
        if not self.size().isEmpty():
            self.scaled_next = self._scale_pixmap(self.original_next, self.size())
        
        self.anim.stop()
        self.anim.start()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        current_size = self.size()
        if current_size != self.last_size and not current_size.isEmpty():
            self.last_size = current_size
            if not self.original_current.isNull():
                self.scaled_current = self._scale_pixmap(self.original_current, current_size)
            if not self.original_next.isNull():
                self.scaled_next = self._scale_pixmap(self.original_next, current_size)

    def _scale_pixmap(self, pixmap, size):
        if pixmap.isNull() or size.isEmpty():
            return QPixmap()
        
        scaled = pixmap.scaled(size, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x = (scaled.width() - size.width()) // 2
        y = (scaled.height() - size.height()) // 2
        return scaled.copy(x, y, size.width(), size.height())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        rect = self.rect()

        painter.fillRect(rect, QColor(BG_COLOR))

        if not self.scaled_current.isNull():
            painter.setOpacity(1.0 - self._fade_value)
            painter.drawPixmap(0, 0, self.scaled_current)

        if self._fade_value > 0.0 and not self.scaled_next.isNull():
            painter.setOpacity(self._fade_value)
            painter.drawPixmap(0, 0, self.scaled_next)

        painter.setOpacity(1.0)
        painter.fillRect(rect, QColor(15, 15, 19, 210))
