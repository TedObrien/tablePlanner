import os
import sys
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QMenuBar, QMenu, QStatusBar, QFileDialog, QMessageBox, QSplitter
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence

from models import FloorPlan
from .guest_panel import GuestPanel
from .canvas_view import CanvasView


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Table Planner")
        self.setMinimumSize(1024, 768)

        # Data model
        self.floor_plan = FloorPlan(parent=self)

        # Track current file
        self.current_file = None

        self._setup_ui()
        self._setup_menus()
        self._connect_signals()
        self._update_status()

    def _setup_ui(self):
        """Set up the main UI layout."""
        # Central widget with splitter
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QHBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)

        # Splitter for resizable panels
        splitter = QSplitter(Qt.Horizontal)

        # Left panel - Guest list
        self.guest_panel = GuestPanel(self.floor_plan)
        self.guest_panel.setMinimumWidth(250)
        self.guest_panel.setMaximumWidth(400)
        splitter.addWidget(self.guest_panel)

        # Main area - Canvas
        self.canvas_view = CanvasView(self.floor_plan)
        splitter.addWidget(self.canvas_view)

        # Set splitter sizes (guest panel narrower)
        splitter.setSizes([280, 744])

        layout.addWidget(splitter)

        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

    def _setup_menus(self):
        """Set up the menu bar."""
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")

        import_action = QAction("&Import Guests...", self)
        import_action.setShortcut(QKeySequence("Ctrl+I"))
        import_action.triggered.connect(self._import_guests)
        file_menu.addAction(import_action)

        open_action = QAction("&Open Project...", self)
        open_action.setShortcut(QKeySequence.Open)
        open_action.triggered.connect(self._open_project)
        file_menu.addAction(open_action)

        file_menu.addSeparator()

        # Demo files submenu
        demo_menu = file_menu.addMenu("Load &Demo")

        demo_guests_action = QAction("Demo Guests (no tables)", self)
        demo_guests_action.triggered.connect(self._load_demo_guests)
        demo_menu.addAction(demo_guests_action)

        demo_project_action = QAction("Demo Project (with tables)", self)
        demo_project_action.triggered.connect(self._load_demo_project)
        demo_menu.addAction(demo_project_action)

        file_menu.addSeparator()

        export_action = QAction("&Export...", self)
        export_action.setShortcut(QKeySequence("Ctrl+E"))
        export_action.triggered.connect(self._export_project)
        file_menu.addAction(export_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # Edit menu
        edit_menu = menubar.addMenu("&Edit")

        add_table_action = QAction("&Add Table...", self)
        add_table_action.setShortcut(QKeySequence("Ctrl+T"))
        add_table_action.triggered.connect(self._add_table)
        edit_menu.addAction(add_table_action)

        edit_menu.addSeparator()

        clear_action = QAction("&Clear All", self)
        clear_action.triggered.connect(self._clear_all)
        edit_menu.addAction(clear_action)

    def _connect_signals(self):
        """Connect model signals to UI updates."""
        self.floor_plan.guest_added.connect(self._update_status)
        self.floor_plan.guest_removed.connect(self._update_status)
        self.floor_plan.guest_assigned.connect(self._update_status)
        self.floor_plan.guest_unassigned.connect(self._update_status)
        self.floor_plan.table_added.connect(self._update_status)
        self.floor_plan.table_removed.connect(self._update_status)

    def _update_status(self):
        """Update the status bar with current statistics."""
        stats = self.floor_plan.get_assignment_stats()
        self.status_bar.showMessage(
            f"Guests: {stats['assigned_guests']}/{stats['total_guests']} assigned | "
            f"Tables: {stats['total_tables']} | "
            f"Seats: {stats['available_seats']}/{stats['total_seats']} available"
        )

    def _import_guests(self):
        """Open file dialog to import guests from Excel."""
        from .dialogs.import_dialog import ImportDialog
        from services.excel_importer import ExcelImporter

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Guests",
            "",
            "Excel Files (*.xlsx *.xls);;All Files (*)"
        )

        if not file_path:
            return

        try:
            importer = ExcelImporter(file_path)
            columns = importer.get_columns()

            dialog = ImportDialog(columns, self)
            if dialog.exec():
                mapping = dialog.get_mapping()

                # Check if this is a re-import with table data
                if importer.has_table_data():
                    # Clear existing data and import full project
                    self.floor_plan.clear()
                    importer.import_full_project(self.floor_plan, mapping)
                    self.current_file = file_path
                else:
                    # Just import guests
                    guests = importer.import_guests(mapping)
                    for guest in guests:
                        self.floor_plan.add_guest(guest)

                self._update_status()

        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to import file:\n{str(e)}")

    def _open_project(self):
        """Open a previously exported project file."""
        # Same as import - the import dialog handles re-import
        self._import_guests()

    def _export_project(self):
        """Export the current project to Excel."""
        from services.excel_exporter import ExcelExporter

        if not self.floor_plan.guests and not self.floor_plan.tables:
            QMessageBox.warning(self, "Nothing to Export", "There is no data to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Project",
            "",
            "Excel Files (*.xlsx);;All Files (*)"
        )

        if not file_path:
            return

        if not file_path.endswith('.xlsx'):
            file_path += '.xlsx'

        try:
            exporter = ExcelExporter()
            exporter.export(self.floor_plan, file_path)
            self.current_file = file_path
            QMessageBox.information(self, "Export Complete", f"Project exported to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export:\n{str(e)}")

    def _add_table(self):
        """Open dialog to add a new table."""
        from .dialogs.table_dialog import TableDialog

        dialog = TableDialog(self)
        if dialog.exec():
            capacity = dialog.get_capacity()
            # Place new table in center of visible canvas area
            center = self.canvas_view.mapToScene(
                self.canvas_view.viewport().rect().center()
            )
            self.floor_plan.create_table(capacity, center.x(), center.y())

    def _clear_all(self):
        """Clear all data after confirmation."""
        reply = QMessageBox.question(
            self,
            "Clear All",
            "Are you sure you want to clear all guests and tables?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply == QMessageBox.Yes:
            self.floor_plan.clear()
            self._update_status()

    def _get_app_dir(self) -> str:
        """Get the application directory (handles PyInstaller bundled app)."""
        if getattr(sys, 'frozen', False):
            # Running as PyInstaller bundle
            return sys._MEIPASS
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def _load_demo_guests(self):
        """Load the demo guests file (no tables)."""
        self._load_demo_file("demo_guests.xlsx", "Demo Guests")

    def _load_demo_project(self):
        """Load the demo project file (with tables and assignments)."""
        self._load_demo_file("demo_project.xlsx", "Demo Project")

    def _load_demo_file(self, filename: str, description: str):
        """Load a demo file."""
        from .dialogs.import_dialog import ImportDialog
        from services.excel_importer import ExcelImporter

        file_path = os.path.join(self._get_app_dir(), filename)

        if not os.path.exists(file_path):
            QMessageBox.warning(
                self,
                "Demo Not Found",
                f"Could not find {filename} in the application directory."
            )
            return

        # Confirm if there's existing data
        if self.floor_plan.guests or self.floor_plan.tables:
            reply = QMessageBox.question(
                self,
                f"Load {description}",
                "This will replace all current data. Continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                return

        try:
            self.floor_plan.clear()

            importer = ExcelImporter(file_path)
            columns = importer.get_columns()

            # Auto-detect mapping for demo files
            mapping = {
                'first_name': None,
                'surname': None,
                'rsvp': None,
                'dietary': None,
                'group': None,
                'notes': None,
            }

            for col in columns:
                col_lower = col.lower()
                if 'first' in col_lower:
                    mapping['first_name'] = col
                elif 'surname' in col_lower or 'last' in col_lower:
                    mapping['surname'] = col
                elif 'rsvp' in col_lower or 'attending' in col_lower:
                    mapping['rsvp'] = col
                elif 'diet' in col_lower:
                    mapping['dietary'] = col
                elif 'group' in col_lower:
                    mapping['group'] = col
                elif 'note' in col_lower:
                    mapping['notes'] = col

            if importer.has_table_data():
                importer.import_full_project(self.floor_plan, mapping)
            else:
                guests = importer.import_guests(mapping)
                for guest in guests:
                    self.floor_plan.add_guest(guest)

            self._update_status()
            self.guest_panel._refresh_list()

            QMessageBox.information(
                self,
                f"{description} Loaded",
                f"Successfully loaded {description}.\n\n"
                f"Guests: {len(self.floor_plan.guests)}\n"
                f"Tables: {len(self.floor_plan.tables)}"
            )

        except Exception as e:
            QMessageBox.critical(self, "Load Error", f"Failed to load demo:\n{str(e)}")
