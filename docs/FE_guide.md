# Frontend Guide

The detailed contract is in [API_DOC.md](./API_DOC.md). This file focuses on build order, UX guidance, and frontend conventions.

## Build Order

1. Login, auth context, token storage, and role-based route guards.
2. Recognition Mode for tablet/camera usage.
3. Unknown Queue.
4. Recognition Logs.
5. Employee List.
6. Employee Detail with `Info`, `Vectors`, `History`, and `Account` tabs.
7. Settings and Cleanup.
8. Dashboard, Attendance, and Export.
9. Self-service.

## Recognition Mode

- Prefer a dedicated page with few controls, suitable for a tablet placed at an entrance.
- If the screen is used for meeting/event attendance, require the user to select one meeting/event before sending recognition frames and pass that ID as `meeting_id`.
- Show a large camera preview, clear loading state, and readable result popup.
- Add a cooldown after each recognition to avoid sending continuous requests.
- Support full-screen mode.
- If the API returns an AI-service `502`, show it as a temporary system error, not as `no_face`.

## Unknown Queue

- Use a card list with a large image, `attempt_count`, first-seen time, and last-seen time.
- Provide fast actions: assign to an existing employee, create a new employee, or reject.
- Use a modal for employee selection and only show employees that are not deleted.
- Add sorting by `last_seen_at` or `attempt_count`.

## Employee UX

- Deleted employees do not appear in normal lists. The frontend does not need to treat `deleted` as a regular daily admin status.
- Recommended badges: `active`, `inactive`.
- `anonymize` permanently destroys personal/biometric data and needs a clear confirmation dialog.
- `deactivate` can be restored; `anonymize` cannot be restored.
- Vector deletion is permanent and should have a separate confirmation dialog.
- Employee detail should warn when an employee is active but has no vector.

## Recognition Logs

- Recommended filter presets: today, last 7 days, unconfirmed.
- Tables should show image previews when `face_image_url` exists.
- Some logs may no longer have images or employee names because of cleanup/anonymize. The UI should show a fallback instead of crashing.

## Settings

- Thresholds are sensitive numeric values; validate ranges on the frontend before sending requests.
- Warn when a threshold is far lower or higher than its default.
- `Reset default` and `Cleanup now` should have confirmation dialogs.

## Self-Service

- Crop avatars before upload when possible to improve vector quality.
- Password change should validate length and confirmation on the frontend.
- If an account is locked or an employee is anonymized, the backend blocks login; the frontend only needs normal auth-error handling.

## Role-Based UI

- `admin`: show all admin screens.
- `reviewer`: show Unknown Queue, Recognition Logs, Employee History when needed, and self-service.
- `employee`: show self-service only.

## Image Rendering

- Prefer API `*_url` fields.
- If a URL is null, show a placeholder.
- Do not compose URLs from paths unless the API does not provide a URL field.
