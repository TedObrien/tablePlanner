import math
from PySide6.QtWidgets import (
    QGraphicsItem, QGraphicsEllipseItem, QGraphicsTextItem,
    QGraphicsItemGroup, QMenu, QMessageBox
)
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QBrush, QPen, QColor, QFont

from models import FloorPlan, Table
from utils.constants import TABLE_RADIUS, SEAT_RADIUS, RSVP_COLORS, GUEST_MIME_TYPE, RSVPStatus


class SeatGraphicsItem(QGraphicsEllipseItem):
    """Visual representation of a seat around a table."""

    def __init__(self, seat, table, floor_plan: FloorPlan, parent=None):
        self.seat = seat
        self.table = table
        self.floor_plan = floor_plan

        # Calculate position
        x, y = table.get_seat_position(seat.position_index)

        super().__init__(
            -SEAT_RADIUS, -SEAT_RADIUS,
            SEAT_RADIUS * 2, SEAT_RADIUS * 2,
            parent
        )

        self.setPos(x, y)
        self.setAcceptDrops(True)
        self.setAcceptHoverEvents(True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)

        # Label for guest name/initials
        self.label = QGraphicsTextItem(self)
        self.label.setDefaultTextColor(QColor("#fff"))
        font = QFont()
        font.setPointSize(8)
        font.setBold(True)
        self.label.setFont(font)

        self._update_appearance()

        # Connect to model changes
        self.floor_plan.guest_assigned.connect(self._on_assignment_changed)
        self.floor_plan.guest_unassigned.connect(self._on_assignment_changed)

    def _on_assignment_changed(self, guest_id=None, seat_id=None):
        """Update appearance when assignments change."""
        self._update_appearance()

    def _update_appearance(self):
        """Update visual appearance based on seat state."""
        if self.seat.is_occupied:
            guest = self.floor_plan.get_guest(self.seat.guest_id)
            if guest:
                color = RSVP_COLORS.get(guest.rsvp_status, QColor("#9E9E9E"))
                self.setBrush(QBrush(color))

                # Show initials
                initials = self._get_initials(guest.first_name, guest.surname)
                self.label.setPlainText(initials)
                # Center the label
                rect = self.label.boundingRect()
                self.label.setPos(-rect.width() / 2, -rect.height() / 2)
            else:
                self._set_empty_appearance()
        else:
            self._set_empty_appearance()

        self.setPen(QPen(QColor("#666"), 2))

    def _set_empty_appearance(self):
        """Set appearance for empty seat."""
        self.setBrush(QBrush(QColor("#e0e0e0")))
        self.label.setPlainText("")

    def _get_initials(self, first_name: str, surname: str) -> str:
        """Get initials from name."""
        initials = ""
        if first_name:
            initials += first_name[0].upper()
        if surname:
            initials += surname[0].upper()
        return initials or "?"

    def dragEnterEvent(self, event):
        """Accept guest drops."""
        if event.mimeData().hasFormat(GUEST_MIME_TYPE):
            self.setBrush(QBrush(QColor("#81C784")))  # Highlight
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        """Reset appearance when drag leaves."""
        self._update_appearance()

    def dropEvent(self, event):
        """Handle guest dropped on seat."""
        if event.mimeData().hasFormat(GUEST_MIME_TYPE):
            guest_id = event.mimeData().data(GUEST_MIME_TYPE).data().decode('utf-8')
            self.floor_plan.assign_guest_to_seat(guest_id, self.seat.id)
            event.acceptProposedAction()
        else:
            event.ignore()

    def contextMenuEvent(self, event):
        """Show context menu for seat."""
        menu = QMenu()

        if self.seat.is_occupied:
            guest = self.floor_plan.get_guest(self.seat.guest_id)
            if guest:
                menu.addAction(f"Guest: {guest.full_name}").setEnabled(False)
                menu.addSeparator()

                edit_action = menu.addAction("Edit Guest...")
                edit_action.triggered.connect(lambda: self._edit_guest(guest))

                unassign_action = menu.addAction("Unassign Guest")
                unassign_action.triggered.connect(
                    lambda: self.floor_plan.unassign_guest(guest.id)
                )
        else:
            menu.addAction("Empty Seat").setEnabled(False)

        menu.exec(event.screenPos())

    def _edit_guest(self, guest):
        """Open dialog to edit guest details."""
        from .dialogs.guest_dialog import GuestDialog

        dialog = GuestDialog(guest)
        if dialog.exec():
            dialog.get_updated_guest()
            self.floor_plan.guest_updated.emit(guest.id)
            self._update_appearance()

    def hoverEnterEvent(self, event):
        """Show tooltip on hover."""
        if self.seat.is_occupied:
            guest = self.floor_plan.get_guest(self.seat.guest_id)
            if guest:
                tooltip = f"{guest.full_name}\nRSVP: {guest.rsvp_status.value}"
                if guest.dietary_requirements:
                    tooltip += f"\nDietary: {guest.dietary_requirements}"
                if guest.group:
                    tooltip += f"\nGroup: {guest.group}"
                self.setToolTip(tooltip)
        else:
            self.setToolTip("Empty seat - drag a guest here")
        super().hoverEnterEvent(event)


class TableGraphicsItem(QGraphicsEllipseItem):
    """Visual representation of a table with seats."""

    def __init__(self, table: Table, floor_plan: FloorPlan, parent=None):
        super().__init__(
            -TABLE_RADIUS, -TABLE_RADIUS,
            TABLE_RADIUS * 2, TABLE_RADIUS * 2,
            parent
        )

        self.table = table
        self.floor_plan = floor_plan
        self.seat_items = []

        self.setPos(table.x, table.y)
        self.setFlag(QGraphicsItem.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.ItemSendsGeometryChanges, True)
        self.setAcceptHoverEvents(True)

        # Table appearance
        self.setBrush(QBrush(QColor("#8D6E63")))  # Brown
        self.setPen(QPen(QColor("#5D4037"), 3))

        # Table number label
        self.label = QGraphicsTextItem(self)
        self.label.setPlainText(str(table.number))
        self.label.setDefaultTextColor(QColor("#fff"))
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        self.label.setFont(font)
        self._center_label()

        # Create seat items
        self._create_seats()

    def _center_label(self):
        """Center the table number label."""
        rect = self.label.boundingRect()
        self.label.setPos(-rect.width() / 2, -rect.height() / 2)

    def _create_seats(self):
        """Create seat graphics items around the table."""
        for seat in self.table.seats:
            seat_item = SeatGraphicsItem(seat, self.table, self.floor_plan, self)
            # Position relative to table center
            x, y = self.table.get_seat_position(seat.position_index)
            seat_item.setPos(x - self.table.x, y - self.table.y)
            self.seat_items.append(seat_item)

    def itemChange(self, change, value):
        """Handle item changes like position."""
        if change == QGraphicsItem.ItemPositionHasChanged:
            # Update model with new position
            self.floor_plan.move_table(self.table.id, value.x(), value.y())
        return super().itemChange(change, value)

    def contextMenuEvent(self, event):
        """Show context menu for table."""
        menu = QMenu()

        # Table info
        stats = self._get_table_stats()
        menu.addAction(f"Table {self.table.number} ({stats['filled']}/{self.table.capacity})").setEnabled(False)
        menu.addSeparator()

        # Edit capacity
        edit_action = menu.addAction("Edit Capacity...")
        edit_action.triggered.connect(self._edit_capacity)

        # Delete table
        delete_action = menu.addAction("Delete Table")
        delete_action.triggered.connect(self._delete_table)

        menu.exec(event.screenPos())

    def _get_table_stats(self) -> dict:
        """Get statistics for this table."""
        filled = sum(1 for s in self.table.seats if s.is_occupied)
        return {'filled': filled, 'capacity': self.table.capacity}

    def _edit_capacity(self):
        """Open dialog to edit table capacity."""
        from .dialogs.table_dialog import TableDialog

        dialog = TableDialog(None, self.table.capacity)
        if dialog.exec():
            new_capacity = dialog.get_capacity()
            if new_capacity != self.table.capacity:
                self.table.set_capacity(new_capacity)
                # Rebuild seat items
                for item in self.seat_items:
                    self.scene().removeItem(item)
                self.seat_items.clear()
                self._create_seats()
                self.floor_plan.table_updated.emit(self.table.id)

    def _delete_table(self):
        """Delete this table after confirmation."""
        stats = self._get_table_stats()
        if stats['filled'] > 0:
            from PySide6.QtWidgets import QMessageBox
            reply = QMessageBox.question(
                None,
                "Delete Table",
                f"Table {self.table.number} has {stats['filled']} guests assigned.\n"
                "Delete anyway? Guests will be unassigned.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        self.floor_plan.remove_table(self.table.id)
