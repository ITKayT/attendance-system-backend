# PROGRESS

## Current / Completed
- Adjusted `GET /api/meetings/active-public` to retrieve all upcoming scheduled meetings in addition to currently active/running ones:
  - Removed the `EARLY_CHECKIN_WINDOW` (30 minutes) filter from `list_active_public_meeting_records` in `repository.py`.
  - Now, the API lists all scheduled and in-progress meetings that have not yet ended, enabling kiosk/tablet users to select and prepare for future meetings.
- Added public meetings API for unauthenticated check-in:
  - Added public API endpoint `GET /api/meetings/active-public` to retrieve scheduled and in-progress meetings without admin login.
  - Updated frontend `RecognitionPage` and services to fetch active meetings via the public endpoint, allowing check-in selection without logging in.
- Fixed the API `GET /api/me/attendance` to return the complete history of events and meetings when date parameters are not provided:
  - Modified `list_checked_in_meetings_for_employee` and `list_checked_in_events_for_employee` in `repository.py` to allow `start_dt` and `end_dt` to be `None`.
  - Updated `list_my_attendance` in `service.py` to not fallback to `date.today()` for meetings and events when no date is provided.
- Adjusted the API `GET /api/me/attendance` to retrieve the meetings and events that the user checked in to:
  - Added Pydantic schemas `AttendanceMeetingInfo` and `AttendanceEventInfo` and nested them as list fields inside `AttendanceListItemResponse`.
  - Added repository methods `list_checked_in_meetings_for_employee` and `list_checked_in_events_for_employee` to fetch checked-in meetings (having non-null `check_in_time`) and events (linked to confirmed recognition logs) for a given date range.
  - Updated `list_my_attendance` service to fetch these records and group them by date (under local timezone `Asia/Ho_Chi_Minh`) to populate each daily attendance item.
- Updated `docs/API_DOC.md` to document the updated response schema of `GET /api/me/attendance`.
- Updated README.md setup guide: clarified external AI Server host configuration, added local environment seed/bootstrap run commands, and added a verification testing section.
- Added Event flow separate from Meeting:
  - Event is a named time window, no participant list.
  - Tablet can run recognition with no event (`event_id=null`) or with a selected event (`event_id=<id>`).
  - Recognition response and recent-log response now include `event_id` and event info/title where applicable.
- Added event management APIs:
  - Public tablet APIs: `GET /api/events/active-public`, `GET /api/events/upcoming-public`.
  - Admin/reviewer APIs: list/get events.
  - Admin APIs: create/update/deactivate events.
- Added admin-configurable tablet event visibility window:
  - Runtime setting: `event_tablet_lookahead_minutes`.
  - Admin can update it through `PATCH /api/settings`.
  - `GET /api/events/upcoming-public` now returns only active events that are currently running or start within this configured window.
- Updated recognition behavior:
  - Camera active validation is no longer required for recognition/log fetching.
  - `event_id` from tablet is now the main source context.
  - If the submitted event is active and not ended, recognition is linked to that event, including upcoming events selected before `starts_at`.
  - If the submitted event is inactive or ended, recognition falls back to normal mode with `event_id=null`.
  - Recognition now accepts tablet event id as `event_id` or `eventId` from form data or query parameters; preferred contract remains `event_id` in multipart form data.
  - `sure` recognition now creates a pending log like `review`; FE must call `/api/recognition/confirm` with `sure_ok` on timeout or `sure_wrong_choose`/`sure_wrong_no_match` when the user corrects it.
  - Upsert, daily attendance, and selected meeting check-in run after confirm, not immediately inside `/api/recognition`.
  - In normal mode, `sure`/`review` recognition still creates a pending log so FE always has `recognition_log_id` for correction; cooldown duplicate checks happen during confirm.
  - In event mode, `sure`/`review` recognition still creates a pending log so FE can correct wrong-person matches; duplicate event attendance is rejected during confirm if the selected employee already has a confirmed log for that event.
  - Pending `sure` and `review` logs do not trigger cooldown/event duplicate blocking.
- Updated unknown queue behavior:
  - Unknown queue records store nullable `event_id`.
  - Queue listing supports all pending unresolved items, filter by `event_id`, `event_scope=default` for no-event items, and `event_scope=inactive` for items from inactive events.
  - Queue response includes `event_title` so FE can display the linked event directly.
  - Unknown deduplication is scoped by event.
  - Assign/create/reject resolves queue item by setting `resolved_at`.
  - Assign unknown queue now only accepts active employees; inactive/deleted employees are rejected.
- Updated event listing behavior:
  - Tablet public event APIs never return inactive events.
  - Admin/reviewer `GET /api/events` now uses one query, `status`, for event state filtering.
  - If `status` is omitted, inactive events are hidden by default.
  - Admin/reviewer event list supports `status=active|inactive|running|upcoming|ended|all`, `limit`, and `offset` so FE dropdowns do not need to load all historical/inactive events.
- Updated admin/reviewer recognition logs:
  - `GET /api/recognition-logs` supports filter by `event_id`.
  - Pending `sure`/`review` logs are hidden by default; use `include_pending=true` to debug unfinished popup/confirm flows.
  - Reviewer can call employee list API to search/select user by name, then pass `employee_id` to recognition log filter.
- Updated employee list behavior:
  - `GET /api/employees/active-public` is public and returns only active employees for tablet correction.
  - `GET /api/employees` requires admin/reviewer and returns active + inactive employees by default, excluding deleted employees.
  - `GET /api/employees?status=active|inactive` can narrow the admin/reviewer list.
- Updated tablet recent logs:
  - `GET /api/recognition-logs/recent-public` supports optional `event_id`, optional `default_event_only`, optional `camera_id`, and `limit`.
  - `event_id=<id>` returns event logs.
  - `default_event_only=true` returns normal recognition logs where `event_id=null`.
  - Known-employee logs are visible on tablet only after confirm sets `final_label="confirmed"`; pending/rejected sure/review logs are hidden.
  - New unknown logs remain visible with `result_label="unknown"`.
- Updated export:
  - Recognition log export supports `event_id` filter and includes event columns.
- Updated cleanup:
  - `POST /api/cleanup/run` now runs one safe cleanup pass for old log images, resolved unknown queue, stale pending sure/review logs, read notifications, orphan Qdrant points, unreferenced files, and empty storage directories.
  - Stale pending sure/review logs are auto-rejected instead of hard-deleted.
  - Rejected recognition logs are hard-deleted only when they are older than retention, have no employee, and no remaining image.
  - Confirmed recognition logs and unresolved unknown queue items are kept.
- Updated docs:
  - `docs/API_DOC.md`, `docs/DB_SCHEMA.md`, `docs/STRUCTURE.md`, and `docs/FE_guide.md` have been synced with the current Event/Recognition/Unknown Queue changes.
- Updated database directly on local PostgreSQL:
  - Created/verified `events` table.
  - Added/verified `recognition_logs.event_id` and `unknown_queue.event_id`.
  - Added/verified later missing meeting/attendance/notification schema pieces.
  - Set `alembic_version` to `d1e2f3a4b5c6`.

## Key Decisions
- Event is not Meeting and does not have members; it only records who appeared during the selected event.
- Tablet does not need authentication for recognition and recent-log display.
- Camera management remains as metadata/filter context only; current recognition no longer blocks on camera active status.
- Normal recognition and event recognition share the same endpoint; `event_id` controls the mode.
- Unknown queue history for resolved items is not exposed yet; current queue API is for unresolved pending items.

## Verification
- `python -m compileall api modules infrastructure db` passed.
- Full runtime/import test was not run on host Python because local environment is missing installed dependencies such as `sqlalchemy`.
- Local PostgreSQL schema was checked with `psql` after direct SQL updates.

## Open Issues
- No API yet for resolved unknown queue history.
- No background job to auto-expire tablet-selected event state; FE should clear active event when current time passes `ends_at`, while backend also safely falls back to normal mode if an expired event_id is submitted.
- No automated integration test suite was run against the FastAPI app in this session.

## Next Steps
- FE can implement current tablet Event selector, recognition popup, event/default recent logs, admin event management, admin/reviewer log filters, and event-filtered unknown queue.
- If needed later, add resolved unknown queue history API and integration tests for event recognition edge cases.
