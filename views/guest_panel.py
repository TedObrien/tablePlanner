from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QComboBox,
    QListWidget, QListWidgetItem, QLabel, QAbstractItemView, QMenu
)
from PySide6.QtCore import Qt, QMimeData
from PySide6.QtGui import QDrag, QColor, QBrush, QPixmap

from models import FloorPlan, Guest
from utils.constants import RSVPStatus, RSVP_COLORS, GUEST_MIME_TYPE


class DraggableGuestList(QListWidget):
    """Custom list widget that properly initiates drag with guest data."""

    def startDrag(self, supportedActions):
        item = self.currentItem()
        if not item:
            return

        guest_id = item.data(Qt.UserRole)
        if not guest_id:
            return

        drag = QDrag(self)
        mime_data = QMimeData()
        mime_data.setData(GUEST_MIME_TYPE, guest_id.encode('utf-8'))
        drag.setMimeData(mime_data)

        # Create a simple drag pixmap
        pixmap = QPixmap(150, 20)
        pixmap.fill(QColor("#e0e0e0"))
        drag.setPixmap(pixmap)
        drag.setHotSpot(pixmap.rect().center())

        drag.exec(Qt.MoveAction)


class GuestPanel(QWidget):
    """Left panel showing guest list with search, filter, and drag support."""

    def __init__(self, floor_plan: FloorPlan, parent=None):
        super().__init__(parent)
        self.floor_plan = floor_plan
        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # Header
        header = QLabel("Guests")
        header.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(header)

        # Search box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search guests...")
        self.search_box.setClearButtonEnabled(True)
        layout.addWidget(self.search_box)

        # Filter row
        filter_layout = QHBoxLayout()

        filter_label = QLabel("Filter:")
        filter_layout.addWidget(filter_label)

        self.filter_combo = QComboBox()
        self.filter_combo.addItem("All", None)
        self.filter_combo.addItem("Unassigned", "unassigned")
        self.filter_combo.addItem("Assigned", "assigned")
        self.filter_combo.addItem("Confirmed", RSVPStatus.CONFIRMED)
        self.filter_combo.addItem("Declined", RSVPStatus.DECLINED)
        self.filter_combo.addItem("Pending", RSVPStatus.PENDING)
        self.filter_combo.addItem("Unknown", RSVPStatus.UNKNOWN)
        filter_layout.addWidget(self.filter_combo)

        filter_layout.addStretch()
        layout.addLayout(filter_layout)

        # Guest list
        self.guest_list = DraggableGuestList()
        self.guest_list.setDragEnabled(True)
        self.guest_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.guest_list.setDragDropMode(QAbstractItemView.DragOnly)
        self.guest_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.guest_list.customContextMenuRequested.connect(self._show_context_menu)
        self.guest_list.itemDoubleClicked.connect(self._edit_guest)
        layout.addWidget(self.guest_list)

        # Unassigned count
        self.count_label = QLabel("Unassigned: 0")
        self.count_label.setStyleSheet("color: #666;")
        layout.addWidget(self.count_label)

    def _connect_signals(self):
        # Model signals
        self.floor_plan.guest_added.connect(self._refresh_list)
        self.floor_plan.guest_removed.connect(self._refresh_list)
        self.floor_plan.guest_assigned.connect(self._refresh_list)
        self.floor_plan.guest_unassigned.connect(self._refresh_list)

        # UI signals
        self.search_box.textChanged.connect(self._refresh_list)
        self.filter_combo.currentIndexChanged.connect(self._refresh_list)

    def _refresh_list(self):
        """Refresh the guest list based on current search/filter."""
        self.guest_list.clear()

        search_text = self.search_box.text().lower()
        filter_value = self.filter_combo.currentData()

        unassigned_count = 0

        for guest in self.floor_plan.get_all_guests():
            # Apply search filter
            if search_text and search_text not in guest.full_name.lower():
                continue

            # Apply status/assignment filter
            if filter_value == "unassigned" and guest.is_assigned:
                continue
            if filter_value == "assigned" and not guest.is_assigned:
                continue
            if isinstance(filter_value, RSVPStatus) and guest.rsvp_status != filter_value:
                continue

            # Create list item
            item = QListWidgetItem(guest.full_name)
            item.setData(Qt.UserRole, guest.id)

            # Set color based on RSVP status
            color = RSVP_COLORS.get(guest.rsvp_status, QColor("#9E9E9E"))
            item.setForeground(QBrush(color))

            # Indicate if assigned
            if guest.is_assigned:
                item.setText(f"{guest.full_name} [T{self._get_table_number(guest)}]")

            self.guest_list.addItem(item)

            if not guest.is_assigned:
                unassigned_count += 1

        # Update count
        total_unassigned = len(self.floor_plan.get_unassigned_guests())
        self.count_label.setText(f"Unassigned: {total_unassigned}")

    def _get_table_number(self, guest: Guest) -> int:
        """Get the table number for an assigned guest."""
        result = self.floor_plan.get_seat_for_guest(guest.id)
        if result:
            table, seat = result
            return table.number
        return 0

    def _show_context_menu(self, position):
        """Show context menu for guest list."""
        item = self.guest_list.itemAt(position)
        if not item:
            return

        guest_id = item.data(Qt.UserRole)
        guest = self.floor_plan.get_guest(guest_id)
        if not guest:
            return

        menu = QMenu(self)

        # Edit action
        edit_action = menu.addAction("Edit Guest...")
        edit_action.triggered.connect(lambda: self._edit_guest(item))

        menu.addSeparator()

        # Quick RSVP change submenu
        rsvp_menu = menu.addMenu("Set RSVP")
        for status in RSVPStatus:
            action = rsvp_menu.addAction(status.value.capitalize())
            action.setCheckable(True)
            action.setChecked(guest.rsvp_status == status)
            action.triggered.connect(
                lambda checked, s=status, g=guest: self._set_rsvp(g, s)
            )

        # Unassign if assigned
        if guest.is_assigned:
            menu.addSeparator()
            unassign_action = menu.addAction("Unassign from Table")
            unassign_action.triggered.connect(
                lambda: self.floor_plan.unassign_guest(guest_id)
            )

        menu.exec(self.guest_list.mapToGlobal(position))

    def _edit_guest(self, item):
        """Open dialog to edit guest details."""
        from .dialogs.guest_dialog import GuestDialog

        guest_id = item.data(Qt.UserRole)
        guest = self.floor_plan.get_guest(guest_id)
        if not guest:
            return

        dialog = GuestDialog(guest, self)
        if dialog.exec():
            dialog.get_updated_guest()
            self.floor_plan.guest_updated.emit(guest_id)
            self._refresh_list()

    def _set_rsvp(self, guest: Guest, status: RSVPStatus):
        """Quickly set a guest's RSVP status."""
        guest.rsvp_status = status
        self.floor_plan.guest_updated.emit(guest.id)
        self._refresh_list()

