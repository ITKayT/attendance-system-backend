# User/Employee Module API Documentation

## Base URL
`http://localhost:7000/employees`

## Overview
This module provides comprehensive employee management API with full CRUD operations and soft-delete functionality.

---

## 1. GET /employees
**Get list of employees with pagination**

### Query Parameters
- `skip` (integer, optional): Number of records to skip. Default: 0
- `limit` (integer, optional): Number of records per page. Range: 1-1000. Default: 100
- `include_inactive` (boolean, optional): Include deactivated employees. Default: false

### Request Example
```bash
curl -X GET "http://localhost:7000/employees?skip=0&limit=50&include_inactive=false"
```

### Success Response (200 OK)
```json
{
  "success": true,
  "message": "Employees retrieved successfully",
  "data": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "employee_code": "EMP001",
      "full_name": "John Doe",
      "email": "john.doe@company.com",
      "position": "Software Engineer",
      "avatar_url": "/avatars/550e8400-e29b-41d4-a716-446655440000/avatar.jpg",
      "is_active": true
    }
  ]
}
```

### Error Response (500 Internal Server Error)
```json
{
  "detail": "Error message"
}
```

---

## 2. GET /employees/full-names
**Get list of active employees' full names (lightweight response)**

### Request Example
```bash
curl -X GET "http://localhost:7000/employees/full-names"
```

### Success Response (200 OK)
```json
{
  "success": true,
  "message": "Employee names retrieved successfully",
  "data": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "employee_code": "EMP001",
      "full_name": "John Doe"
    },
    {
      "id": "550e8400-e29b-41d4-a716-446655440001",
      "employee_code": "EMP002",
      "full_name": "Jane Smith"
    }
  ]
}
```

---

## 3. GET /employees/{employee_id}
**Get employee details by ID**

### Path Parameters
- `employee_id` (string, required): UUID of the employee

### Request Example
```bash
curl -X GET "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440000"
```

### Success Response (200 OK)
```json
{
  "success": true,
  "message": "Employee retrieved successfully",
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "employee_code": "EMP001",
    "full_name": "John Doe",
    "email": "john.doe@company.com",
    "phone": "0987654321",
    "department": {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "name": "Engineering",
      "description": "Software development team"
    },
    "position": "Senior Software Engineer",
    "avatar_url": "/avatars/550e8400-e29b-41d4-a716-446655440000/avatar.jpg",
    "is_active": true,
    "object_id": "obj_123456"
  }
}
```

### Error Response (404 Not Found)
```json
{
  "detail": "Employee '550e8400-e29b-41d4-a716-446655440000' not found"
}
```

---

## 4. POST /employees
**Create a new employee**

### Request Headers
- `Content-Type: application/json`

### Request Body
```json
{
  "employee_code": "EMP003",
  "full_name": "Alice Johnson",
  "email": "alice.johnson@company.com",
  "phone": "+1234567890",
  "department_id": "660e8400-e29b-41d4-a716-446655440000",
  "position": "Project Manager"
}
```

### Required Fields
- `employee_code`: Unique employee code (1-50 chars)
- `full_name`: Employee name (1-100 chars)
- `department_id`: Department UUID

### Optional Fields
- `email`: Valid email address (must be unique)
- `phone`: Phone number (max 20 chars)
- `position`: Job position (max 100 chars)

### Request Example
```bash
curl -X POST "http://localhost:7000/employees" \
  -H "Content-Type: application/json" \
  -d '{
    "employee_code": "EMP003",
    "full_name": "Alice Johnson",
    "email": "alice.johnson@company.com",
    "department_id": "660e8400-e29b-41d4-a716-446655440000",
    "position": "Project Manager"
  }'
```

### Success Response (201 Created)
```json
{
  "success": true,
  "message": "Employee created successfully",
  "created_id": "550e8400-e29b-41d4-a716-446655440002",
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "employee_code": "EMP003",
    "full_name": "Alice Johnson",
    "email": "alice.johnson@company.com",
    "phone": "+1234567890",
    "department": {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "name": "Engineering",
      "description": null
    },
    "position": "Project Manager",
    "avatar_url": null,
    "is_active": true,
    "object_id": null
  }
}
```

### Error Response (400 Bad Request)
```json
{
  "detail": "Employee code 'EMP003' already exists"
}
```

```json
{
  "detail": "Email 'alice@company.com' already exists"
}
```

---

## 5. PATCH /employees/{employee_id}
**Update employee information (partial update)**

### Path Parameters
- `employee_id` (string, required): UUID of the employee

### Request Body (all fields optional)
```json
{
  "full_name": "Alice Johnson Updated",
  "email": "alice.new@company.com",
  "phone": "+0987654321",
  "department_id": "660e8400-e29b-41d4-a716-446655440001",
  "position": "Senior Project Manager"
}
```

### Request Example
```bash
curl -X PATCH "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440002" \
  -H "Content-Type: application/json" \
  -d '{
    "full_name": "Alice Johnson Updated",
    "position": "Senior Project Manager"
  }'
```

### Success Response (200 OK)
```json
{
  "success": true,
  "message": "Employee updated successfully",
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "employee_code": "EMP003",
    "full_name": "Alice Johnson Updated",
    "email": "alice.johnson@company.com",
    "phone": "+1234567890",
    "department": {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "name": "Engineering",
      "description": null
    },
    "position": "Senior Project Manager",
    "avatar_url": null,
    "is_active": true,
    "object_id": null
  }
}
```

### Error Response (400 Bad Request)
```json
{
  "detail": "Department '660e8400-e29b-41d4-a716-446655440999' not found"
}
```

---

## 6. POST /employees/{employee_id}/avatar
**Upload/update employee avatar**

### Path Parameters
- `employee_id` (string, required): UUID of the employee

### Request Headers
- `Content-Type: multipart/form-data`

### Request Body
- `file` (binary, required): Image file in multipart form-data format

### Supported Formats
- JPEG (.jpg, .jpeg)
- PNG (.png)
- GIF (.gif)

### File Size Limit
- Maximum: 5MB (enforced by client/nginx)

### Request Example
```bash
curl -X POST "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440002/avatar" \
  -F "file=@/path/to/avatar.jpg"
```

### Success Response (200 OK)
```json
{
  "success": true,
  "message": "Avatar uploaded successfully",
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "employee_code": "EMP003",
    "full_name": "Alice Johnson",
    "email": "alice.johnson@company.com",
    "phone": "+1234567890",
    "department": {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "name": "Engineering",
      "description": null
    },
    "position": "Project Manager",
    "avatar_url": "/avatars/550e8400-e29b-41d4-a716-446655440002/avatar.jpg",
    "is_active": true,
    "object_id": null
  }
}
```

### Error Response (400 Bad Request)
```json
{
  "detail": "Unsupported file type. Allowed: image/jpeg, image/png, image/gif"
}
```

---

## 7. PATCH /employees/{employee_id}/status
**Update employee active/inactive status (soft delete - data preserved)**

### Path Parameters
- `employee_id` (string, required): UUID of the employee

### Request Body
```json
{
  "is_active": false
}
```

### Fields
- `is_active` (boolean, required): true to activate, false to deactivate

### Request Example - Deactivate
```bash
curl -X PATCH "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440002/status" \
  -H "Content-Type: application/json" \
  -d '{
    "is_active": false
  }'
```

### Request Example - Reactivate
```bash
curl -X PATCH "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440002/status" \
  -H "Content-Type: application/json" \
  -d '{
    "is_active": true
  }'
```

### Success Response (200 OK)
```json
{
  "success": true,
  "message": "Employee deactivated successfully",
  "data": {
    "id": "550e8400-e29b-41d4-a716-446655440002",
    "employee_code": "EMP003",
    "full_name": "Alice Johnson",
    "email": "alice.johnson@company.com",
    "phone": "+1234567890",
    "department": {
      "id": "660e8400-e29b-41d4-a716-446655440000",
      "name": "Engineering",
      "description": null
    },
    "position": "Project Manager",
    "avatar_url": "/avatars/550e8400-e29b-41d4-a716-446655440002/avatar.jpg",
    "is_active": false,
    "object_id": null
  }
}
```

### Notes
- **Soft Delete**: Deactivating an employee does NOT delete their data from the database
- **Reversible**: Deactivated employees can be reactivated at any time
- **Data Integrity**: All employee information is preserved during deactivation
- **Query Filtering**: By default, GET /employees only returns active employees (use `include_inactive=true` to see deactivated employees)

---

## Error Codes

| HTTP Code | Scenario |
|-----------|----------|
| 200 | Success |
| 201 | Resource created |
| 400 | Bad request (validation error, invalid data, duplicate entry) |
| 404 | Resource not found |
| 500 | Server error |

---

## Common Error Messages

```json
{
  "detail": "Employee code 'CODE' already exists"
}
```

```json
{
  "detail": "Email 'email@company.com' already exists"
}
```

```json
{
  "detail": "Department 'UUID' not found"
}
```

```json
{
  "detail": "Employee 'UUID' not found"
}
```

```json
{
  "detail": "Invalid employee ID format: invalid-id"
}
```

```json
{
  "detail": "Unsupported file type. Allowed: image/jpeg, image/png, image/gif"
}
```

---

## Database Schema

### employees table
```sql
CREATE TABLE employees (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  employee_code VARCHAR(50) UNIQUE NOT NULL,
  full_name VARCHAR(100) NOT NULL,
  email VARCHAR(100) UNIQUE,
  phone VARCHAR(20),
  department_id UUID NOT NULL REFERENCES departments(id),
  position VARCHAR(100),
  avatar_url TEXT,
  object_id UUID UNIQUE,
  is_active BOOLEAN DEFAULT true,
  account_id UUID UNIQUE REFERENCES accounts(id),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### departments table
```sql
CREATE TABLE departments (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  name VARCHAR(100) NOT NULL,
  description TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## Usage Examples

### Python (requests library)
```python
import requests

BASE_URL = "http://localhost:7000/employees"

# Get all employees
response = requests.get(f"{BASE_URL}?limit=50")
employees = response.json()

# Create new employee
data = {
    "employee_code": "EMP001",
    "full_name": "John Doe",
    "email": "john@company.com",
    "department_id": "660e8400-e29b-41d4-a716-446655440000",
    "position": "Engineer"
}
response = requests.post(BASE_URL, json=data)
created = response.json()

# Update employee
update_data = {"position": "Senior Engineer"}
response = requests.patch(f"{BASE_URL}/550e8400-e29b-41d4-a716-446655440000", json=update_data)

# Upload avatar
with open("avatar.jpg", "rb") as f:
    files = {"file": f}
    response = requests.post(f"{BASE_URL}/550e8400-e29b-41d4-a716-446655440000/avatar", files=files)

# Deactivate employee
response = requests.patch(f"{BASE_URL}/550e8400-e29b-41d4-a716-446655440000/status", json={"is_active": False})
```

### cURL
```bash
# Get all active employees
curl -X GET "http://localhost:7000/employees"

# Get employee by ID
curl -X GET "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440000"

# Create employee
curl -X POST "http://localhost:7000/employees" \
  -H "Content-Type: application/json" \
  -d '{
    "employee_code": "EMP001",
    "full_name": "John Doe",
    "email": "john@company.com",
    "department_id": "660e8400-e29b-41d4-a716-446655440000"
  }'

# Update employee
curl -X PATCH "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440000" \
  -H "Content-Type: application/json" \
  -d '{"position": "Senior Engineer"}'

# Upload avatar
curl -X POST "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440000/avatar" \
  -F "file=@avatar.jpg"

# Deactivate employee
curl -X PATCH "http://localhost:7000/employees/550e8400-e29b-41d4-a716-446655440000/status" \
  -H "Content-Type: application/json" \
  -d '{"is_active": false}'
```

---

## Notes
- All timestamps are in ISO 8601 format
- All IDs are UUIDs in format: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
- Pagination starts from 0 (skip=0 means first record)
- Email validation is performed on creation and update
- Employee codes must be unique
- Department must exist before creating/updating an employee
