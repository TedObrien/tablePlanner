from typing import List, Dict, Optional
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QDialogButtonBox, QGroupBox,
    QFormLayout, QTableWidget, QTableWidgetItem, QHeaderView
)
from PySide6.QtCore import Qt


class ImportDialog(QDialog):
    """Dialog for mapping Excel columns to guest fields."""

    def __init__(self, columns: List[str], parent=None):
        super().__init__(parent)
        self.columns = columns
        self.setWindowTitle("Import Guests")
        self.setModal(True)
        self.setMinimumWidth(500)

        self._setup_ui()
        self._auto_detect_columns()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Instructions
        instructions = QLabel(
            "Map the columns from your spreadsheet to guest fields.\n"
            "First Name and Surname are required."
        )
        instructions.setWordWrap(True)
        layout.addWidget(instructions)

        # Column mapping
        mapping_group = QGroupBox("Column Mapping")
        mapping_layout = QFormLayout(mapping_group)

        # Create combo boxes for each field
        self.combos = {}

        # Add "None" option to all optional fields
        combo_items_required = ["(Select column)"] + self.columns
        combo_items_optional = ["(None)"] + self.columns

        # First Name (required)
        self.combos['first_name'] = QComboBox()
        self.combos['first_name'].addItems(combo_items_required)
        mapping_layout.addRow("First Name*:", self.combos['first_name'])

        # Surname (required)
        self.combos['surname'] = QComboBox()
        self.combos['surname'].addItems(combo_items_required)
        mapping_layout.addRow("Surname*:", self.combos['surname'])

        # RSVP (optional)
        self.combos['rsvp'] = QComboBox()
        self.combos['rsvp'].addItems(combo_items_optional)
        mapping_layout.addRow("RSVP Status:", self.combos['rsvp'])

        # Dietary (optional)
        self.combos['dietary'] = QComboBox()
        self.combos['dietary'].addItems(combo_items_optional)
        mapping_layout.addRow("Dietary Requirements:", self.combos['dietary'])

        # Group (optional)
        self.combos['group'] = QComboBox()
        self.combos['group'].addItems(combo_items_optional)
        mapping_layout.addRow("Group:", self.combos['group'])

        # Notes (optional)
        self.combos['notes'] = QComboBox()
        self.combos['notes'].addItems(combo_items_optional)
        mapping_layout.addRow("Notes:", self.combos['notes'])

        layout.addWidget(mapping_group)

        # Preview of columns found
        preview_group = QGroupBox("Columns Found")
        preview_layout = QVBoxLayout(preview_group)

        columns_label = QLabel(", ".join(self.columns))
        columns_label.setWordWrap(True)
        columns_label.setStyleSheet("color: #666;")
        preview_layout.addWidget(columns_label)

        layout.addWidget(preview_group)

        # Buttons
        button_box = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self._validate_and_accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

    def _auto_detect_columns(self):
        """Try to automatically detect column mappings."""
        for col in self.columns:
            col_lower = col.lower()

            # First name detection
            if any(x in col_lower for x in ['first', 'given', 'forename']):
                idx = self.combos['first_name'].findText(col)
                if idx >= 0:
                    self.combos['first_name'].setCurrentIndex(idx)

            # Surname detection
            if any(x in col_lower for x in ['surname', 'last', 'family']):
                idx = self.combos['surname'].findText(col)
                if idx >= 0:
                    self.combos['surname'].setCurrentIndex(idx)

            # RSVP detection
            if any(x in col_lower for x in ['rsvp', 'attending', 'confirmed', 'response', 'status']):
                idx = self.combos['rsvp'].findText(col)
                if idx >= 0:
                    self.combos['rsvp'].setCurrentIndex(idx)

            # Dietary detection
            if any(x in col_lower for x in ['diet', 'food', 'allerg', 'meal']):
                idx = self.combos['dietary'].findText(col)
                if idx >= 0:
                    self.combos['dietary'].setCurrentIndex(idx)

            # Group detection
            if any(x in col_lower for x in ['group', 'party', 'family', 'team']):
                idx = self.combos['group'].findText(col)
                if idx >= 0:
                    self.combos['group'].setCurrentIndex(idx)

            # Notes detection
            if any(x in col_lower for x in ['note', 'comment', 'remark', 'info']):
                idx = self.combos['notes'].findText(col)
                if idx >= 0:
                    self.combos['notes'].setCurrentIndex(idx)

    def _validate_and_accept(self):
        """Validate mapping before accepting."""
        first_name = self.combos['first_name'].currentText()
        surname = self.combos['surname'].currentText()

        # At least one name field must be mapped
        if first_name == "(Select column)" and surname == "(Select column)":
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(
                self,
                "Missing Required Fields",
                "Please map at least First Name or Surname column."
            )
            return

        self.accept()

    def get_mapping(self) -> Dict[str, Optional[str]]:
        """Get the column mapping as a dictionary."""
        mapping = {}

        for field, combo in self.combos.items():
            value = combo.currentText()
            if value in ("(Select column)", "(None)"):
                mapping[field] = None
            else:
                mapping[field] = value

        return mapping
