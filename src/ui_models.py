import os
from PySide6.QtCore import Qt, QAbstractListModel, QModelIndex
from PySide6.QtGui import QIcon, QPixmap

from core import Database, ThumbnailSignals, request_thumbnail_async, scan_directory

class LibraryModel(QAbstractListModel):
    NAME_ROLE = Qt.DisplayRole
    THUMB_ROLE = Qt.DecorationRole
    IS_FOLDER_ROLE = Qt.UserRole + 1
    PATH_ROLE = Qt.UserRole + 2

    def __init__(self, db: Database, parent=None):
        super().__init__(parent)
        self.db = db
        self._entries = []
        self._generation = 0
        self._thumb_signals = ThumbnailSignals()
        self._thumb_signals.ready.connect(self._on_thumb_ready)

    def load(self, folder_path: str):
        self._generation += 1
        my_generation = self._generation
        self.beginResetModel()
        self._entries = []
        folders, videos = scan_directory(folder_path)

        for f in folders:
            self._entries.append({"name": os.path.basename(f), "path": f, "is_folder": True, "thumb": None})
        for v in videos:
            self._entries.append({"name": os.path.basename(v), "path": v, "is_folder": False, "thumb": None})

        self.endResetModel()
        for v in videos:
            request_thumbnail_async(v, self.db, self._thumb_signals)
        self._current_generation_for_callback = my_generation

    def load_search_results(self, folders: list, videos: list):
        self._generation += 1
        my_generation = self._generation
        self.beginResetModel()
        self._entries = []
        for f in folders:
            self._entries.append({"name": os.path.basename(f), "path": f, "is_folder": True, "thumb": None})
        for v in videos:
            self._entries.append({"name": os.path.basename(v), "path": v, "is_folder": False, "thumb": None})
        self.endResetModel()

        for v in videos:
            request_thumbnail_async(v, self.db, self._thumb_signals)
        self._current_generation_for_callback = my_generation

    def _on_thumb_ready(self, video_path: str, thumb_path: str):
        if self._current_generation_for_callback != self._generation:
            return
        for row, entry in enumerate(self._entries):
            if entry["path"] == video_path:
                entry["thumb"] = thumb_path
                idx = self.index(row, 0)
                self.dataChanged.emit(idx, idx, [Qt.DecorationRole])
                break

    def rowCount(self, parent=QModelIndex()):
        return len(self._entries)

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid(): return None
        entry = self._entries[index.row()]
        if role == Qt.DisplayRole: return entry["name"]
        if role == Qt.DecorationRole: return QIcon(QPixmap(entry["thumb"])) if entry["thumb"] else None
        if role == self.IS_FOLDER_ROLE: return entry["is_folder"]
        if role == self.PATH_ROLE: return entry["path"]
        return None

