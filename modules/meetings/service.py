from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import Meeting, User
from infrastructure.email_sender import send_bulk_email
from modules.meetings import repository
from modules.meetings.schemas import (
    MeetingActionResponse,
    MeetingAttendanceResponse,
    MeetingCreateRequest,
    MeetingDetailResponse,
    MeetingListItemResponse,
    MeetingParticipantResponse,
    MeetingUpdateRequest,
)

ALLOWED_STATUSES = {"scheduled", "in_progress", "completed", "cancelled"}
CHECKIN_ALLOWED_STATUSES = {"scheduled", "in_progress"}
ABSENCE_REQUEST_MIN_NOTICE = timedelta(minutes=30)


async def list_meetings(
    db: AsyncSession,
    date_from=None,
    date_to=None,
    status: str | None = None,
) -> list[MeetingListItemResponse]:
    rows = await repository.list_meeting_records(
        db=db,
        date_from=date_from,
        date_to=date_to,
        status=status,
    )
    return [
        MeetingListItemResponse(
            id=meeting.id,
            title=meeting.title,
            scheduled_start=meeting.scheduled_start,
            scheduled_end=meeting.scheduled_end,
            location=meeting.location,
            camera_id=meeting.camera_id,
            status=meeting.status,
            participant_count=int(participant_count),
            created_by=meeting.created_by,
            created_at=meeting.created_at,
            updated_at=meeting.updated_at,
        )
        for meeting, participant_count in rows
    ]


async def get_meeting_detail(
    db: AsyncSession,
    meeting_id: int,
) -> MeetingDetailResponse:
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    participants = await _list_participants(db=db, meeting_id=meeting_id)
    return _build_meeting_detail_response(meeting=meeting, participants=participants)


async def create_meeting(
    db: AsyncSession,
    payload: MeetingCreateRequest,
    current_user: User,
) -> MeetingDetailResponse:
    _validate_schedule(payload.scheduled_start, payload.scheduled_end)
    if payload.camera_id is not None:
        await _ensure_camera_exists(db=db, camera_id=payload.camera_id)
    clean_employee_ids = sorted({emp_id for emp_id in payload.employee_ids if emp_id is not None})
    if clean_employee_ids:
        await _ensure_employees_exist(db=db, employee_ids=clean_employee_ids)

    meeting = await repository.create_meeting_record(
        db=db,
        title=payload.title,
        description=payload.description,
        scheduled_start=payload.scheduled_start,
        scheduled_end=payload.scheduled_end,
        location=payload.location,
        camera_id=payload.camera_id,
        created_by=current_user.id,
    )
    if clean_employee_ids:
        await repository.create_meeting_participants(
            db=db,
            meeting_id=meeting.id,
            employee_ids=clean_employee_ids,
        )
        await _notify_meeting_participants(
            db=db,
            employee_ids=clean_employee_ids,
            title="Meeting invitation",
            message=f"You are invited to meeting: {meeting.title}",
            data={"meeting_id": meeting.id, "type": "meeting_invitation"},
        )
    await db.commit()
    await db.refresh(meeting)
    participants = await _list_participants(db=db, meeting_id=meeting.id)
    return _build_meeting_detail_response(meeting=meeting, participants=participants)


async def update_meeting(
    db: AsyncSession,
    meeting_id: int,
    payload: MeetingUpdateRequest,
) -> MeetingDetailResponse:
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)

    if payload.status:
        _ensure_status(payload.status)
        meeting.status = payload.status

    if payload.title is not None:
        meeting.title = payload.title
    if payload.description is not None:
        meeting.description = payload.description
    if payload.scheduled_start is not None:
        meeting.scheduled_start = payload.scheduled_start
    if payload.scheduled_end is not None:
        meeting.scheduled_end = payload.scheduled_end
    if payload.actual_start is not None:
        meeting.actual_start = payload.actual_start
    if payload.actual_end is not None:
        meeting.actual_end = payload.actual_end
    if payload.location is not None:
        meeting.location = payload.location
    if payload.camera_id is not None:
        await _ensure_camera_exists(db=db, camera_id=payload.camera_id)
        meeting.camera_id = payload.camera_id

    _validate_schedule(meeting.scheduled_start, meeting.scheduled_end)

    await db.commit()
    await db.refresh(meeting)
    participants = await _list_participants(db=db, meeting_id=meeting.id)
    return _build_meeting_detail_response(meeting=meeting, participants=participants)


async def cancel_meeting(db: AsyncSession, meeting_id: int) -> MeetingActionResponse:
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    meeting.status = "cancelled"
    await db.commit()
    return MeetingActionResponse(success=True, message="Da huy cuoc hop")


async def add_participants(
    db: AsyncSession,
    meeting_id: int,
    employee_ids: list[int],
) -> MeetingActionResponse:
    await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    clean_ids = sorted({emp_id for emp_id in employee_ids if emp_id is not None})
    if not clean_ids:
        raise HTTPException(status_code=400, detail="Danh sach nguoi tham gia dang rong")

    await _ensure_employees_exist(db=db, employee_ids=clean_ids)

    created_ids = []
    for emp_id in clean_ids:
        existing = await repository.get_meeting_participant(db=db, meeting_id=meeting_id, employee_id=emp_id)
        if existing:
            continue
        created_ids.append(emp_id)

    if created_ids:
        await repository.create_meeting_participants(db=db, meeting_id=meeting_id, employee_ids=created_ids)
        meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
        await _notify_meeting_participants(
            db=db,
            employee_ids=created_ids,
            title="Meeting invitation",
            message=f"You are invited to meeting: {meeting.title}",
            data={"meeting_id": meeting.id, "type": "meeting_invitation"},
        )
        await db.commit()

    return MeetingActionResponse(success=True, message="Da cap nhat danh sach tham gia")


async def remove_participant(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
) -> MeetingActionResponse:
    await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    await repository.delete_meeting_participant(db=db, meeting_id=meeting_id, employee_id=employee_id)
    await db.commit()
    return MeetingActionResponse(success=True, message="Da xoa nguoi tham gia")


async def get_meeting_attendance(
    db: AsyncSession,
    meeting_id: int,
) -> MeetingAttendanceResponse:
    await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    participants = await _list_participants(db=db, meeting_id=meeting_id)

    total = len(participants)
    present_count = sum(1 for item in participants if item.status == "present")
    late_count = sum(1 for item in participants if item.status == "late")
    absent_count = sum(1 for item in participants if item.status == "absent")
    excused_count = sum(1 for item in participants if item.status == "excused")
    invited_count = sum(1 for item in participants if item.status == "invited")

    return MeetingAttendanceResponse(
        meeting_id=meeting_id,
        total_participants=total,
        present_count=present_count,
        late_count=late_count,
        absent_count=absent_count,
        excused_count=excused_count,
        invited_count=invited_count,
        participants=participants,
    )


async def checkin_participant(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
    note: str | None = None,
) -> MeetingActionResponse:
    """Điểm danh check-in cho nhân viên tham gia cuộc họp."""
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    _ensure_meeting_allows_checkin(meeting)

    participant = await repository.get_meeting_participant(
        db=db, meeting_id=meeting_id, employee_id=employee_id,
    )
    if not participant:
        raise HTTPException(
            status_code=404,
            detail="Nhan vien khong nam trong danh sach tham gia cuoc hop nay",
        )
    if participant.check_in_time is not None:
        raise HTTPException(
            status_code=400,
            detail="Nhan vien da check-in truoc do",
        )
    if participant.status == "excused":
        raise HTTPException(
            status_code=400,
            detail="Nhan vien da xin vang mat co phep",
        )

    now = datetime.now(tz=timezone.utc)
    checkin_status = _derive_meeting_attendance_status(meeting=meeting, captured_at=now)
    await repository.update_participant_checkin(
        db=db,
        participant=participant,
        check_in_time=now,
        note=note,
        status=checkin_status,
    )

    # Tự chuyển meeting sang in_progress khi có check-in đầu tiên
    if meeting.status == "scheduled" and checkin_status != "absent":
        meeting.status = "in_progress"
        meeting.actual_start = now

    await db.commit()
    return MeetingActionResponse(success=True, message=_build_checkin_message(meeting.title, checkin_status))


async def checkout_participant(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
    note: str | None = None,
) -> MeetingActionResponse:
    """Ghi nhận check-out cho nhân viên tham gia cuộc họp."""
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    if meeting.status not in {"in_progress", "completed"}:
        raise HTTPException(
            status_code=400,
            detail="Cuoc hop chua bat dau hoac da bi huy, khong the check-out",
        )

    participant = await repository.get_meeting_participant(
        db=db, meeting_id=meeting_id, employee_id=employee_id,
    )
    if not participant:
        raise HTTPException(
            status_code=404,
            detail="Nhan vien khong nam trong danh sach tham gia cuoc hop nay",
        )
    if participant.check_in_time is None:
        raise HTTPException(
            status_code=400,
            detail="Nhan vien chua check-in, khong the check-out",
        )
    if participant.check_out_time is not None:
        raise HTTPException(
            status_code=400,
            detail="Nhan vien da check-out truoc do",
        )

    now = datetime.now(tz=timezone.utc)
    await repository.update_participant_checkout(
        db=db,
        participant=participant,
        check_out_time=now,
        note=note,
    )
    await db.commit()
    return MeetingActionResponse(success=True, message="Check-out thanh cong")


async def auto_checkin_by_camera(
    db: AsyncSession,
    camera_id: int,
    employee_id: int,
    recognition_log_id: int | None,
    captured_at: datetime | None = None,
) -> list[int]:
    """Tự động check-in nhân viên vào các cuộc họp đang hoạt động theo camera.

    Trả về danh sách meeting_id đã được check-in thành công.
    """
    now = captured_at or datetime.now(tz=timezone.utc)
    meetings = await repository.list_active_meetings_by_camera(db=db, camera_id=camera_id, captured_at=now)
    checked_in_meeting_ids: list[int] = []

    for meeting in meetings:
        participant = await repository.get_meeting_participant(
            db=db, meeting_id=meeting.id, employee_id=employee_id,
        )
        if not participant or participant.check_in_time is not None:
            continue
        if participant.status == "excused":
            continue

        checkin_status = _derive_meeting_attendance_status(meeting=meeting, captured_at=now)
        await repository.update_participant_checkin(
            db=db,
            participant=participant,
            check_in_time=now,
            check_in_log_id=recognition_log_id,
            status=checkin_status,
        )

        # Tự chuyển meeting sang in_progress khi có check-in đầu tiên
        if meeting.status == "scheduled" and checkin_status != "absent":
            meeting.status = "in_progress"
            meeting.actual_start = now

        checked_in_meeting_ids.append(meeting.id)

    return checked_in_meeting_ids


async def ensure_recognition_meeting_context(
    db: AsyncSession,
    meeting_id: int,
    camera_id: int | None = None,
) -> None:
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    _ensure_meeting_matches_camera(meeting=meeting, camera_id=camera_id)
    _ensure_meeting_allows_recognition_checkin(
        meeting=meeting,
        captured_at=datetime.now(tz=timezone.utc),
    )


async def auto_checkin_selected_meeting(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
    recognition_log_id: int | None,
    captured_at: datetime | None = None,
    camera_id: int | None = None,
) -> int | None:
    now = captured_at or datetime.now(tz=timezone.utc)
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    _ensure_meeting_matches_camera(meeting=meeting, camera_id=camera_id)
    _ensure_meeting_allows_recognition_checkin(meeting=meeting, captured_at=now)

    participant = await repository.get_meeting_participant(
        db=db,
        meeting_id=meeting.id,
        employee_id=employee_id,
    )
    if not participant or participant.check_in_time is not None or participant.status == "excused":
        return None

    checkin_status = _derive_meeting_attendance_status(meeting=meeting, captured_at=now)
    await repository.update_participant_checkin(
        db=db,
        participant=participant,
        check_in_time=now,
        check_in_log_id=recognition_log_id,
        status=checkin_status,
    )

    if meeting.status == "scheduled" and checkin_status != "absent":
        meeting.status = "in_progress"
        meeting.actual_start = now

    return meeting.id


async def request_absence(
    db: AsyncSession,
    meeting_id: int,
    employee_id: int,
    note: str | None = None,
) -> MeetingActionResponse:
    """Ghi nhận xin vắng mặt có phép trước cuộc họp cho một participant."""
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    participant = await repository.get_meeting_participant(
        db=db,
        meeting_id=meeting_id,
        employee_id=employee_id,
    )
    if not participant:
        raise HTTPException(status_code=404, detail="Nhan vien khong nam trong danh sach tham gia cuoc hop nay")
    if participant.check_in_time is not None:
        raise HTTPException(status_code=400, detail="Nhan vien da check-in, khong the xin vang mat")

    now = datetime.now(tz=timezone.utc)
    deadline = _as_aware_utc(meeting.scheduled_start) - ABSENCE_REQUEST_MIN_NOTICE
    if now > deadline:
        raise HTTPException(status_code=400, detail="Chi duoc xin vang mat truoc gio bat dau it nhat 30 phut")

    await repository.update_participant_status(
        db=db,
        participant=participant,
        status="excused",
        note=note,
    )
    await db.commit()
    return MeetingActionResponse(success=True, message="Da ghi nhan vang mat co phep")


async def complete_meeting(db: AsyncSession, meeting_id: int) -> MeetingActionResponse:
    """Kết thúc meeting và đánh dấu người chưa check-in là absent."""
    meeting = await _get_meeting_or_404(db=db, meeting_id=meeting_id)
    if meeting.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cuoc hop da bi huy")

    now = datetime.now(tz=timezone.utc)
    if meeting.scheduled_end is not None and now < _as_aware_utc(meeting.scheduled_end):
        raise HTTPException(status_code=400, detail="Chua den gio ket thuc cuoc hop")

    meeting.status = "completed"
    meeting.actual_end = now
    affected = await repository.mark_unchecked_participants_absent(db=db, meeting_id=meeting_id)
    await db.commit()
    return MeetingActionResponse(success=True, message=f"Da ket thuc cuoc hop, danh dau {affected} nguoi vang mat")


async def apply_unknown_assignment_to_meetings(
    db: AsyncSession,
    employee_id: int,
    first_seen_at: datetime,
    camera_id: int | None = None,
) -> list[int]:
    """Cập nhật attendance meeting khi unknown queue được gán cho employee."""
    seen_at = _as_aware_utc(first_seen_at)
    meetings = await repository.list_candidate_meetings_for_employee_seen_at(
        db=db,
        employee_id=employee_id,
        seen_at=seen_at,
        camera_id=camera_id,
    )
    updated_meeting_ids: list[int] = []
    for meeting in meetings:
        participant = await repository.get_meeting_participant(
            db=db,
            meeting_id=meeting.id,
            employee_id=employee_id,
        )
        if not participant or participant.check_in_time is not None or participant.status == "excused":
            continue
        status = _derive_meeting_attendance_status(meeting=meeting, captured_at=seen_at)
        await repository.update_participant_checkin(
            db=db,
            participant=participant,
            check_in_time=seen_at,
            status=status,
        )
        if meeting.status == "scheduled" and status != "absent":
            meeting.status = "in_progress"
            meeting.actual_start = seen_at
        updated_meeting_ids.append(meeting.id)
    return updated_meeting_ids


def _build_meeting_detail_response(
    meeting: Meeting,
    participants: list[MeetingParticipantResponse],
) -> MeetingDetailResponse:
    return MeetingDetailResponse(
        id=meeting.id,
        title=meeting.title,
        description=meeting.description,
        scheduled_start=meeting.scheduled_start,
        scheduled_end=meeting.scheduled_end,
        actual_start=meeting.actual_start,
        actual_end=meeting.actual_end,
        location=meeting.location,
        camera_id=meeting.camera_id,
        status=meeting.status,
        created_by=meeting.created_by,
        created_at=meeting.created_at,
        updated_at=meeting.updated_at,
        participants=participants,
    )


async def _list_participants(
    db: AsyncSession,
    meeting_id: int,
) -> list[MeetingParticipantResponse]:
    rows = await repository.list_meeting_participants(db=db, meeting_id=meeting_id)
    return [
        MeetingParticipantResponse(
            id=participant.id,
            employee_id=participant.employee_id,
            employee_name=employee_name,
            status=participant.status,
            check_in_time=participant.check_in_time,
            check_in_log_id=participant.check_in_log_id,
            check_out_time=participant.check_out_time,
            check_out_log_id=participant.check_out_log_id,
            note=participant.note,
        )
        for participant, employee_name in rows
    ]


async def _get_meeting_or_404(db: AsyncSession, meeting_id: int) -> Meeting:
    meeting = await repository.get_meeting_record(db=db, meeting_id=meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Khong tim thay cuoc hop")
    return meeting


def _ensure_status(status: str) -> None:
    if status not in ALLOWED_STATUSES:
        allowed = ", ".join(sorted(ALLOWED_STATUSES))
        raise HTTPException(status_code=400, detail=f"Trang thai khong hop le. Chi ho tro: {allowed}")


def _ensure_meeting_allows_checkin(meeting: Meeting) -> None:
    """Kiểm tra cuộc họp có cho phép check-in hay không."""
    if meeting.status not in CHECKIN_ALLOWED_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="Cuoc hop da ket thuc hoac da bi huy, khong the check-in",
        )


def _ensure_meeting_matches_camera(meeting: Meeting, camera_id: int | None) -> None:
    if camera_id is not None and meeting.camera_id is not None and meeting.camera_id != camera_id:
        raise HTTPException(status_code=400, detail="camera_id khong khop voi cuoc hop da chon")


def _ensure_meeting_allows_recognition_checkin(meeting: Meeting, captured_at: datetime) -> None:
    if meeting.status not in {"scheduled", "in_progress", "completed"}:
        raise HTTPException(status_code=400, detail="Cuoc hop khong cho phep diem danh bang nhan dien")

    captured_at = _as_aware_utc(captured_at)
    start_at = _as_aware_utc(meeting.scheduled_start)
    if captured_at < start_at - repository.EARLY_CHECKIN_WINDOW:
        raise HTTPException(status_code=400, detail="Chua den thoi gian diem danh cuoc hop")

    if meeting.scheduled_end is not None:
        end_at = _as_aware_utc(meeting.scheduled_end)
        if captured_at > end_at + repository.POST_END_MATCH_WINDOW:
            raise HTTPException(status_code=400, detail="Da qua thoi gian diem danh cuoc hop")


async def _ensure_camera_exists(db: AsyncSession, camera_id: int) -> None:
    camera = await repository.get_camera_record(db=db, camera_id=camera_id)
    if not camera:
        raise HTTPException(status_code=400, detail="Khong tim thay camera")


async def _ensure_employees_exist(db: AsyncSession, employee_ids: list[int]) -> None:
    """Kiểm tra toàn bộ employee_id còn tồn tại và chưa bị deleted."""
    existing_ids = await repository.list_existing_employee_ids(db=db, employee_ids=employee_ids)
    missing_ids = [emp_id for emp_id in employee_ids if emp_id not in existing_ids]
    if missing_ids:
        raise HTTPException(status_code=400, detail="Co nhan vien khong ton tai")


async def _notify_meeting_participants(
    db: AsyncSession,
    employee_ids: list[int],
    title: str,
    message: str,
    data: dict,
) -> None:
    """Tạo notification mời họp cho các employee có tài khoản liên kết."""
    users = await repository.list_users_by_employee_ids(db=db, employee_ids=employee_ids)
    user_ids = [user.id for user in users]
    if user_ids:
        await repository.create_notifications(
            db=db,
            user_ids=user_ids,
            type_="meeting",
            title=title,
            message=message,
            data=data,
        )

    recipients = [user.email for user in users if user.email]
    if recipients:
        await send_bulk_email(
            recipients=recipients,
            subject=title,
            body=_build_meeting_invitation_email(message=message, data=data),
        )


def _validate_schedule(start_at, end_at) -> None:
    if end_at and start_at and end_at < start_at:
        raise HTTPException(status_code=400, detail="Thoi gian ket thuc phai sau thoi gian bat dau")


def _derive_meeting_attendance_status(meeting: Meeting, captured_at: datetime) -> str:
    """Suy luận status meeting attendance từ thời điểm check-in/capture."""
    captured_at = _as_aware_utc(captured_at)
    start_at = _as_aware_utc(meeting.scheduled_start)
    end_at = _as_aware_utc(meeting.scheduled_end) if meeting.scheduled_end else None
    if captured_at < start_at:
        return "present"
    if end_at is not None and captured_at > end_at:
        return "absent"
    return "late"


def _build_checkin_message(meeting_title: str, status: str) -> str:
    """Tạo message ngắn để FE hiển thị popup sau khi check-in."""
    if status == "absent":
        return f"The meeting {meeting_title} ended"
    return f"Attendance check {meeting_title}"


def _build_meeting_invitation_email(message: str, data: dict) -> str:
    meeting_id = data.get("meeting_id")
    lines = [message]
    if meeting_id is not None:
        lines.append(f"Meeting ID: {meeting_id}")
    lines.append("")
    lines.append("Please check your Attendance System notifications for details.")
    return "\n".join(lines)


def _as_aware_utc(value: datetime) -> datetime:
    """Chuẩn hóa datetime sang timezone UTC để so sánh an toàn."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
