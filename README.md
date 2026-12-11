# Distributed Job Queue System

A distributed background job processing platform built with **FastAPI, Celery, Redis, PostgreSQL, and React**. It supports asynchronous task execution, retry handling, scheduled jobs, real-time status updates, CSV report generation, and worker monitoring.

## Features

- JWT-based user registration and authentication.
- Submit and manage background jobs.
- Asynchronous task execution using Celery.
- Redis message broker and result backend.
- PostgreSQL database with SQLAlchemy.
- Job status tracking: Pending, Queued, Running, Completed, Failed, Cancelled, Retrying.
- Configurable retry limits and exponential backoff.
- Scheduled job execution.
- CSV report generation and download.
- WebSocket-based job status notifications.
- Job filtering, statistics, and dashboard charts.
- Celery Flower worker monitoring.
- Docker Compose deployment.

## Tech Stack

| Layer          | Technologies              |
| -------------- | ------------------------- |
| Backend        | Python, FastAPI           |
| Database       | PostgreSQL                |
| ORM            | SQLAlchemy 2.0            |
| Migrations     | Alembic                   |
| Task Queue     | Celery                    |
| Message Broker | Redis                     |
| Real-time      | WebSockets, Redis Pub/Sub |
| Frontend       | React, Vite               |
| Charts         | Recharts                  |
| HTTP Client    | Axios                     |
| Monitoring     | Flower                    |
| Deployment     | Docker, Docker Compose    |

## Architecture
```css
flowchart TD
    A[React Frontend] --> B[FastAPI Backend]
    B --> C[PostgreSQL]
    B --> D[Redis Broker]
    D --> E[Celery Worker]
    E --> C
    E --> F[CSV Report Storage]
    B --> G[Redis Pub/Sub]
    G --> A
    E --> H[Flower Monitoring]
```

## Running Locally

### Prerequisites

- Docker Desktop
- Node.js and npm
- Python and uv (for local development)

### Start backend services
```
docker compose up --build -d
```

### Start frontend
```
cd frontend
npm install
npm run dev
```

## Service URLs

| Service               | URL                                                      |
| --------------------- | -------------------------------------------------------- |
| React Frontend        | [http://localhost:5173](http://localhost:5173)           |
| FastAPI API           | [http://localhost:8000](http://localhost:8000)           |
| Swagger Documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |
| Flower Monitoring     | [http://localhost:5555](http://localhost:5555)           |

## Example Tasks

1. Add two numbers asynchronously.
2. Multiply two numbers asynchronously.
3. Generate downloadable CSV reports.

## Engineering Concepts Demonstrated

- Distributed task processing
- Asynchronous APIs
- Message queues
- JWT authentication
- Database transaction management
- Retry mechanisms and failure handling
- Real-time communication
- Containerization
- Background worker monitoring

## Future Improvements

- Role-based access control
- Task priority enforcement
- Rate limiting
- Prometheus and Grafana metrics
- Automated tests and CI/CD
- Production deployment

## Author

Built as a backend engineering project to explore distributed systems and asynchronous job processing.
