from enum import Enum
from PySide6.QtGui import QColor


class RSVPStatus(Enum):
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    PENDING = "pending"
    UNKNOWN = "unknown"


RSVP_COLORS = {
    RSVPStatus.CONFIRMED: QColor("#4CAF50"),  # Green
    RSVPStatus.DECLINED: QColor("#F44336"),   # Red
    RSVPStatus.PENDING: QColor("#FFC107"),    # Yellow/Amber
    RSVPStatus.UNKNOWN: QColor("#9E9E9E"),    # Grey
}

# MIME type for drag and drop
GUEST_MIME_TYPE = "application/x-table-planner-guest"

# Default table settings
DEFAULT_TABLE_CAPACITY = 8
TABLE_RADIUS = 60
SEAT_RADIUS = 20


def parse_rsvp_status(value: str) -> RSVPStatus:
    """Parse various RSVP formats into RSVPStatus enum."""
    if value is None:
        return RSVPStatus.UNKNOWN

    normalized = str(value).strip().lower()

    # Check for confirmed
    if normalized in ('y', 'yes', '1', 'true', 'confirmed', 'attending', 'accepted'):
        return RSVPStatus.CONFIRMED

    # Check for declined
    if normalized in ('n', 'no', '0', 'false', 'declined', 'not attending', 'rejected'):
        return RSVPStatus.DECLINED

    # Check for pending
    if normalized in ('pending', 'maybe', 'tentative', 'unsure', '?'):
        return RSVPStatus.PENDING

    return RSVPStatus.UNKNOWN
