import uuid
import math
from dataclasses import dataclass, field
from typing import Optional, List

from utils.constants import TABLE_RADIUS, SEAT_RADIUS


@dataclass
class Seat:
    table_id: str
    position_index: int
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    guest_id: Optional[str] = None

    @property
    def is_occupied(self) -> bool:
        return self.guest_id is not None

    def assign_guest(self, guest_id: str) -> None:
        self.guest_id = guest_id

    def clear(self) -> None:
        self.guest_id = None

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'table_id': self.table_id,
            'position_index': self.position_index,
            'guest_id': self.guest_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Seat':
        return cls(
            id=data.get('id', str(uuid.uuid4())),
            table_id=data['table_id'],
            position_index=data['position_index'],
            guest_id=data.get('guest_id'),
        )


@dataclass
class Table:
    number: int
    capacity: int
    x: float = 100.0
    y: float = 100.0
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    seats: List[Seat] = field(default_factory=list)

    def __post_init__(self):
        # Create seats if not already present
        if not self.seats and self.capacity > 0:
            self._create_seats()

    def _create_seats(self) -> None:
        """Create seat objects for this table."""
        self.seats = [
            Seat(table_id=self.id, position_index=i)
            for i in range(self.capacity)
        ]

    def get_seat_position(self, seat_index: int) -> tuple[float, float]:
        """Calculate the x, y position for a seat around the table perimeter."""
        if self.capacity == 0:
            return self.x, self.y

        angle = (2 * math.pi * seat_index) / self.capacity
        # Start from top (negative y in screen coords) and go clockwise
        angle -= math.pi / 2

        seat_distance = TABLE_RADIUS + SEAT_RADIUS + 5
        seat_x = self.x + seat_distance * math.cos(angle)
        seat_y = self.y + seat_distance * math.sin(angle)

        return seat_x, seat_y

    def get_available_seats(self) -> List[Seat]:
        """Return list of unoccupied seats."""
        return [s for s in self.seats if not s.is_occupied]

    def get_assigned_guest_ids(self) -> List[str]:
        """Return list of guest IDs assigned to this table."""
        return [s.guest_id for s in self.seats if s.guest_id is not None]

    def get_seat_by_id(self, seat_id: str) -> Optional[Seat]:
        """Find a seat by its ID."""
        for seat in self.seats:
            if seat.id == seat_id:
                return seat
        return None

    def set_capacity(self, new_capacity: int) -> None:
        """Change the table capacity, preserving existing assignments where possible."""
        if new_capacity == self.capacity:
            return

        # Store current assignments
        assignments = [(s.position_index, s.guest_id) for s in self.seats if s.guest_id]

        # Create new seats
        self.capacity = new_capacity
        self._create_seats()

        # Restore assignments that still fit
        for pos, guest_id in assignments:
            if pos < new_capacity:
                self.seats[pos].guest_id = guest_id

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'number': self.number,
            'capacity': self.capacity,
            'x': self.x,
            'y': self.y,
            'seats': [s.to_dict() for s in self.seats],
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Table':
        table = cls(
            id=data.get('id', str(uuid.uuid4())),
            number=data['number'],
            capacity=data['capacity'],
            x=data.get('x', 100.0),
            y=data.get('y', 100.0),
            seats=[],  # Will be populated below
        )
        # Restore seats from data
        if 'seats' in data:
            table.seats = [Seat.from_dict(s) for s in data['seats']]
        else:
            table._create_seats()
        return table
