# Setup

## Environment Variables

Create a `.env` file in the project root with:

```
APP_NAME=Attendance System API
APP_VERSION=1.0.0
LOG_LEVEL=INFO
CORS_ALLOW_ORIGINS=http://localhost:3000
AI_SERVICE_API_KEY=change-me
```

Notes:
- `AI_SERVICE_API_KEY` is required for the AI ingestion endpoint.
- `CORS_ALLOW_ORIGINS` accepts a comma-separated list.
