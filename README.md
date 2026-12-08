# Async Operation Service Wrapper

This project provides a plug-and-play asynchronous REST API wrapper for your backend, designed to integrate with FA³ST-service (FhG's AAS framework).

Service Wrapper deployers (e.g., SCES owner) should supply FhG with (per-pilot) input and output data structures.

If possible, an OAuth provider can be plugged into the system with little™ effort.

## How It Fits Together

```
┌─────────────────────────────────────────────────────────────────┐
│                        FA³ST-service (Port 8080)                │
│                                                                 │
│  0. Runs on pilot servers                                       │
│  1. Receives requests for service calls (e.g., SCES)            │
│  2. Forwards to service-wrapper: POST /api/v1/invoke            │
│  3. Polls service-wrapper /operation-status                     │
│  4. Translates (SCES) result back to AAS data                   │
└─────────────────────────────────────────────────────────────────┘
                                    │
                          HTTPS (authenticated)
                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                           service-wrapper                       │
│                                                                 │
│  0. Runs remotely (e.g,. DTU servers)                           │
│  1. Authenticates request from digital twin (DT)                │
│  2. Receives request parameters from DT                         │
│  3. Executes operation in thread pool (configurable size)       │
|  4. Calls your operation logic                                  |
│  4. Reports progress via messages                               │
│  5. Provides status updates and operation result to DT          │
└─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                          Your Operation Logic                   │
│                                                                 │
│  - **Implemented in src/operation_logic.py**                    │
│  - Receives input arguments from DT as python dictionary        │
│  - Uses reporter for progress updates                           │
│  - Return dict or list of dicts as result                       │
|  - Important: input and result structure must be pre-defined    |
└─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                          Your actual program                    │
│                                                                 │
│  - Gets called with the use of src/operation_logic.py           │
└─────────────────────────────────────────────────────────────────┘
```

**The Integration Flow:**

1. **DPP Creator** sends operation request to FA³ST service
2. **FA³ST Service** uses the configured HTTP asset connection to call `service-wrapper:8000`
3. **service-wrapper** authenticates provided token (configured in `fa3st-service.json`)
4. **service-wrapper** executes your custom logic in `operation_logic.py`
5. **service-wrapper** stores operation status and progress messages -> manages
6. **FA³ST Service** polls the status and result from service-wrapper
7. **FA³ST Service** formats the response according to AAS API specification

## Quick Start

Requirements: `Python >= 3.10`

### Without Docker

```bash
python3 -m venv .venv
source .venv/bin/activate
pip3 install -r requirements.txt
python3 -m src
```

### With Docker

Start FA³ST Service (Digital Twin) and Service Wrapper:
```bash
docker-compose up -d --build
```

Start only Service Wrapper:
```bash
docker-compose up service-wrapper -d --build
```

## Customizing Operations

Modify `src/operation_logic.py:execute_operation()` to implement your logic:

```python
def execute_operation(input_arguments: dict, reporter: ProgressReporter) -> dict | list[dict]:
    reporter.progress_status("Starting...")
    reporter.progress_percentage(0.5)
    # Your computation here
    return { "myKey": "myValue", ... }
```

## Configuration Files

### service-wrapper.json
JWT settings, max workers, timeout, and user credentials:
```json
{
  "API_PREFIX": "/api/v1",
  "PORT": 8000,
  "MAX_WORKERS": 1,
  "QUEUE_TIMEOUT_SEC": 5000,
  "JWT_SECRET_KEY": "secret123",
  "JWT_ALGORITHM": "HS256",
  "JWT_EXPIRY_MIN": 9999,
  "USERS": {
    "admin": "secret123"
  }
}
```

All of the settings are optional and default to the values shown above

### aas.json
Defines AAS submodels and their operations (not relevant for service-wrapper deployers):
- Operation ID: `urn:aas:id:example:submodel:1`
- Operation name: `add_http`
- Input variables: `in1`, `in2` (both `xs:double`)
- Output variables: `result` (`xs:double`)

### fa3st-service.json
Configures how FA³ST service connects to service-wrapper (not relevant for service-wrapper deployers):
- **Asset Connection**: `http://service-wrapper:8000`
- **Authentication**: Bearer token (pre-configured in the file)
- **Operation Mapping**: Maps AAS operation to service-wrapper `/api/v1/invoke`
- **Template**: Converts AAS arguments to JSON: `{"in1": ${in1}, "in2": ${in2}}`
- **Result Extraction**: `$.outputArguments[0].result`

## Full End-to-End Test Flow

It is recommended to install bruno (https://www.usebruno.com) and load the collection located in the `bruno` directory.

### Option 1: Test via Service Wrapper Directly

In the bruno collection, use the `service-wrapper-only` folder.

After updating the `operation_logic.py` file, you can change the input parameters in the `Start operation` request.

#### Bash

Testing is also possible using the command line:


```bash
# Get token
TOKEN=$(curl -s http://localhost:8000/api/v1/token \
  -H 'content-type: application/json' \
  -d '{"username":"admin","password":"secret123"}' | jq -r .access_token)

# Invoke operation
HANDLE=$(curl -s http://localhost:8000/api/v1/invoke \
  -H "Authorization: Bearer $TOKEN" \
  -H 'content-type: application/json' \
  -d '{"in1": 41, "in2": 1}' | jq -r .handleId)

# Poll status
curl -s http://localhost:8000/api/v1/operation-status/$HANDLE \
  -H "Authorization: Bearer $TOKEN"

# Get result (when operation completes)
curl -s http://localhost:8000/api/v1/operation-result/$HANDLE \
  -H "Authorization: Bearer $TOKEN"
```

### Option 2: Test via Digital Twin (FA³ST Service)

The complete flow can be tested by calling FA³ST service directly. FA³ST service orchestrates the entire operation by calling the service-wrapper transparently.

In the bruno collection, use the `end-to-end` folder.

After updating the `operation_logic.py` file, you need to change `aas.json`, `fa3st-service.json` and the `Start operation` request accordingly, or use the option above for testing.

#### Bash

```bash
# Start async operation via FA³ST
curl -v \
  --url 'http://localhost:8080/api/v3.1/submodels/dXJuOmFhczppZDpleGFtcGxlOnN1Ym1vZGVsOjE=/submodel-elements/add_http/invoke-async/$value' \
  --header 'content-type: application/json' \
  --data '{
  "inputArguments": {
    "in1": 41,
    "in2": 1
  },
  "inoutputArguments": {}
}'

# The operationStatusId is supplied in the response header of the previous request. An example curl return block:
#     * Host localhost:8080 was resolved.
#     ...
#     < HTTP/1.1 202 Accepted
#     < Vary: Origin
#     < Location: ../operation-status/MmMzYWE5NDktM2Y3Mi00ODJiLTkzNmYtNmY2YmJkYmQyOGU3 <-- THIS IS THE STATUS ID
#     ...

curl --request GET \
  --url 'http://localhost:8080/api/v3.1/submodels/dXJuOmFhczppZDpleGFtcGxlOnN1Ym1vZGVsOjE=/submodel-elements/add_http/operation-status/{{STATUS_ID}}'
```
