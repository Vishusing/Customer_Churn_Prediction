# Customer Churn Prediction

A customer churn prediction app with a Streamlit dashboard, a FastAPI inference
service, and a serialized scikit-learn model. Score customers individually or
upload a CSV of up to 1,000 customers.

![Customer Churn Prediction dashboard](screenshots/dashboard.png)

## What it does

- Collects customer, account, and service details in an interactive form.
- Returns a churn prediction and probability, with a low, medium, or high risk
  label.
- Compares the prediction with model scores for selected retention offers.
- Scores customer CSV files, validates required values, and lets you download
  the results.
- Keeps the frontend and backend dependencies and deployments separate.

Risk scores and offer comparisons are model outputs, not guarantees that a
customer will churn or that an offer will retain them.

## Architecture

The Streamlit app sends requests from its server to the FastAPI service; the
browser does not call the prediction API directly.

```mermaid
flowchart LR
    U[User's browser] --> F[Streamlit frontend]
    F -->|HTTP POST /predict| A[FastAPI backend]
    A --> V[Pydantic input validation]
    V --> M[Serialized scikit-learn model]
    M --> R[Prediction and probability]
    R --> F
```

In production, Render runs the frontend from this GitHub repository and pulls
the backend's prebuilt Docker image from Docker Hub. Locally, Docker Compose
runs both services on a private Compose network.

## Repository layout

```text
.
├── .github/workflows/ci-cd.yml   # Build, publish, and deploy workflow
├── app/main.py                   # FastAPI API and model inference
├── frontend/
│   ├── app.py                    # Streamlit dashboard
│   ├── churn_client.py           # API client and CSV validation
│   └── requirements.txt          # Frontend-only dependencies
├── model/customer_churn_model.pkl
├── screenshots/dashboard.png
├── Dockerfile                    # Separate backend and frontend targets
├── docker-compose.yml            # Local two-service setup
├── render.yaml                   # Render frontend service
├── requirements.txt              # Backend-only dependencies
└── .env.example                  # Local configuration example
```

## API

The backend exposes:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/` | Check that the API is running |
| `POST` | `/predict` | Return a churn prediction |

`POST /predict` expects JSON with these fields:
`gender`, `SeniorCitizen`, `Partner`, `Dependents`, `tenure`, `PhoneService`,
`MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`,
`DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`,
`PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`, and `TotalCharges`.

Example request:

```json
{
  "gender": "Female",
  "SeniorCitizen": 0,
  "Partner": "No",
  "Dependents": "No",
  "tenure": 12,
  "PhoneService": "Yes",
  "MultipleLines": "No",
  "InternetService": "DSL",
  "OnlineSecurity": "No",
  "OnlineBackup": "Yes",
  "DeviceProtection": "No",
  "TechSupport": "No",
  "StreamingTV": "No",
  "StreamingMovies": "No",
  "Contract": "Month-to-month",
  "PaperlessBilling": "Yes",
  "PaymentMethod": "Electronic check",
  "MonthlyCharges": 55.5,
  "TotalCharges": 666.0
}
```

Example response:

```json
{
  "prediction": 0,
  "churn_status": "Unlikely to Churn",
  "churn_probability": 0.1234
}
```

The response values above are illustrative. Interactive API documentation is
available at `/docs` while the backend is running.

## Run locally with Python

Use Python 3.11, matching the backend Docker image. Install each component in
its own virtual environment.

Clone the repository:

```bash
git clone https://github.com/Vishusing/Customer_Churn_Prediction.git
cd Customer_Churn_Prediction
```

### Backend

From the repository root:

```powershell
python -m venv .venv-backend
.\.venv-backend\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

For macOS/Linux, activate with
`source .venv-backend/bin/activate` instead.

The API is available at <http://127.0.0.1:8000>; its docs are at
<http://127.0.0.1:8000/docs>.

### Frontend

Open a second terminal at the repository root:

```powershell
python -m venv .venv-frontend
.\.venv-frontend\Scripts\Activate.ps1
pip install -r frontend/requirements.txt
streamlit run frontend/app.py
```

For macOS/Linux, activate with
`source .venv-frontend/bin/activate` instead.

Open <http://localhost:8501>. By default, the frontend calls
`http://127.0.0.1:8000/predict`. To use another backend, set `API_URL` to its
prediction endpoint before starting Streamlit. The optional `.env.example`
shows local configuration; copy it to `.env` if you want to configure values
there. The backend's `MODEL_PATH` can point to a different model file.

## Run with Docker Compose

From the repository root:

```bash
docker compose up --build
```

Open the dashboard at <http://localhost:8501> and API docs at
<http://localhost:8000/docs>. Compose builds the `backend` and `frontend`
Dockerfile targets separately. The frontend reaches the API at
`http://api:8000/predict` over the Compose network; the API port is published
only on the local machine.

Stop the services with:

```bash
docker compose down
```

## Deploy to Render

The deployment uses two Render services:

- **Backend:** an image-backed web service that pulls
  `docker.io/<DOCKERHUB_USERNAME>/customer-churn-prediction-api` from Docker Hub.
- **Frontend:** a Python web service built from the `frontend/` directory in
  this GitHub repository, configured by [`render.yaml`](render.yaml).

### Configure GitHub and Docker Hub

1. Create a Docker Hub repository named `customer-churn-prediction-api`.
   It can be public; for a private repository, also configure a Docker Hub
   read credential in Render.
2. Add these repository secrets in GitHub under **Settings → Secrets and
   variables → Actions**:
   - `DOCKERHUB_USERNAME`: Docker Hub account name.
   - `DOCKERHUB_TOKEN`: Docker Hub access token that can push to the repository.
   - `RENDER_BACKEND_DEPLOY_HOOK_URL`: deploy hook URL for the backend Render
     service.

### Configure Render

1. Create a Render web service using **Existing Image** and image URL
   `docker.io/<DOCKERHUB_USERNAME>/customer-churn-prediction-api:latest`.
   Add a registry credential if the Docker Hub repository is private.
2. Set the backend service's `PORT` environment variable to `8000` and its
   health check path to `/`. The backend image listens on port 8000.
3. Create a Render Blueprint from this repository's `main` branch. It defines
   the GitHub-backed frontend service. Provide that service's prompted `API_URL`
   value, using the backend's public URL ending in `/predict` (for example,
   `https://your-api.onrender.com/predict`).

### What the workflow deploys

The GitHub Actions workflow runs for pull requests targeting `main` and for
pushes to `main`. It validates the Compose configuration and builds both
Docker targets. On a successful push to `main`, it pushes the backend image
with `latest` and `sha-<commit>` tags, then calls the backend Render deploy
hook with the exact SHA-tagged image.

Render deploys the frontend from GitHub after the workflow checks pass. It
installs `frontend/requirements.txt` and starts Streamlit on Render's `$PORT`.
The frontend is not published as a Docker Hub image.

## Dependency split

- `requirements.txt`: FastAPI backend, model inference, and model loading.
  The scikit-learn version is pinned to `1.6.1` to match the serialized model.
- `frontend/requirements.txt`: Streamlit UI, HTTP client, and CSV processing.

The Render backend API is publicly reachable when deployed as a web service
and currently has no authentication or rate limiting. Do not send sensitive
customer data to a public deployment without adding appropriate access
controls.
