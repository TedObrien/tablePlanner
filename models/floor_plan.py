from typing import Dict, List, Optional, Tuple
from PySide6.QtCore import QObject, Signal

from .guest import Guest
from .table import Table, Seat


class FloorPlan(QObject):
    """Central data model containing all tables, guests, and assignments."""

    # Signals for UI updates
    guest_added = Signal(str)  # guest_id
    guest_removed = Signal(str)  # guest_id
    guest_updated = Signal(str)  # guest_id
    guest_assigned = Signal(str, str)  # guest_id, seat_id
    guest_unassigned = Signal(str)  # guest_id

    table_added = Signal(str)  # table_id
    table_removed = Signal(str)  # table_id
    table_updated = Signal(str)  # table_id
    table_moved = Signal(str)  # table_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self.guests: Dict[str, Guest] = {}
        self.tables: Dict[str, Table] = {}
        self._next_table_number = 1

    # Guest operations
    def add_guest(self, guest: Guest) -> None:
        """Add a guest to the floor plan."""
        self.guests[guest.id] = guest
        self.guest_added.emit(guest.id)

    def remove_guest(self, guest_id: str) -> Optional[Guest]:
        """Remove a guest from the floor plan."""
        guest = self.guests.pop(guest_id, None)
        if guest:
            # Unassign from any seat
            if guest.assigned_seat_id:
                self._clear_seat(guest.assigned_seat_id)
            self.guest_removed.emit(guest_id)
        return guest

    def get_guest(self, guest_id: str) -> Optional[Guest]:
        """Get a guest by ID."""
        return self.guests.get(guest_id)

    def get_all_guests(self) -> List[Guest]:
        """Get all guests."""
        return list(self.guests.values())

    def get_unassigned_guests(self) -> List[Guest]:
        """Get all guests not assigned to any seat."""
        return [g for g in self.guests.values() if not g.is_assigned]

    def clear_guests(self) -> None:
        """Remove all guests."""
        guest_ids = list(self.guests.keys())
        for guest_id in guest_ids:
            self.remove_guest(guest_id)

    # Table operations
    def add_table(self, table: Table) -> None:
        """Add a table to the floor plan."""
        self.tables[table.id] = table
        if table.number >= self._next_table_number:
            self._next_table_number = table.number + 1
        self.table_added.emit(table.id)

    def create_table(self, capacity: int, x: float = 100.0, y: float = 100.0) -> Table:
        """Create and add a new table."""
        table = Table(
            number=self._next_table_number,
            capacity=capacity,
            x=x,
            y=y,
        )
        self.add_table(table)
        return table

    def remove_table(self, table_id: str) -> Optional[Table]:
        """Remove a table and unassign all its guests."""
        table = self.tables.pop(table_id, None)
        if table:
            # Unassign all guests from this table
            for seat in table.seats:
                if seat.guest_id:
                    guest = self.guests.get(seat.guest_id)
                    if guest:
                        guest.assigned_seat_id = None
                        self.guest_unassigned.emit(guest.id)
            self.table_removed.emit(table_id)
        return table

    def get_table(self, table_id: str) -> Optional[Table]:
        """Get a table by ID."""
        return self.tables.get(table_id)

    def get_table_by_number(self, number: int) -> Optional[Table]:
        """Get a table by its number."""
        for table in self.tables.values():
            if table.number == number:
                return table
        return None

    def get_all_tables(self) -> List[Table]:
        """Get all tables sorted by number."""
        return sorted(self.tables.values(), key=lambda t: t.number)

    def move_table(self, table_id: str, x: float, y: float) -> None:
        """Move a table to a new position."""
        table = self.tables.get(table_id)
        if table:
            table.x = x
            table.y = y
            self.table_moved.emit(table_id)

    def clear_tables(self) -> None:
        """Remove all tables."""
        table_ids = list(self.tables.keys())
        for table_id in table_ids:
            self.remove_table(table_id)
        self._next_table_number = 1

    # Assignment operations
    def assign_guest_to_seat(self, guest_id: str, seat_id: str) -> bool:
        """Assign a guest to a specific seat."""
        guest = self.guests.get(guest_id)
        if not guest:
            return False

        # Find the seat
        seat = self._find_seat(seat_id)
        if not seat:
            return False

        # If seat is occupied by another guest, unassign them first
        if seat.guest_id and seat.guest_id != guest_id:
            self.unassign_guest(seat.guest_id)

        # If guest is already assigned elsewhere, unassign first
        if guest.assigned_seat_id and guest.assigned_seat_id != seat_id:
            self._clear_seat(guest.assigned_seat_id)

        # Make the assignment
        seat.guest_id = guest_id
        guest.assigned_seat_id = seat_id

        self.guest_assigned.emit(guest_id, seat_id)
        return True

    def unassign_guest(self, guest_id: str) -> bool:
        """Unassign a guest from their seat."""
        guest = self.guests.get(guest_id)
        if not guest or not guest.assigned_seat_id:
            return False

        self._clear_seat(guest.assigned_seat_id)
        guest.assigned_seat_id = None

        self.guest_unassigned.emit(guest_id)
        return True

    def _find_seat(self, seat_id: str) -> Optional[Seat]:
        """Find a seat by ID across all tables."""
        for table in self.tables.values():
            seat = table.get_seat_by_id(seat_id)
            if seat:
                return seat
        return None

    def _clear_seat(self, seat_id: str) -> None:
        """Clear a seat without updating the guest."""
        seat = self._find_seat(seat_id)
        if seat:
            seat.guest_id = None

    def get_seat_for_guest(self, guest_id: str) -> Optional[Tuple[Table, Seat]]:
        """Find the table and seat for a guest."""
        guest = self.guests.get(guest_id)
        if not guest or not guest.assigned_seat_id:
            return None

        for table in self.tables.values():
            seat = table.get_seat_by_id(guest.assigned_seat_id)
            if seat:
                return table, seat
        return None

    # Statistics
    def get_assignment_stats(self) -> dict:
        """Get statistics about guest assignments."""
        total_guests = len(self.guests)
        assigned_guests = sum(1 for g in self.guests.values() if g.is_assigned)
        total_seats = sum(table.capacity for table in self.tables.values())

        return {
            'total_guests': total_guests,
            'assigned_guests': assigned_guests,
            'unassigned_guests': total_guests - assigned_guests,
            'total_tables': len(self.tables),
            'total_seats': total_seats,
            'available_seats': total_seats - assigned_guests,
        }

    # Serialization
    def to_dict(self) -> dict:
        """Serialize the floor plan to a dictionary."""
        return {
            'guests': [g.to_dict() for g in self.guests.values()],
            'tables': [t.to_dict() for t in self.tables.values()],
            'next_table_number': self._next_table_number,
        }

    @classmethod
    def from_dict(cls, data: dict, parent=None) -> 'FloorPlan':
        """Deserialize a floor plan from a dictionary."""
        floor_plan = cls(parent=parent)

        # Load tables first (they have seats)
        for table_data in data.get('tables', []):
            table = Table.from_dict(table_data)
            floor_plan.tables[table.id] = table

        floor_plan._next_table_number = data.get('next_table_number', 1)

        # Load guests
        for guest_data in data.get('guests', []):
            guest = Guest.from_dict(guest_data)
            floor_plan.guests[guest.id] = guest

        return floor_plan

    def clear(self) -> None:
        """Clear all data."""
        self.clear_guests()
        self.clear_tables()
