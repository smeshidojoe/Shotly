"""
История правок оверлея: отмена и повтор.

Хранит не команды, а снимки состояния — список фигур, геометрию вставленной
картинки И рамку выделения. Фигуры неизменяемы после создания (кроме картинки,
которую двигают и растягивают), а рамку передвигают и тянут целиком, поэтому
снимок стоит копейки: список ссылок плюс два прямоугольника.

Такой подход честно отменяет и то, что командой не назовёшь, — перетаскивание
картинки, смену её размера, очистку всего кадра, перенос и растягивание рамки.
"""

from PySide6.QtCore import QRect, QRectF

# Глубже уже никто не отменяет, а память списки едят.
_LIMIT = 60


def _shapes_snapshot(shapes):
    """Состояние фигур, к которому можно вернуться."""
    return [(shape, QRectF(shape.rect) if shape.kind == "image" else None)
            for shape in shapes]


def _shapes_restore(shapes, snap):
    """Возвращает список фигур к снимку, на месте (список тот же объект)."""
    shapes[:] = [shape for shape, _rect in snap]
    for shape, rect in snap:
        if rect is not None:
            shape.rect = QRectF(rect)


class History:
    """Снимки всего состояния оверлея: фигур И рамки выделения.

    Рамка приходит через провайдер — функцию, возвращающую
    (прямоугольник, «есть ли выделение»). Так push() захватывает её сам, без
    вызова лишнего аргумента, а рамка и фигуры оказываются в одном снимке:
    Ctrl+Z отменяет то, что меняли последним, — фигуру или рамку.
    """

    def __init__(self, selection_provider=None):
        self._selection = selection_provider    # () -> (QRect, bool) или None
        self._undo = []
        self._redo = []

    def _current_selection(self):
        """Рамка прямо сейчас. Без провайдера — пустая, как и было."""
        if self._selection is None:
            return QRect(), False
        rect, has = self._selection()
        return QRect(rect), bool(has)

    def clear(self):
        self._undo.clear()
        self._redo.clear()

    def push(self, shapes):
        """Запомнить состояние ДО изменения. Новое действие обрывает ветку
        повтора — вернуться к отменённому уже нельзя, как везде."""
        self._undo.append((_shapes_snapshot(shapes), self._current_selection()))
        if len(self._undo) > _LIMIT:
            del self._undo[0]
        self._redo.clear()

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def undo(self, shapes):
        """Отменить последнюю правку. Возвращает (рамка, «есть ли выделение»)
        для восстановления или None, если отменять нечего."""
        if not self._undo:
            return None
        self._redo.append((_shapes_snapshot(shapes), self._current_selection()))
        snap, (rect, has) = self._undo.pop()
        _shapes_restore(shapes, snap)
        return rect, has

    def redo(self, shapes):
        """Повторить отменённое — то же, что undo, только в другую сторону."""
        if not self._redo:
            return None
        self._undo.append((_shapes_snapshot(shapes), self._current_selection()))
        snap, (rect, has) = self._redo.pop()
        _shapes_restore(shapes, snap)
        return rect, has
