"""
Import models so SQLAlchemy Base metadata registers tables at runtime.
Keep this list minimal and expand when testing other modules.
"""

# Core models needed for event + attendance tests
import shared.database.models.devices  # FK from recognition_log
import shared.database.models.employees  # FK from attendance_records, recognition_log
import shared.database.models.events  # FK from attendance_records
import shared.database.models.recognition_log  # FK target for attendance_records
import shared.database.models.attendance_records  # attendance_records table
