from sqlalchemy import Enum

EventType = Enum("meeting", "event", name="event_type", create_type=True)
AttendanceStatus = Enum(
    "present",
    "late",
    "absent",
    name="attendance_status",
    create_type=True,
)
AdminRole = Enum(
    "SuperAdmin",
    "Manager",
    "employee",
    name="admin_role",
    create_type=True,
)
ReviewStatus = Enum(
    "pending",
    "approved",
    "rejected",
    name="review_status",
    create_type=True,
)
