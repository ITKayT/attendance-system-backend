# Internal API Reference

Base URL: `http://localhost:8000`

## Health

### GET /health
Returns service status.

Response:
```json
{
	"success": true,
	"data": {
		"status": "ok",
		"service": "Attendance System API",
		"version": "1.0.0",
		"timestamp": "2026-04-29T12:00:00+00:00"
	}
}
```

## Recognition Ingestion

### POST /recognition/ingest
Ingest recognition results from the AI service.

Headers:
- `X-AI-Service-Key`: required API key

Request body (example):
```json
{
	"event_id": "evt_123",
	"meeting_id": "mtg_456",
	"camera_id": "cam_01",
	"captured_at": "2026-04-29T12:00:00Z",
	"detections": [
		{
			"label": "person",
			"confidence": 0.98,
			"bbox": {"x": 100, "y": 120, "width": 80, "height": 160}
		}
	],
	"recognitions": [
		{
			"candidates": [
				{"subject_id": "emp_001", "display_name": "Jane Doe", "confidence": 0.91}
			]
		}
	]
}
```

Response:
```json
{
	"success": true,
	"message": "Recognition payload received",
	"received_at": "2026-04-29T12:00:01+00:00",
	"event_id": "evt_123",
	"stored_count": 12
}
```

### GET /recognition/results
Returns recent recognition payloads (in-memory for now).

Query params:
- `limit` (1-200, default 50)

## WebSocket

### WS /ws/recognition
Real-time recognition updates. Every ingest emits a `recognition.update` event.

Event payload (example):
```json
{
	"event_type": "recognition.update",
	"emitted_at": "2026-04-29T12:00:01+00:00",
	"payload": {
		"event_id": "evt_123",
		"meeting_id": "mtg_456",
		"camera_id": "cam_01",
		"captured_at": "2026-04-29T12:00:00+00:00",
		"detections": [],
		"recognitions": [],
		"raw_payload": null,
		"stored_at": "2026-04-29T12:00:01+00:00"
	}
}
```
