from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QSpinBox, QPushButton, QDialogButtonBox
)

from utils.constants import DEFAULT_TABLE_CAPACITY


class TableDialog(QDialog):
    """Dialog for creating or editing a table."""

    def __init__(self, parent=None, initial_capacity=None):
        super().__init__(parent)
        self.setWindowTitle("Table Settings")
        self.setModal(True)

        self._setup_ui(initial_capacity or DEFAULT_TABLE_CAPACITY)

    def _setup_ui(self, initial_capacity: int):
        layout = QVBoxLayout(self)

        # Capacity input
        capacity_layout = QHBoxLayout()
        capacity_label = QLabel("Number of seats:")
        capacity_layout.addWidget(capacity_label)

        self.capacity_spin = QSpinBox()
        self.capacity_spin.setMinimum(2)
        self.capacity_spin.setMaximum(20)
        self.capacity_spin.setValue(initial_capacity)
        capacity_layout.addWidget(self.capacity_spin)

        capacity_layout.addStretch()
        layout.addLayout(capacity_layout)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def get_capacity(self) -> int:
        return self.capacity_spin.value()
