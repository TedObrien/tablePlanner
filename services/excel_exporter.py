from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

from models import FloorPlan


class ExcelExporter:
    """Service for exporting floor plan data to Excel."""

    def export(self, floor_plan: FloorPlan, file_path: str) -> None:
        """
        Export the floor plan to an Excel file with two sheets:
        - Guests: All guest data with table/seat assignments
        - Tables: Table definitions with positions
        """
        wb = Workbook()

        # Create Guests sheet (default sheet)
        guests_sheet = wb.active
        guests_sheet.title = "Guests"
        self._write_guests_sheet(guests_sheet, floor_plan)

        # Create Tables sheet
        tables_sheet = wb.create_sheet("Tables")
        self._write_tables_sheet(tables_sheet, floor_plan)

        wb.save(file_path)

    def _write_guests_sheet(self, sheet, floor_plan: FloorPlan) -> None:
        """Write guest data to the sheet."""
        # Headers
        headers = [
            "First Name", "Surname", "RSVP", "Dietary Requirements",
            "Group", "Notes", "Table", "Seat"
        ]

        header_font = Font(bold=True)
        header_fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")

        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill

        # Guest data
        row = 2
        for guest in sorted(floor_plan.guests.values(), key=lambda g: g.full_name):
            sheet.cell(row=row, column=1, value=guest.first_name)
            sheet.cell(row=row, column=2, value=guest.surname)
            sheet.cell(row=row, column=3, value=guest.rsvp_status.value)
            sheet.cell(row=row, column=4, value=guest.dietary_requirements)
            sheet.cell(row=row, column=5, value=guest.group)
            sheet.cell(row=row, column=6, value=guest.notes)

            # Table/seat assignment
            assignment = floor_plan.get_seat_for_guest(guest.id)
            if assignment:
                table, seat = assignment
                sheet.cell(row=row, column=7, value=table.number)
                sheet.cell(row=row, column=8, value=seat.position_index + 1)  # 1-indexed for users

            row += 1

        # Auto-size columns
        self._auto_size_columns(sheet)

    def _write_tables_sheet(self, sheet, floor_plan: FloorPlan) -> None:
        """Write table data to the sheet."""
        # Headers
        headers = ["Table Number", "Capacity", "X Position", "Y Position"]

        header_font = Font(bold=True)
        header_fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")

        for col, header in enumerate(headers, 1):
            cell = sheet.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill

        # Table data
        row = 2
        for table in sorted(floor_plan.tables.values(), key=lambda t: t.number):
            sheet.cell(row=row, column=1, value=table.number)
            sheet.cell(row=row, column=2, value=table.capacity)
            sheet.cell(row=row, column=3, value=round(table.x, 2))
            sheet.cell(row=row, column=4, value=round(table.y, 2))
            row += 1

        # Auto-size columns
        self._auto_size_columns(sheet)

    def _auto_size_columns(self, sheet) -> None:
        """Auto-size columns based on content."""
        for column_cells in sheet.columns:
            max_length = 0
            column = column_cells[0].column_letter

            for cell in column_cells:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass

            adjusted_width = min(max_length + 2, 50)
            sheet.column_dimensions[column].width = adjusted_width
