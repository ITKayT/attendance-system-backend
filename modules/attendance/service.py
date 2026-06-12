"""Service layer cho module attendance — business logic chính."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import User
from modules.attendance import repository
from modules.attendance.helpers import (
    LOCAL_TZ,
    build_attendance_item,
    build_stats,
    compute_work_hours,
    derive_status,
    validate_status,
)
from modules.attendance.schemas import (
    AttendanceExportRequest,
    AttendanceListItemResponse,
    AttendanceReportResponse,
    AttendanceTodaySummaryResponse,
    AttendanceMeetingInfo,
    AttendanceEventInfo,
)

async def list_attendance(
    db: AsyncSession,
    date_from: date | None = None,
    date_to: date | None = None,
    employee_id: int | None = None,
    status: str | None = None,
) -> list[AttendanceListItemResponse]:
    """Lấy danh sách điểm danh theo bộ lọc."""
    validate_status(status)
    await _ensure_attendance_records(db, date_from, date_to, employee_id)
    rows = await repository.list_attendance_records(
        db=db, date_from=date_from, date_to=date_to,
        employee_id=employee_id, status=status,
    )
    return [build_attendance_item(rec, name) for rec, name in rows]


async def get_today_summary(db: AsyncSession) -> AttendanceTodaySummaryResponse:
    """Tổng hợp điểm danh cho ngày hiện tại."""
    today = date.today()
    await _ensure_attendance_records(db, today, today, None)
    rows = await repository.list_attendance_records(db=db, date_from=today, date_to=today)
    return AttendanceTodaySummaryResponse(date=today, stats=build_stats(rows))


async def get_report(
    db: AsyncSession,
    date_from: date,
    date_to: date,
    employee_id: int | None = None,
    status: str | None = None,
) -> AttendanceReportResponse:
    """Lấy báo cáo điểm danh theo khoảng ngày."""
    validate_status(status)
    if date_from > date_to:
        raise HTTPException(status_code=400, detail="Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")

    await _ensure_attendance_records(db, date_from, date_to, employee_id)
    rows = await repository.list_attendance_records(
        db=db, date_from=date_from, date_to=date_to,
        employee_id=employee_id, status=status,
    )
    return AttendanceReportResponse(
        date_from=date_from, date_to=date_to,
        stats=build_stats(rows),
        records=[build_attendance_item(rec, name) for rec, name in rows],
    )


async def list_my_attendance(
    db: AsyncSession,
    current_user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    status: str | None = None,
) -> list[AttendanceListItemResponse]:
    """Lấy lịch sử điểm danh của nhân viên đang đăng nhập."""
    validate_status(status)
    if not current_user.employee_id:
        raise HTTPException(status_code=400, detail="Tài khoản chưa gắn với nhân viên")

    await _ensure_attendance_records(db, date_from, date_to, current_user.employee_id)
    rows = await repository.list_attendance_records(
        db=db, date_from=date_from, date_to=date_to,
        employee_id=current_user.employee_id, status=status,
    )

    norm_from, norm_to = _normalize_date_range(date_from, date_to)
    if norm_from is None or norm_to is None:
        return [build_attendance_item(rec, name) for rec, name in rows]

    start_dt, _ = repository._build_day_range(norm_from)
    _, end_dt = repository._build_day_range(norm_to)

    meetings_rows = await repository.list_checked_in_meetings_for_employee(
        db=db, employee_id=current_user.employee_id, start_dt=start_dt, end_dt=end_dt
    )
    events_rows = await repository.list_checked_in_events_for_employee(
        db=db, employee_id=current_user.employee_id, start_dt=start_dt, end_dt=end_dt
    )

    meetings_by_date = defaultdict(list)
    for part, m_title, m_start in meetings_rows:
        local_dt = m_start.astimezone(LOCAL_TZ) if m_start.tzinfo else m_start
        meetings_by_date[local_dt.date()].append(
            AttendanceMeetingInfo(
                id=part.meeting_id,
                title=m_title,
                check_in_time=part.check_in_time,
                check_out_time=part.check_out_time,
                status=part.status,
            )
        )

    events_by_date = defaultdict(list)
    for log, e_title in events_rows:
        local_dt = log.captured_at.astimezone(LOCAL_TZ) if log.captured_at.tzinfo else log.captured_at
        events_by_date[local_dt.date()].append(
            AttendanceEventInfo(
                id=log.event_id,
                title=e_title,
                check_in_time=log.captured_at,
            )
        )

    return [
        build_attendance_item(
            rec,
            name,
            meetings=meetings_by_date.get(rec.date, []),
            events=events_by_date.get(rec.date, []),
        )
        for rec, name in rows
    ]


async def export_attendance(
    db: AsyncSession,
    payload: AttendanceExportRequest,
) -> tuple[str, list[AttendanceListItemResponse]]:
    """Chuẩn bị dữ liệu export điểm danh theo bộ lọc."""
    validate_status(payload.status)
    if payload.format.lower() != "csv":
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ export định dạng CSV")

    await _ensure_attendance_records(db, payload.date_from, payload.date_to, payload.employee_id)
    rows = await repository.list_attendance_records(
        db=db, date_from=payload.date_from, date_to=payload.date_to,
        employee_id=payload.employee_id, status=payload.status,
    )
    records = [build_attendance_item(rec, name) for rec, name in rows]
    return payload.format.lower(), records


async def record_auto_attendance(
    db: AsyncSession,
    employee_id: int,
    recognition_log_id: int | None,
    captured_at: datetime,
) -> bool:
    """Ghi nhận điểm danh tự động ngay sau khi AI nhận diện thành công (sure).

    - Lần đầu trong ngày → tạo record với check_in
    - Các lần sau → bỏ qua (chỉ dùng giờ check-in, không có checkout)
    """
    local_dt = captured_at.astimezone(LOCAL_TZ) if captured_at.tzinfo else captured_at
    today = local_dt.date()

    schedule = await repository.get_default_schedule(db)
    existing = await repository.get_attendance_record(db, employee_id, today)

    if existing:
        if existing.check_in_time is None:
            existing.check_in_time = captured_at
            existing.check_in_log_id = recognition_log_id
            existing.status = derive_status(today, schedule, captured_at)
    else:
        await repository.create_attendance_record(
            db=db, employee_id=employee_id, target_date=today,
            check_in_time=captured_at, check_out_time=None,
            check_in_log_id=recognition_log_id, check_out_log_id=None,
            status=derive_status(today, schedule, captured_at),
            work_hours=None,
        )
    return True

async def _ensure_attendance_records(
    db: AsyncSession,
    date_from: date | None,
    date_to: date | None,
    employee_id: int | None,
) -> None:
    """Đảm bảo có dữ liệu điểm danh cho khoảng ngày yêu cầu (batch query)."""
    date_from, date_to = _normalize_date_range(date_from, date_to)
    if date_from is None or date_to is None:
        return
    if date_from > date_to:
        raise HTTPException(status_code=400, detail="Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")

    schedule = await repository.get_default_schedule(db)
    target_employees = await _resolve_target_employees(db, employee_id)
    employee_ids = [e.id for e in target_employees]

    all_logs = await repository.list_confirmed_logs_for_date_range(db, employee_ids, date_from, date_to)
    all_records = await repository.list_existing_attendance_records(db, employee_ids, date_from, date_to)

    logs_by_key = _group_logs_by_emp_date(all_logs)
    records_by_key = {(r.employee_id, r.date): r for r in all_records}

    now_ref = datetime.now(LOCAL_TZ)
    current_date = date_from
    while current_date <= date_to:
        for emp in target_employees:
            await _upsert_daily_record(
                db, emp.id, current_date, schedule,
                logs_by_key.get((emp.id, current_date), []),
                records_by_key.get((emp.id, current_date)),
                now_ref,
            )
        current_date += timedelta(days=1)

    await db.commit()


def _normalize_date_range(
    date_from: date | None, date_to: date | None,
) -> tuple[date | None, date | None]:
    """Chuẩn hóa khoảng ngày: nếu thiếu 1 vế, dùng vế còn lại; nếu thiếu cả 2, dùng today."""
    if date_from is None and date_to is None:
        today = date.today()
        return today, today
    if date_from is None:
        return date_to, date_to
    if date_to is None:
        return date_from, date_from
    return date_from, date_to


def _group_logs_by_emp_date(logs) -> dict[tuple[int, date], list]:
    """Group confirmed logs theo (employee_id, local_date)."""
    result: dict[tuple[int, date], list] = defaultdict(list)
    for log in logs:
        local_dt = log.captured_at.astimezone(LOCAL_TZ) if log.captured_at.tzinfo else log.captured_at
        result[(log.employee_id, local_dt.date())].append(log)
    return result

async def _upsert_daily_record(
    db: AsyncSession,
    employee_id: int,
    target_date: date,
    schedule,
    logs: list,
    existing,
    now_ref: datetime,
) -> None:
    """Tạo hoặc cập nhật bản ghi điểm danh cho 1 nhân viên × 1 ngày."""
    check_in_log = logs[0] if logs else None
    check_in_time = check_in_log.captured_at if check_in_log else None
    work_hours = compute_work_hours(check_in_time, target_date, now_ref)
    status = derive_status(target_date, schedule, check_in_time)
    log_id = check_in_log.id if check_in_log else None

    if existing:
        # Giữ nguyên status excused nếu không có check-in (người đã báo vắng có phép)
        if existing.status == "excused" and check_in_time is None:
            return
        existing.check_in_time = check_in_time
        existing.check_out_time = None
        existing.check_in_log_id = log_id
        existing.check_out_log_id = None
        existing.status = status
        existing.work_hours = work_hours
    else:
        await repository.create_attendance_record(
            db=db, employee_id=employee_id, target_date=target_date,
            check_in_time=check_in_time, check_out_time=None,
            check_in_log_id=log_id, check_out_log_id=None,
            status=status, work_hours=work_hours,
        )


async def _resolve_target_employees(db: AsyncSession, employee_id: int | None) -> list:
    """Xác định danh sách nhân viên cần xử lý điểm danh."""
    if employee_id is None:
        return await repository.list_active_employees(db)
    employee = await repository.get_employee_by_id(db, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
    return [employee]


async def request_absence(
    db: AsyncSession,
    current_user: User,
    target_date: date,
    reason: str,
) -> AttendanceListItemResponse:
    """Nhân viên tự báo vắng có phép cho một ngày cụ thể."""
    if not current_user.employee_id:
        raise HTTPException(status_code=400, detail="Tài khoản chưa gắn với nhân viên")

    employee_id = current_user.employee_id
    today = date.today()

    if target_date < today:
        raise HTTPException(status_code=400, detail="Không thể báo vắng cho ngày đã qua")

    existing = await repository.get_attendance_record(db, employee_id, target_date)
    if existing:
        if existing.check_in_time is not None:
            raise HTTPException(status_code=400, detail="Đã check-in trong ngày này, không thể báo vắng")
        if existing.status == "excused":
            raise HTTPException(status_code=400, detail="Đã báo vắng có phép cho ngày này rồi")
        # Cập nhật record hiện tại thành excused
        existing.status = "excused"
        existing.note = reason
    else:
        # Tạo record mới với status excused
        existing = await repository.create_attendance_record(
            db=db, employee_id=employee_id, target_date=target_date,
            check_in_time=None, check_out_time=None,
            check_in_log_id=None, check_out_log_id=None,
            status="excused", work_hours=None, note=reason,
        )

    await db.commit()
    await db.refresh(existing)

    emp = await repository.get_employee_by_id(db, employee_id)
    return build_attendance_item(existing, emp.full_name if emp else None)


async def admin_update_attendance(
    db: AsyncSession,
    record_id: int,
    status: str | None = None,
    note: str | None = None,
) -> AttendanceListItemResponse:
    """Admin cập nhật trạng thái hoặc ghi chú cho bản ghi điểm danh."""
    if status:
        validate_status(status)

    record = await repository.get_attendance_record_by_id(db, record_id)
    if not record:
        raise HTTPException(status_code=404, detail="Không tìm thấy bản ghi điểm danh")

    if status is not None:
        record.status = status
    if note is not None:
        record.note = note

    await db.commit()
    await db.refresh(record)

    emp = await repository.get_employee_by_id(db, record.employee_id)
    return build_attendance_item(record, emp.full_name if emp else None)

