from PySide6.QtWidgets import (
    QGraphicsView, QGraphicsScene, QMenu
)
from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QBrush, QColor, QPainter

from models import FloorPlan
from utils.constants import GUEST_MIME_TYPE
from .table_graphics import TableGraphicsItem, SeatGraphicsItem


class CanvasView(QGraphicsView):
    """Main canvas for displaying and interacting with the floor plan."""

    def __init__(self, floor_plan: FloorPlan, parent=None):
        super().__init__(parent)
        self.floor_plan = floor_plan

        self._setup_scene()
        self._setup_view()
        self._connect_signals()

    def _setup_scene(self):
        """Set up the graphics scene."""
        self.scene = QGraphicsScene(self)
        self.scene.setSceneRect(-2000, -2000, 4000, 4000)
        self.setScene(self.scene)

        # Set background
        self.scene.setBackgroundBrush(QBrush(QColor("#f5f5f5")))

    def _setup_view(self):
        """Configure view settings."""
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        # Use NoDrag to allow drops on items; pan with middle mouse button
        self.setDragMode(QGraphicsView.NoDrag)
        self.setAcceptDrops(True)

        # Enable zoom with wheel
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)

        # Track panning state
        self._panning = False
        self._pan_start = None

        # Track hovered seat during drag
        self._hovered_seat = None

    def _connect_signals(self):
        """Connect model signals."""
        self.floor_plan.table_added.connect(self._on_table_added)
        self.floor_plan.table_removed.connect(self._on_table_removed)

    def _on_table_added(self, table_id: str):
        """Handle table added to model."""
        table = self.floor_plan.get_table(table_id)
        if table:
            table_item = TableGraphicsItem(table, self.floor_plan)
            self.scene.addItem(table_item)

    def _on_table_removed(self, table_id: str):
        """Handle table removed from model."""
        # Find and remove the table graphics item
        for item in self.scene.items():
            if isinstance(item, TableGraphicsItem) and item.table.id == table_id:
                self.scene.removeItem(item)
                break

    def wheelEvent(self, event):
        """Handle zoom with mouse wheel."""
        factor = 1.15
        if event.angleDelta().y() < 0:
            factor = 1.0 / factor

        self.scale(factor, factor)

    def mousePressEvent(self, event):
        """Handle mouse press for panning with middle button."""
        if event.button() == Qt.MiddleButton:
            self._panning = True
            self._pan_start = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        """Handle mouse move for panning."""
        if self._panning and self._pan_start:
            delta = event.pos() - self._pan_start
            self._pan_start = event.pos()
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        """Handle mouse release to end panning."""
        if event.button() == Qt.MiddleButton:
            self._panning = False
            self.setCursor(Qt.ArrowCursor)
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        """Show context menu on right-click."""
        # Check if clicking on empty space (not on a table)
        item = self.itemAt(event.pos())
        if item is None:
            menu = QMenu(self)

            add_action = menu.addAction("Add Table Here")
            add_action.triggered.connect(
                lambda: self._add_table_at(self.mapToScene(event.pos()))
            )

            menu.exec(event.globalPos())
        else:
            # Let the item handle its own context menu
            super().contextMenuEvent(event)

    def _add_table_at(self, pos: QPointF):
        """Add a new table at the specified scene position."""
        from .dialogs.table_dialog import TableDialog

        dialog = TableDialog(self)
        if dialog.exec():
            capacity = dialog.get_capacity()
            self.floor_plan.create_table(capacity, pos.x(), pos.y())

    def dragEnterEvent(self, event):
        """Accept drag if it contains guest data."""
        if event.mimeData().hasFormat(GUEST_MIME_TYPE):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        """Handle drag move with visual feedback on seats."""
        if event.mimeData().hasFormat(GUEST_MIME_TYPE):
            # Find seat at current position
            scene_pos = self.mapToScene(event.position().toPoint())
            items = self.scene.items(scene_pos)

            new_hovered = None
            for item in items:
                if isinstance(item, SeatGraphicsItem):
                    new_hovered = item
                    break

            # Update highlighting
            if self._hovered_seat != new_hovered:
                if self._hovered_seat:
                    self._hovered_seat._update_appearance()
                if new_hovered:
                    new_hovered.setBrush(QBrush(QColor("#81C784")))  # Green highlight
                self._hovered_seat = new_hovered

            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dragLeaveEvent(self, event):
        """Clear highlighting when drag leaves."""
        if self._hovered_seat:
            self._hovered_seat._update_appearance()
            self._hovered_seat = None
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        """Handle drop - assign guest to seat or unassign if on empty canvas."""
        if event.mimeData().hasFormat(GUEST_MIME_TYPE):
            guest_id = event.mimeData().data(GUEST_MIME_TYPE).data().decode('utf-8')

            # Clear hover highlight
            if self._hovered_seat:
                self._hovered_seat._update_appearance()
                self._hovered_seat = None

            # Find items at drop position
            scene_pos = self.mapToScene(event.position().toPoint())
            items = self.scene.items(scene_pos)

            # Look for a seat item
            seat_item = None
            for item in items:
                if isinstance(item, SeatGraphicsItem):
                    seat_item = item
                    break

            if seat_item:
                # Drop on a seat - assign guest
                self.floor_plan.assign_guest_to_seat(guest_id, seat_item.seat.id)
                event.acceptProposedAction()
            else:
                # Dropped on empty canvas or table - unassign guest
                self.floor_plan.unassign_guest(guest_id)
                event.acceptProposedAction()
        else:
            super().dropEvent(event)
