from typing import List, Dict, Optional, Any
from openpyxl import load_workbook

from models import Guest, Table, FloorPlan
from utils.constants import parse_rsvp_status


class ExcelImporter:
    """Service for importing guest data from Excel files."""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.workbook = load_workbook(file_path, read_only=True, data_only=True)
        self.sheet = self.workbook.active
        self._columns = None
        self._rows = None

    def get_columns(self) -> List[str]:
        """Get list of column headers from the first row."""
        if self._columns is None:
            self._columns = []
            for cell in self.sheet[1]:
                if cell.value is not None:
                    self._columns.append(str(cell.value))
                else:
                    break
        return self._columns

    def get_preview_rows(self, num_rows: int = 5) -> List[Dict[str, Any]]:
        """Get preview of first few rows for display in import dialog."""
        rows = []
        columns = self.get_columns()

        for row_num, row in enumerate(self.sheet.iter_rows(min_row=2, max_row=num_rows + 1)):
            row_data = {}
            for col_idx, cell in enumerate(row):
                if col_idx < len(columns):
                    row_data[columns[col_idx]] = cell.value
            if any(v is not None for v in row_data.values()):
                rows.append(row_data)

        return rows

    def has_table_data(self) -> bool:
        """Check if this file contains table data (from a previous export)."""
        return "Tables" in self.workbook.sheetnames

    def import_guests(self, mapping: Dict[str, str]) -> List[Guest]:
        """
        Import guests from the spreadsheet using the provided column mapping.

        mapping should contain:
            - 'first_name': column name for first name
            - 'surname': column name for surname
            - 'rsvp' (optional): column name for RSVP status
            - 'dietary' (optional): column name for dietary requirements
            - 'group' (optional): column name for group
            - 'notes' (optional): column name for notes
        """
        guests = []
        columns = self.get_columns()

        # Create column index lookup
        col_indices = {col: idx for idx, col in enumerate(columns)}

        for row in self.sheet.iter_rows(min_row=2):
            row_values = [cell.value for cell in row]

            # Skip empty rows
            if all(v is None or v == '' for v in row_values[:len(columns)]):
                continue

            # Extract values based on mapping
            first_name = self._get_value(row_values, col_indices, mapping.get('first_name'), '')
            surname = self._get_value(row_values, col_indices, mapping.get('surname'), '')

            # Skip if no name
            if not first_name and not surname:
                continue

            rsvp_raw = self._get_value(row_values, col_indices, mapping.get('rsvp'))
            dietary = self._get_value(row_values, col_indices, mapping.get('dietary'), '')
            group = self._get_value(row_values, col_indices, mapping.get('group'), '')
            notes = self._get_value(row_values, col_indices, mapping.get('notes'), '')

            guest = Guest(
                first_name=str(first_name) if first_name else '',
                surname=str(surname) if surname else '',
                rsvp_status=parse_rsvp_status(rsvp_raw),
                dietary_requirements=str(dietary) if dietary else '',
                group=str(group) if group else '',
                notes=str(notes) if notes else '',
            )
            guests.append(guest)

        return guests

    def import_full_project(self, floor_plan: FloorPlan, mapping: Dict[str, str]) -> None:
        """
        Import a full project including tables and assignments.
        Used for re-importing previously exported files.
        """
        # First, import tables
        if "Tables" in self.workbook.sheetnames:
            tables_sheet = self.workbook["Tables"]
            table_lookup = {}  # table_number -> table

            for row in tables_sheet.iter_rows(min_row=2):
                values = [cell.value for cell in row]
                if values[0] is None:
                    continue

                table_number = int(values[0])
                capacity = int(values[1]) if values[1] else 8
                x = float(values[2]) if values[2] else 100.0
                y = float(values[3]) if values[3] else 100.0

                table = Table(
                    number=table_number,
                    capacity=capacity,
                    x=x,
                    y=y,
                )
                floor_plan.add_table(table)
                table_lookup[table_number] = table

        # Then import guests with assignments
        columns = self.get_columns()
        col_indices = {col: idx for idx, col in enumerate(columns)}

        # Find table/seat columns
        table_col = None
        seat_col = None
        for col in columns:
            col_lower = col.lower()
            if 'table' in col_lower and table_col is None:
                table_col = col
            if 'seat' in col_lower and seat_col is None:
                seat_col = col

        for row in self.sheet.iter_rows(min_row=2):
            row_values = [cell.value for cell in row]

            # Skip empty rows
            if all(v is None or v == '' for v in row_values[:len(columns)]):
                continue

            first_name = self._get_value(row_values, col_indices, mapping.get('first_name'), '')
            surname = self._get_value(row_values, col_indices, mapping.get('surname'), '')

            if not first_name and not surname:
                continue

            rsvp_raw = self._get_value(row_values, col_indices, mapping.get('rsvp'))
            dietary = self._get_value(row_values, col_indices, mapping.get('dietary'), '')
            group = self._get_value(row_values, col_indices, mapping.get('group'), '')
            notes = self._get_value(row_values, col_indices, mapping.get('notes'), '')

            guest = Guest(
                first_name=str(first_name) if first_name else '',
                surname=str(surname) if surname else '',
                rsvp_status=parse_rsvp_status(rsvp_raw),
                dietary_requirements=str(dietary) if dietary else '',
                group=str(group) if group else '',
                notes=str(notes) if notes else '',
            )
            floor_plan.add_guest(guest)

            # Handle table/seat assignment
            if table_col and "Tables" in self.workbook.sheetnames:
                table_num = self._get_value(row_values, col_indices, table_col)
                seat_num = self._get_value(row_values, col_indices, seat_col) if seat_col else None

                if table_num is not None and table_num != '':
                    try:
                        table_num = int(table_num)
                        table = table_lookup.get(table_num)
                        if table:
                            # Determine seat index
                            seat_idx = 0
                            if seat_num is not None and seat_num != '':
                                seat_idx = int(seat_num) - 1  # Convert to 0-indexed

                            if 0 <= seat_idx < len(table.seats):
                                seat = table.seats[seat_idx]
                                floor_plan.assign_guest_to_seat(guest.id, seat.id)
                    except (ValueError, TypeError):
                        pass  # Skip invalid table/seat numbers

    def _get_value(self, row: List, col_indices: Dict[str, int],
                   col_name: Optional[str], default=None):
        """Get a value from a row by column name."""
        if col_name is None or col_name not in col_indices:
            return default
        idx = col_indices[col_name]
        if idx < len(row):
            return row[idx] if row[idx] is not None else default
        return default

    def close(self):
        """Close the workbook."""
        self.workbook.close()
