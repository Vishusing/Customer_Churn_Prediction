
# Customer Churn Prediction

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-blue?logo=python" />
  <img src="https://img.shields.io/badge/Machine%20Learning-Scikit--Learn-orange?logo=scikitlearn" />
  <img src="https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi" />
  <img src="https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit" />
  <img src="https://img.shields.io/badge/Status-Completed-success" />
</p>

<p align="center">
  An end-to-end Machine Learning application that predicts customer churn using customer information, account details, and service usage patterns.
</p>

---

## Project Overview

Customer churn is a major challenge for businesses, especially subscription-based companies.

This application uses a Machine Learning classification model to predict whether a customer is likely to leave a company and estimate the probability of churn.

The project integrates Machine Learning with FastAPI and Streamlit to provide a complete end-to-end prediction application.

## Application Preview

<!-- Add your application screenshot here -->

<p align="center">
  <img src="screenshots/dashboard.png" width="85%" alt="Customer Churn Prediction Dashboard"/>
</p>

## Features

- Customer churn prediction using Machine Learning.
- Data preprocessing and feature transformation.
- Scikit-learn model pipeline.
- FastAPI REST API integration.
- Interactive Streamlit dashboard.
- Churn probability calculation.
- API input validation and error handling.
- Modular frontend and backend architecture.

## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Model Serialization | Joblib |
| Backend | FastAPI |
| Frontend | Streamlit |
| API Testing | Swagger UI |
| Version Control | Git and GitHub |

## Project Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Frontend]
    B -->|HTTP REST API Request| C[FastAPI Backend]
    C --> D[Input Validation]
    D --> E[Data Preprocessing]
    E --> F[Trained ML Pipeline]
    F --> G[Churn Prediction]
    F --> H[Churn Probability]
    G --> I[API Response]
    H --> I
    I --> B
    B --> J[Display Prediction Results]

    style A fill:#dbeafe,stroke:#2563eb
    style B fill:#ffdddd,stroke:#ff4b4b
    style C fill:#d1fae5,stroke:#059669
    style F fill:#ede9fe,stroke:#7c3aed
    style J fill:#dcfce7,stroke:#16a34a
```

## Project Structure

```text
customer-churn-prediction/
│
├── app/
│   └── main.py
│
├── frontend/
│   ├── app.py
│   └── requirements.txt
│
├── model/
│   └── customer_churn_model.pkl
│
├── data/
│
├── notebooks/
│
├── screenshots/
│   └── dashboard.png
│
├── requirements.txt
├── .gitignore
└── README.md
```

## Machine Learning Workflow

```mermaid
flowchart TD
    A[Data Collection] --> B[Data Cleaning]
    B --> C[Exploratory Data Analysis]
    C --> D[Feature Engineering]
    D --> E[Data Preprocessing]
    E --> F[Model Training]
    F --> G[Model Evaluation]
    G --> H[Model Serialization]
    H --> I[FastAPI Integration]
    I --> J[Streamlit Integration]
    J --> K[Deployment]

    style A fill:#dbeafe,stroke:#2563eb
    style F fill:#ede9fe,stroke:#7c3aed
    style K fill:#dcfce7,stroke:#16a34a
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/customer-churn-prediction.git
```

### 2. Navigate to the Project Directory

```bash
cd customer-churn-prediction
```

### 3. Install Component Dependencies

Install backend and frontend dependencies separately. The backend manifest is
`requirements.txt`; `frontend/requirements.txt` contains only what the Streamlit
app needs.

For the backend, open a terminal at the project root:

```bash
python -m venv .venv-backend
.venv-backend\Scripts\activate
pip install -r requirements.txt
```

For the frontend, use a second terminal at the project root:

```bash
python -m venv .venv-frontend
.venv-frontend\Scripts\activate
pip install -r frontend/requirements.txt
```

**Note:** The scikit-learn version must match the version used during model training. This project uses scikit-learn 1.6.1.

## Running the Application

The application consists of two independent components:

- FastAPI Backend
- Streamlit Frontend

### 1. Start FastAPI Backend

Open the first terminal:

```bash
uvicorn app.main:app --reload
```

Backend URL:

http://127.0.0.1:8000

### 2. Access API Documentation

Open your browser:

http://127.0.0.1:8000/docs

### 3. Start Streamlit Frontend

In the frontend terminal:

```bash
streamlit run frontend/app.py
```

Frontend URL:

http://localhost:8501

**Important:** Keep the FastAPI backend running while using the Streamlit frontend.

## CI/CD to Render

The GitHub Actions workflow validates both Docker targets on pull requests and
pushes to `main`. After a successful push to `main`, it publishes the backend
image to Docker Hub as both `latest` and `sha-<commit>`, then triggers a Render
deploy of that exact commit-tagged image. Render deploys the frontend from
GitHub after the workflow checks pass.

### GitHub setup

Create a Docker Hub repository named `customer-churn-prediction-api` (public, or
configure a Docker Hub pull credential in Render). Add these GitHub Actions
repository secrets under **Settings → Secrets and variables → Actions**:

- `DOCKERHUB_USERNAME`: Docker Hub account name.
- `DOCKERHUB_TOKEN`: Docker Hub access token with permission to push images.
- `RENDER_BACKEND_DEPLOY_HOOK_URL`: deploy hook URL from the Render backend
  service's **Settings → Deploy Hook**.

### Render setup

1. Create a Render web service from **Existing Image** with
   `docker.io/<DOCKERHUB_USERNAME>/customer-churn-prediction-api:latest`.
   If the Docker Hub repository is private, add its read credential in Render.
2. Set the backend service's `PORT` environment variable to `8000` and its
   health check path to `/`. The backend image listens on port 8000.
3. In Render, create a Blueprint from this GitHub repository and select the
   `main` branch. [render.yaml](render.yaml) configures the GitHub-backed
   frontend service with the `frontend/` directory as its root. Set its
   prompted `API_URL` value to the backend's public URL ending in `/predict`,
   such as `https://your-api.onrender.com/predict`.

The backend image deploy hook sends Render a URL-encoded `imgURL` containing
the exact SHA tag, so Render deploys the image produced by that workflow run.

## Run with Docker

Install Docker Desktop (or Docker Engine with the Compose plugin), then run from the
repository root:

```bash
docker compose up --build
```

Open the dashboard at <http://localhost:8501>. The API docs are available locally at
<http://localhost:8000/docs>; the API port is bound to loopback and is not exposed
to other machines. The frontend connects to the API over the Compose network.

Stop the containers with:

```bash
docker compose down
```

## API Documentation

### POST /predict

Accepts customer information and returns a churn prediction with its probability.

**Example Response:**

```json
{
  "prediction": "Yes",
  "churn_probability": 0.75
}
```

*Illustrative response only.*

## Deployment Architecture

The Streamlit frontend and FastAPI backend run as separate Docker Compose
services. On AWS, host the containers behind an HTTPS ingress and keep the API
private; only the dashboard should be reachable from the internet.

```mermaid
flowchart TD
    A[End User] -->|HTTPS| B[AWS HTTPS Ingress]
    B --> C[Streamlit Container]
    C -->|Private Docker Network| D[FastAPI Container]
    D --> E[Machine Learning Model]
    E --> F[Prediction Response]
    F --> B

    style A fill:#dbeafe,stroke:#2563eb
    style B fill:#ffdddd,stroke:#ff4b4b
    style C fill:#d1fae5,stroke:#059669
    style E fill:#ede9fe,stroke:#7c3aed
```

### Recommended Deployment Platforms

| Component | Platform |
|---|---|
| Streamlit frontend and FastAPI backend | Docker Compose on an AWS container host |
| Public access | HTTPS ingress |
| Containerization | Docker |

## Future Improvements

- [ ] Add model evaluation visualizations.
- [ ] Implement model tracking using MLflow.
- [x] Add Docker containerization.
- [ ] Implement CI/CD using GitHub Actions.
- [ ] Add model monitoring and performance tracking.
- [ ] Develop an advanced customer analytics dashboard.
- [ ] Improve model performance through hyperparameter tuning.

## Learning Outcomes

This project demonstrates practical experience with:

- Machine Learning model development.
- Data preprocessing and classification.
- REST API development using FastAPI.
- Frontend integration using Streamlit.
- Model serialization and inference.
- End-to-end ML application development.
- Git and GitHub project management.
- ML application deployment.

## Author

**Vishal**

GitHub: https://github.com/Vishusing

---

<p align="center">
  If you find this project useful, consider giving it a ⭐ on GitHub!
</p>
