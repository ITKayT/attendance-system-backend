"""Service layer cho module meetings — business logic chính."""

from datetime import datetime, timezone

from collections import Counter
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import User
from infrastructure.email_sender import send_bulk_email
from modules.meetings import repository
from modules.meetings.enums import (
    ABSENCE_REQUEST_MIN_NOTICE,
    CHECKOUT_ALLOWED_STATUSES,
    MeetingStatus,
    ParticipantStatus,
)
from modules.meetings.helpers import (
    as_aware_utc,
    build_checkin_message,
    build_meeting_detail_response,
    build_meeting_invitation_email,
    count_participant_statuses,
    derive_meeting_attendance_status,
    ensure_meeting_allows_checkin,
    ensure_meeting_allows_recognition_checkin,
    ensure_meeting_matches_camera,
    validate_meeting_status,
    validate_schedule,
)
from modules.meetings.schemas import (
    MeetingActionResponse,
    MeetingAttendanceResponse,
    MeetingCreateRequest,
    MeetingDetailResponse,
    MeetingListItemResponse,
    MeetingParticipantResponse,
    MeetingUpdateRequest,
)


# ---------------------------------------------------------------------------
# CRUD operations
# ---------------------------------------------------------------------------


async def list_meetings(
    db: AsyncSession,
    date_from=None,
    date_to=None,
    status: str | None = None,
) -> list[MeetingListItemResponse]:
    rows = await repository.list_meeting_records(
        db=db, date_from=date_from, date_to=date_to, status=status,
    )
    return [
        MeetingListItemResponse(
            id=m.id, title=m.title,
            scheduled_start=m.scheduled_start, scheduled_end=m.scheduled_end,
            location=m.location, camera_id=m.camera_id, status=m.status,
            participant_count=int(cnt), created_by=m.created_by,
            created_at=m.created_at, updated_at=m.updated_at,
        )
        for m, cnt in rows
    ]


async def get_meeting_detail(db: AsyncSession, meeting_id: int) -> MeetingDetailResponse:
    meeting = await _get_meeting_or_404(db, meeting_id)
    participants = await _list_participants(db, meeting_id)
    return build_meeting_detail_response(meeting, participants)


async def create_meeting(
    db: AsyncSession, payload: MeetingCreateRequest, current_user: User,
) -> MeetingDetailResponse:
    validate_schedule(payload.scheduled_start, payload.scheduled_end)
    if payload.camera_id is not None:
        await _ensure_camera_exists(db, payload.camera_id)
    clean_ids = sorted({eid for eid in payload.employee_ids if eid is not None})
    if clean_ids:
        await _ensure_employees_exist(db, clean_ids)

    meeting = await repository.create_meeting_record(
        db=db, title=payload.title, description=payload.description,
        scheduled_start=payload.scheduled_start,
        scheduled_end=payload.scheduled_end,
        location=payload.location, camera_id=payload.camera_id,
        created_by=current_user.id,
    )
    if clean_ids:
        await repository.create_meeting_participants(db=db, meeting_id=meeting.id, employee_ids=clean_ids)
        await _notify_meeting_participants(
            db, clean_ids,
            title="Meeting invitation",
            message=f"You are invited to meeting: {meeting.title}",
            data={"meeting_id": meeting.id, "type": "meeting_invitation"},
        )
    await db.commit()
    await db.refresh(meeting)
    participants = await _list_participants(db, meeting.id)
    return build_meeting_detail_response(meeting, participants)


async def update_meeting(
    db: AsyncSession, meeting_id: int, payload: MeetingUpdateRequest,
) -> MeetingDetailResponse:
    meeting = await _get_meeting_or_404(db, meeting_id)

    if payload.status:
        validate_meeting_status(payload.status)
        meeting.status = payload.status
    for attr in ("title", "description", "scheduled_start", "scheduled_end",
                 "actual_start", "actual_end", "location"):
        value = getattr(payload, attr, None)
        if value is not None:
            setattr(meeting, attr, value)
    if payload.camera_id is not None:
        await _ensure_camera_exists(db, payload.camera_id)
        meeting.camera_id = payload.camera_id

    validate_schedule(meeting.scheduled_start, meeting.scheduled_end)
    await db.commit()
    await db.refresh(meeting)
    participants = await _list_participants(db, meeting.id)
    return build_meeting_detail_response(meeting, participants)


async def cancel_meeting(db: AsyncSession, meeting_id: int) -> MeetingActionResponse:
    meeting = await _get_meeting_or_404(db, meeting_id)
    meeting.status = MeetingStatus.CANCELLED
    await db.commit()
    return MeetingActionResponse(success=True, message="Da huy cuoc hop")


async def complete_meeting(db: AsyncSession, meeting_id: int) -> MeetingActionResponse:
    """Kết thúc meeting và đánh dấu người chưa check-in là absent."""
    meeting = await _get_meeting_or_404(db, meeting_id)
    if meeting.status == MeetingStatus.CANCELLED:
        raise HTTPException(status_code=400, detail="Cuoc hop da bi huy")

    now = datetime.now(tz=timezone.utc)
    if meeting.scheduled_end is not None and now < as_aware_utc(meeting.scheduled_end):
        raise HTTPException(status_code=400, detail="Chua den gio ket thuc cuoc hop")

    meeting.status = MeetingStatus.COMPLETED
    meeting.actual_end = now
    affected = await repository.mark_unchecked_participants_absent(db=db, meeting_id=meeting_id)
    await db.commit()
    return MeetingActionResponse(
        success=True,
        message=f"Da ket thuc cuoc hop, danh dau {affected} nguoi vang mat",
    )


# ---------------------------------------------------------------------------
# Participant management
# ---------------------------------------------------------------------------


async def add_participants(
    db: AsyncSession, meeting_id: int, employee_ids: list[int],
) -> MeetingActionResponse:
    await _get_meeting_or_404(db, meeting_id)
    clean_ids = sorted({eid for eid in employee_ids if eid is not None})
    if not clean_ids:
        raise HTTPException(status_code=400, detail="Danh sach nguoi tham gia dang rong")

    await _ensure_employees_exist(db, clean_ids)
    created_ids = [
        eid for eid in clean_ids
        if not await repository.get_meeting_participant(db=db, meeting_id=meeting_id, employee_id=eid)
    ]
    if created_ids:
        await repository.create_meeting_participants(db=db, meeting_id=meeting_id, employee_ids=created_ids)
        meeting = await _get_meeting_or_404(db, meeting_id)
        await _notify_meeting_participants(
            db, created_ids,
            title="Meeting invitation",
            message=f"You are invited to meeting: {meeting.title}",
            data={"meeting_id": meeting.id, "type": "meeting_invitation"},
        )
        await db.commit()
    return MeetingActionResponse(success=True, message="Da cap nhat danh sach tham gia")


async def remove_participant(
    db: AsyncSession, meeting_id: int, employee_id: int,
) -> MeetingActionResponse:
    await _get_meeting_or_404(db, meeting_id)
    await repository.delete_meeting_participant(db=db, meeting_id=meeting_id, employee_id=employee_id)
    await db.commit()
    return MeetingActionResponse(success=True, message="Da xoa nguoi tham gia")


async def get_meeting_attendance(db: AsyncSession, meeting_id: int) -> MeetingAttendanceResponse:
    await _get_meeting_or_404(db, meeting_id)
    participants = await _list_participants(db, meeting_id)
    counts = count_participant_statuses(participants)
    return MeetingAttendanceResponse(
        meeting_id=meeting_id,
        total_participants=len(participants),
        present_count=counts.get(ParticipantStatus.PRESENT, 0),
        late_count=counts.get(ParticipantStatus.LATE, 0),
        absent_count=counts.get(ParticipantStatus.ABSENT, 0),
        excused_count=counts.get(ParticipantStatus.EXCUSED, 0),
        invited_count=counts.get(ParticipantStatus.INVITED, 0),
        participants=participants,
    )


# ---------------------------------------------------------------------------
# Check-in / check-out / absence
# ---------------------------------------------------------------------------


async def checkin_participant(
    db: AsyncSession, meeting_id: int, employee_id: int, note: str | None = None,
) -> MeetingActionResponse:
    """Điểm danh check-in cho nhân viên tham gia cuộc họp."""
    meeting = await _get_meeting_or_404(db, meeting_id)
    ensure_meeting_allows_checkin(meeting)
    participant = await repository.get_meeting_participant(db=db, meeting_id=meeting_id, employee_id=employee_id)
    if not participant:
        created = await repository.create_meeting_participants(
            db=db, meeting_id=meeting_id, employee_ids=[employee_id]
        )
        participant = created[0] if created else None
        if not participant:
            raise HTTPException(status_code=500, detail="Không thể khởi tạo thông tin tham gia cuộc họp")


    if participant.check_in_time is not None:
        raise HTTPException(status_code=400, detail="Nhan vien da check-in truoc do")
    if participant.status == ParticipantStatus.EXCUSED:
        raise HTTPException(status_code=400, detail="Nhan vien da xin vang mat co phep")

    now = datetime.now(tz=timezone.utc)
    checkin_status = derive_meeting_attendance_status(meeting, now)
    await repository.update_participant_checkin(
        db=db, participant=participant, check_in_time=now, note=note, status=checkin_status,
    )
    _auto_start_meeting(meeting, checkin_status, now)
    await db.commit()
    return MeetingActionResponse(success=True, message=build_checkin_message(meeting.title, checkin_status))


async def checkout_participant(
    db: AsyncSession, meeting_id: int, employee_id: int, note: str | None = None,
) -> MeetingActionResponse:
    """Ghi nhận check-out cho nhân viên tham gia cuộc họp."""
    meeting = await _get_meeting_or_404(db, meeting_id)
    if meeting.status not in CHECKOUT_ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail="Cuoc hop chua bat dau hoac da bi huy, khong the check-out")

    participant = await _get_participant_or_404(db, meeting_id, employee_id)
    if participant.check_in_time is None:
        raise HTTPException(status_code=400, detail="Nhan vien chua check-in, khong the check-out")
    if participant.check_out_time is not None:
        raise HTTPException(status_code=400, detail="Nhan vien da check-out truoc do")

    now = datetime.now(tz=timezone.utc)
    await repository.update_participant_checkout(db=db, participant=participant, check_out_time=now, note=note)
    await db.commit()
    return MeetingActionResponse(success=True, message="Check-out thanh cong")


async def request_absence(
    db: AsyncSession, meeting_id: int, employee_id: int, note: str | None = None,
) -> MeetingActionResponse:
    """Ghi nhận xin vắng mặt có phép trước cuộc họp cho một participant."""
    meeting = await _get_meeting_or_404(db, meeting_id)
    participant = await _get_participant_or_404(db, meeting_id, employee_id)

    if participant.check_in_time is not None:
        raise HTTPException(status_code=400, detail="Nhan vien da check-in, khong the xin vang mat")

    now = datetime.now(tz=timezone.utc)
    deadline = as_aware_utc(meeting.scheduled_start) - ABSENCE_REQUEST_MIN_NOTICE
    if now > deadline:
        raise HTTPException(status_code=400, detail="Chi duoc xin vang mat truoc gio bat dau it nhat 30 phut")

    await repository.update_participant_status(
        db=db, participant=participant, status=ParticipantStatus.EXCUSED, note=note,
    )
    await db.commit()
    return MeetingActionResponse(success=True, message="Da ghi nhan vang mat co phep")


# ---------------------------------------------------------------------------
# Auto check-in (recognition pipeline)
# ---------------------------------------------------------------------------


async def ensure_recognition_meeting_context(
    db: AsyncSession, meeting_id: int, camera_id: int | None = None,
) -> None:
    meeting = await _get_meeting_or_404(db, meeting_id)
    ensure_meeting_matches_camera(meeting, camera_id)
    ensure_meeting_allows_recognition_checkin(meeting, datetime.now(tz=timezone.utc))


async def auto_checkin_by_camera(
    db: AsyncSession, camera_id: int, employee_id: int,
    recognition_log_id: int | None, captured_at: datetime | None = None,
) -> list[int]:
    """Tự động check-in nhân viên vào các cuộc họp đang hoạt động theo camera."""
    now = captured_at or datetime.now(tz=timezone.utc)
    meetings = await repository.list_active_meetings_by_camera(db=db, camera_id=camera_id, captured_at=now)
    checked_in: list[int] = []

    for meeting in meetings:
        result = await _try_auto_checkin(db, meeting, employee_id, now, recognition_log_id)
        if result is not None:
            checked_in.append(result)
    return checked_in


async def auto_checkin_selected_meeting(
    db: AsyncSession, meeting_id: int, employee_id: int,
    recognition_log_id: int | None, captured_at: datetime | None = None,
    camera_id: int | None = None,
) -> int | None:
    now = captured_at or datetime.now(tz=timezone.utc)
    meeting = await _get_meeting_or_404(db, meeting_id)
    ensure_meeting_matches_camera(meeting, camera_id)
    ensure_meeting_allows_recognition_checkin(meeting, now)
    return await _try_auto_checkin(db, meeting, employee_id, now, recognition_log_id)


async def apply_unknown_assignment_to_meetings(
    db: AsyncSession, employee_id: int, first_seen_at: datetime,
    camera_id: int | None = None,
) -> list[int]:
    """Cập nhật attendance meeting khi unknown queue được gán cho employee."""
    seen_at = as_aware_utc(first_seen_at)
    meetings = await repository.list_candidate_meetings_for_employee_seen_at(
        db=db, employee_id=employee_id, seen_at=seen_at, camera_id=camera_id,
    )
    updated: list[int] = []
    for meeting in meetings:
        result = await _try_auto_checkin(db, meeting, employee_id, seen_at)
        if result is not None:
            updated.append(result)
    return updated


# ---------------------------------------------------------------------------
# Internal helpers (private)
# ---------------------------------------------------------------------------


async def _get_meeting_or_404(db: AsyncSession, meeting_id: int):
    meeting = await repository.get_meeting_record(db=db, meeting_id=meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Khong tim thay cuoc hop")
    return meeting


async def _get_participant_or_404(db: AsyncSession, meeting_id: int, employee_id: int):
    participant = await repository.get_meeting_participant(db=db, meeting_id=meeting_id, employee_id=employee_id)
    if not participant:
        raise HTTPException(status_code=404, detail="Nhan vien khong nam trong danh sach tham gia cuoc hop nay")
    return participant


async def _list_participants(db: AsyncSession, meeting_id: int) -> list[MeetingParticipantResponse]:
    rows = await repository.list_meeting_participants(db=db, meeting_id=meeting_id)
    return [
        MeetingParticipantResponse(
            id=p.id, employee_id=p.employee_id, employee_name=name,
            status=p.status, check_in_time=p.check_in_time,
            check_in_log_id=p.check_in_log_id,
            check_out_time=p.check_out_time,
            check_out_log_id=p.check_out_log_id, note=p.note,
        )
        for p, name in rows
    ]


async def _ensure_camera_exists(db: AsyncSession, camera_id: int) -> None:
    if not await repository.get_camera_record(db=db, camera_id=camera_id):
        raise HTTPException(status_code=400, detail="Khong tim thay camera")


async def _ensure_employees_exist(db: AsyncSession, employee_ids: list[int]) -> None:
    """Kiểm tra toàn bộ employee_id còn tồn tại và chưa bị deleted."""
    existing = await repository.list_existing_employee_ids(db=db, employee_ids=employee_ids)
    if any(eid not in existing for eid in employee_ids):
        raise HTTPException(status_code=400, detail="Co nhan vien khong ton tai")


async def _notify_meeting_participants(
    db: AsyncSession, employee_ids: list[int],
    title: str, message: str, data: dict,
) -> None:
    """Tạo notification mời họp cho các employee có tài khoản liên kết."""
    users = await repository.list_users_by_employee_ids(db=db, employee_ids=employee_ids)
    user_ids = [u.id for u in users]
    if user_ids:
        await repository.create_notifications(
            db=db, user_ids=user_ids, type_="meeting",
            title=title, message=message, data=data,
        )
    recipients = [u.email for u in users if u.email]
    if recipients:
        await send_bulk_email(
            recipients=recipients, subject=title,
            body=build_meeting_invitation_email(message, data),
        )


async def _try_auto_checkin(
    db: AsyncSession, meeting, employee_id: int,
    captured_at: datetime, recognition_log_id: int | None = None,
) -> int | None:
    """Shared logic: thử auto check-in 1 participant vào 1 meeting.

    Returns meeting.id nếu check-in thành công, None nếu bỏ qua.
    Nếu employee chưa có trong danh sách participant, tự động thêm vào.
    """
    participant = await repository.get_meeting_participant(
        db=db, meeting_id=meeting.id, employee_id=employee_id,
    )

    # Nếu employee chưa là participant → tự động thêm vào danh sách
    if not participant:
        created = await repository.create_meeting_participants(
            db=db, meeting_id=meeting.id, employee_ids=[employee_id],
        )
        participant = created[0] if created else None
        if not participant:
            return None

    if participant.check_in_time is not None:
        return None
    if participant.status == ParticipantStatus.EXCUSED:
        return None

    status = derive_meeting_attendance_status(meeting, captured_at)
    await repository.update_participant_checkin(
        db=db, participant=participant,
        check_in_time=captured_at, check_in_log_id=recognition_log_id,
        status=status,
    )
    _auto_start_meeting(meeting, status, captured_at)
    return meeting.id


def _auto_start_meeting(meeting, checkin_status: str, now: datetime) -> None:
    """Tự chuyển meeting sang in_progress khi có check-in đầu tiên."""
    if meeting.status == MeetingStatus.SCHEDULED and checkin_status != ParticipantStatus.ABSENT:
        meeting.status = MeetingStatus.IN_PROGRESS
        meeting.actual_start = now
