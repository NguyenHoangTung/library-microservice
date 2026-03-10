# Library Microservice Architecture

This is a production-ready Library Microservice application built with **FastAPI**, **PostgreSQL**, **Redis**, and **Apache Kafka**.

## 🏗 System Architecture

The project consists of three main microservices running inside a Docker Compose network:

1.  **API Gateway** (`:8001`): The single entry point for clients. It aggregates data from the backend services using resilient HTTP requests (`httpx` + `tenacity`) and provides strict JWT-based Authentication.
2.  **Book Service** (`:8000`): Manages book metadata (Title, Author, Published Date). It uses **PostgreSQL** through `asyncpg` for persistent storage and **Alembic** for schema migrations.
3.  **Inventory Service** (`:8002`): Manages the stock and reservation of books. It utilizes **Redis** for blazingly fast atomic stock operations (mitigating Race Conditions via Lua Scripts) and acts as a Kafka Consumer to initialize stocks.

## 🚀 Key Features Built (Production-Ready Refactoring)

*   **Resilience**: Circuit Breaker & Retry mechanisms via `tenacity` in the API Gateway.
*   **Performance & Concurrency**: Complete transition to `asyncio` across the board (`aiosqlite` -> `asyncpg` -> `aiokafka`). Race Conditions handled with Lua inside Redis.
*   **Security**: Centralized Config management via `pydantic-settings` and JWT Middleware guarding API Endpoints.
*   **Event-Driven Architecture (EDA)**: Fully decoupled inter-service communication. Book Service publishes `BookCreated` events to **Apache Kafka**. Inventory Service listens asynchronously.
*   **Observability**: Centralized JSON-format logging spanning across services chained via a single `X-Correlation-ID` Trace ID.

## 🛠 Prerequisites

*   Docker & Docker Compose

## 🚀 Setup & Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/NguyenHoangTung/library-microservice.git
   cd library-microservice
   ```

2. Start the infrastructure (Kafka, Zookeeper, PostgreSQL, Redis, Backend Services):
   ```bash
   docker-compose up -d --build
   ```

## 🧪 Testing

1. **Generate a Dev JWT Token:**
   Run the token script inside `backend/gateway` to get a valid token.
   ```bash
   python backend/gateway/generate_token.py
   ```

2. **Create a Book (Book Service):**
   ```bash
   # POST http://localhost:8000/books/
   {
       "title": "Clean Architecture",
       "author": "Robert C. Martin",
       "published_date": "2017-09-10T00:00:00Z"
   }
   ```
   *Note: Creating a book automatically triggers a Kafka Event creating a record in Inventory.*

3. **Get Product Details (API Gateway):**
   Add `Authorization: Bearer <your-token>` header:
   ```bash
   # GET http://localhost:8001/product-details/{book_id}
   ```
   The response will synchronously aggregate Book Info & Stock (Initialized to 0) together.
