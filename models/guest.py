import uuid
from dataclasses import dataclass, field
from typing import Optional

from utils.constants import RSVPStatus


@dataclass
class Guest:
    first_name: str
    surname: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    rsvp_status: RSVPStatus = RSVPStatus.UNKNOWN
    dietary_requirements: str = ""
    group: str = ""
    notes: str = ""
    assigned_seat_id: Optional[str] = None

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.surname}".strip()

    @property
    def is_assigned(self) -> bool:
        return self.assigned_seat_id is not None

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'first_name': self.first_name,
            'surname': self.surname,
            'rsvp_status': self.rsvp_status.value,
            'dietary_requirements': self.dietary_requirements,
            'group': self.group,
            'notes': self.notes,
            'assigned_seat_id': self.assigned_seat_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Guest':
        return cls(
            id=data.get('id', str(uuid.uuid4())),
            first_name=data.get('first_name', ''),
            surname=data.get('surname', ''),
            rsvp_status=RSVPStatus(data.get('rsvp_status', 'unknown')),
            dietary_requirements=data.get('dietary_requirements', ''),
            group=data.get('group', ''),
            notes=data.get('notes', ''),
            assigned_seat_id=data.get('assigned_seat_id'),
        )
