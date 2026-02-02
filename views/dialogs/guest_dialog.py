from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLineEdit, QComboBox, QTextEdit, QDialogButtonBox, QLabel
)

from models import Guest
from utils.constants import RSVPStatus


class GuestDialog(QDialog):
    """Dialog for editing guest details."""

    def __init__(self, guest: Guest, parent=None):
        super().__init__(parent)
        self.guest = guest
        self.setWindowTitle(f"Edit Guest - {guest.full_name}")
        self.setModal(True)
        self.setMinimumWidth(400)

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Form layout for fields
        form = QFormLayout()

        # First name
        self.first_name_edit = QLineEdit(self.guest.first_name)
        form.addRow("First Name:", self.first_name_edit)

        # Surname
        self.surname_edit = QLineEdit(self.guest.surname)
        form.addRow("Surname:", self.surname_edit)

        # RSVP Status
        self.rsvp_combo = QComboBox()
        self.rsvp_combo.addItem("Confirmed", RSVPStatus.CONFIRMED)
        self.rsvp_combo.addItem("Declined", RSVPStatus.DECLINED)
        self.rsvp_combo.addItem("Pending", RSVPStatus.PENDING)
        self.rsvp_combo.addItem("Unknown", RSVPStatus.UNKNOWN)
        # Set current value
        for i in range(self.rsvp_combo.count()):
            if self.rsvp_combo.itemData(i) == self.guest.rsvp_status:
                self.rsvp_combo.setCurrentIndex(i)
                break
        form.addRow("RSVP Status:", self.rsvp_combo)

        # Dietary requirements
        self.dietary_edit = QLineEdit(self.guest.dietary_requirements)
        form.addRow("Dietary:", self.dietary_edit)

        # Group
        self.group_edit = QLineEdit(self.guest.group)
        form.addRow("Group:", self.group_edit)

        # Notes
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlainText(self.guest.notes)
        self.notes_edit.setMaximumHeight(80)
        form.addRow("Notes:", self.notes_edit)

        layout.addLayout(form)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def get_updated_guest(self) -> Guest:
        """Return the guest with updated values."""
        self.guest.first_name = self.first_name_edit.text().strip()
        self.guest.surname = self.surname_edit.text().strip()
        self.guest.rsvp_status = self.rsvp_combo.currentData()
        self.guest.dietary_requirements = self.dietary_edit.text().strip()
        self.guest.group = self.group_edit.text().strip()
        self.guest.notes = self.notes_edit.toPlainText().strip()
        return self.guest
