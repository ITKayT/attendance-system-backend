from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import User, WorkSchedule
from modules.attendance import repository
from modules.attendance.schemas import (
    AttendanceExportRequest,
    AttendanceListItemResponse,
    AttendanceReportResponse,
    AttendanceStatsResponse,
    AttendanceTodaySummaryResponse,
)

ALLOWED_STATUSES = {"on_time", "late", "absent", "half_day", "early_leave"}
LOCAL_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def _validate_status(status: str | None) -> None:
    """Kiểm tra giá trị status có hợp lệ không."""
    if status and status not in ALLOWED_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Status không hợp lệ. Cho phép: {', '.join(sorted(ALLOWED_STATUSES))}",
        )


async def list_attendance(
    db: AsyncSession,
    date_from: date | None = None,
    date_to: date | None = None,
    employee_id: int | None = None,
    status: str | None = None,
) -> list[AttendanceListItemResponse]:
    """Lấy danh sách điểm danh theo bộ lọc."""
    _validate_status(status)
    await _ensure_attendance_records(db, date_from, date_to, employee_id)
    rows = await repository.list_attendance_records(
        db=db,
        date_from=date_from,
        date_to=date_to,
        employee_id=employee_id,
        status=status,
    )
    return [_build_attendance_item(record, employee_name) for record, employee_name in rows]


async def get_today_summary(db: AsyncSession) -> AttendanceTodaySummaryResponse:
    """Tổng hợp điểm danh cho ngày hiện tại."""
    today = date.today()
    await _ensure_attendance_records(db, today, today, None)
    rows = await repository.list_attendance_records(db=db, date_from=today, date_to=today)
    stats = _build_stats(rows)
    return AttendanceTodaySummaryResponse(date=today, stats=stats)


async def get_report(
    db: AsyncSession,
    date_from: date,
    date_to: date,
    employee_id: int | None = None,
    status: str | None = None,
) -> AttendanceReportResponse:
    """Lấy báo cáo điểm danh theo khoảng ngày."""
    _validate_status(status)
    if date_from > date_to:
        raise HTTPException(status_code=400, detail="Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")

    await _ensure_attendance_records(db, date_from, date_to, employee_id)
    rows = await repository.list_attendance_records(
        db=db,
        date_from=date_from,
        date_to=date_to,
        employee_id=employee_id,
        status=status,
    )
    stats = _build_stats(rows)
    records = [_build_attendance_item(record, employee_name) for record, employee_name in rows]
    return AttendanceReportResponse(date_from=date_from, date_to=date_to, stats=stats, records=records)


async def list_my_attendance(
    db: AsyncSession,
    current_user: User,
    date_from: date | None = None,
    date_to: date | None = None,
    status: str | None = None,
) -> list[AttendanceListItemResponse]:
    """Lấy lịch sử điểm danh của nhân viên đang đăng nhập."""
    _validate_status(status)
    if not current_user.employee_id:
        raise HTTPException(status_code=400, detail="Tài khoản chưa gắn với nhân viên")

    await _ensure_attendance_records(db, date_from, date_to, current_user.employee_id)
    rows = await repository.list_attendance_records(
        db=db,
        date_from=date_from,
        date_to=date_to,
        employee_id=current_user.employee_id,
        status=status,
    )
    return [_build_attendance_item(record, employee_name) for record, employee_name in rows]


async def export_attendance(
    db: AsyncSession,
    payload: AttendanceExportRequest,
) -> tuple[str, list[AttendanceListItemResponse]]:
    """Chuẩn bị dữ liệu export điểm danh theo bộ lọc."""
    _validate_status(payload.status)
    if payload.format.lower() != "csv":
        raise HTTPException(status_code=400, detail="Chỉ hỗ trợ export định dạng CSV")

    await _ensure_attendance_records(db, payload.date_from, payload.date_to, payload.employee_id)
    rows = await repository.list_attendance_records(
        db=db,
        date_from=payload.date_from,
        date_to=payload.date_to,
        employee_id=payload.employee_id,
        status=payload.status,
    )
    records = [_build_attendance_item(record, employee_name) for record, employee_name in rows]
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
            # Record tồn tại nhưng chưa có check_in (tạo sẵn absent)
            existing.check_in_time = captured_at
            existing.check_in_log_id = recognition_log_id
            existing.status = _derive_status(today, schedule, captured_at)
        # Đã có check_in → bỏ qua, không cập nhật gì thêm
    else:
        # Chưa có record → tạo mới với check_in
        status = _derive_status(today, schedule, captured_at)
        await repository.create_attendance_record(
            db=db,
            employee_id=employee_id,
            target_date=today,
            check_in_time=captured_at,
            check_out_time=None,
            check_in_log_id=recognition_log_id,
            check_out_log_id=None,
            status=status,
            work_hours=None,
        )

    return True


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


async def _ensure_attendance_records(
    db: AsyncSession,
    date_from: date | None,
    date_to: date | None,
    employee_id: int | None,
) -> None:
    """Đảm bảo có dữ liệu điểm danh cho khoảng ngày yêu cầu (batch query)."""
    if date_from is None and date_to is None:
        date_from = date.today()
        date_to = date_from
    elif date_from is None:
        date_from = date_to
    elif date_to is None:
        date_to = date_from

    if date_from is None or date_to is None:
        return

    if date_from > date_to:
        raise HTTPException(status_code=400, detail="Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")

    schedule = await repository.get_default_schedule(db)
    target_employees = await _resolve_target_employees(db, employee_id)
    employee_ids = [e.id for e in target_employees]

    # Batch fetch: 2 queries total thay vì 2 * N_employees * M_days
    all_logs = await repository.list_confirmed_logs_for_date_range(
        db, employee_ids, date_from, date_to,
    )
    all_records = await repository.list_existing_attendance_records(
        db, employee_ids, date_from, date_to,
    )

    # Group logs theo (employee_id, local_date)
    logs_by_emp_date: dict[tuple[int, date], list] = defaultdict(list)
    for log in all_logs:
        local_dt = log.captured_at.astimezone(LOCAL_TZ) if log.captured_at.tzinfo else log.captured_at
        logs_by_emp_date[(log.employee_id, local_dt.date())].append(log)

    # Group existing records theo (employee_id, date)
    records_by_emp_date: dict[tuple[int, date], object] = {}
    for record in all_records:
        records_by_emp_date[(record.employee_id, record.date)] = record

    # Upsert cho từng nhân viên × từng ngày
    now_utc = datetime.now(LOCAL_TZ)
    current_date = date_from
    while current_date <= date_to:
        for employee in target_employees:
            key = (employee.id, current_date)
            logs = logs_by_emp_date.get(key, [])

            check_in_log = logs[0] if logs else None
            check_in_time = check_in_log.captured_at if check_in_log else None
            # Không dùng checkout – giờ làm tính từ check_in đến hiện tại
            work_hours = _compute_work_hours(check_in_time, current_date, now_utc)
            status = _derive_status(current_date, schedule, check_in_time)

            existing = records_by_emp_date.get(key)
            if existing:
                existing.check_in_time = check_in_time
                existing.check_out_time = None
                existing.check_in_log_id = check_in_log.id if check_in_log else None
                existing.check_out_log_id = None
                existing.status = status
                existing.work_hours = work_hours
            else:
                await repository.create_attendance_record(
                    db=db,
                    employee_id=employee.id,
                    target_date=current_date,
                    check_in_time=check_in_time,
                    check_out_time=None,
                    check_in_log_id=check_in_log.id if check_in_log else None,
                    check_out_log_id=None,
                    status=status,
                    work_hours=work_hours,
                )
        current_date = current_date + timedelta(days=1)

    await db.commit()


async def _resolve_target_employees(
    db: AsyncSession,
    employee_id: int | None,
) -> list:
    """Xác định danh sách nhân viên cần xử lý điểm danh."""
    if employee_id is None:
        return await repository.list_active_employees(db)

    employee = await repository.get_employee_by_id(db, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
    return [employee]


def _derive_status(
    target_date: date,
    schedule: WorkSchedule | None,
    check_in_time: datetime | None,
) -> str:
    """Suy luận trạng thái điểm danh dựa trên lịch và thời gian check-in."""
    if check_in_time is None:
        return "absent"

    if not schedule:
        return "on_time"

    tzinfo = check_in_time.tzinfo
    schedule_start = _build_schedule_datetime(target_date, schedule.start_time, tzinfo)

    late_cutoff = schedule_start + timedelta(minutes=schedule.late_threshold_minutes)
    is_late = check_in_time > late_cutoff

    if is_late:
        return "late"

    return "on_time"


def _build_schedule_datetime(
    target_date: date,
    schedule_time: datetime.time,
    tzinfo,
) -> datetime:
    """Ghép ngày và giờ ca làm việc thành datetime."""
    schedule_dt = datetime.combine(target_date, schedule_time)
    if tzinfo:
        schedule_dt = schedule_dt.replace(tzinfo=tzinfo)
    return schedule_dt


def _compute_work_hours(
    check_in_time: datetime | None,
    record_date: date | None = None,
    now_ref: datetime | None = None,
) -> float | None:
    """Tính giờ làm việc từ check-in đến thời điểm hiện tại (hoặc cuối ngày nếu là ngày trước).

    - Ngày hôm nay: check_in → now
    - Ngày trước: check_in → cuối ca (hoặc 18:00 mặc định)
    """
    if not check_in_time:
        return None
    if now_ref is None:
        now_ref = datetime.now(LOCAL_TZ)
    today = now_ref.date()
    if record_date is None:
        record_date = today

    if record_date == today:
        # Ngày hôm nay: tính đến thời điểm hiện tại
        end_time = now_ref
    else:
        # Ngày trước: tính đến cuối ca (18:00) cùng timezone
        from datetime import time as dt_time
        tz = check_in_time.tzinfo or LOCAL_TZ
        end_time = datetime.combine(record_date, dt_time(18, 0), tzinfo=tz)

    delta = end_time - check_in_time
    hours = max(delta.total_seconds() / 3600, 0)
    return round(hours, 2)


def _build_attendance_item(
    record,
    employee_name: str | None,
) -> AttendanceListItemResponse:
    """Chuyển bản ghi ORM sang response.

    work_hours được tính động từ check_in đến hiện tại (ngày hôm nay)
    hoặc đến cuối ca (ngày trước).
    """
    work_hours = _compute_work_hours(record.check_in_time, record.date)
    return AttendanceListItemResponse(
        id=record.id,
        employee_id=record.employee_id,
        employee_name=employee_name,
        date=record.date,
        check_in_time=record.check_in_time,
        check_out_time=None,
        status=record.status,
        work_hours=work_hours,
        note=record.note,
    )


def _build_stats(rows: list[tuple]) -> AttendanceStatsResponse:
    """Tính thống kê trạng thái từ danh sách bản ghi."""
    total = len(rows)
    present_count = 0
    late_count = 0
    absent_count = 0
    on_time_count = 0
    early_leave_count = 0
    half_day_count = 0

    for record, _employee_name in rows:
        status = record.status
        if status == "absent":
            absent_count += 1
            continue
        present_count += 1
        if status == "late":
            late_count += 1
        elif status == "on_time":
            on_time_count += 1
        elif status == "early_leave":
            early_leave_count += 1
        elif status == "half_day":
            half_day_count += 1

    return AttendanceStatsResponse(
        total_employees=total,
        present_count=present_count,
        late_count=late_count,
        absent_count=absent_count,
        on_time_count=on_time_count,
        early_leave_count=early_leave_count,
        half_day_count=half_day_count,
    )
