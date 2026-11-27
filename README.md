GAW Learning Hub - Final Project Setup & Execution Guide
Minimum System Specifications
Operating System: Linux (Fedora, Ubuntu), macOS, or Windows 10/11 (via Docker Desktop or WSL2)

CPU: 2.0 GHz Dual-Core processor minimum (Quad-Core recommended for AI model inference)

RAM: 8 GB minimum (16 GB recommended for smooth execution of Ollama LLM models)

Storage: 10 GB available disk space (for container images, database persistence, and AI model weights)

Software Dependencies:

Docker Desktop (or Podman with podman-compose)

Python 3.12+ (Only required for non-containerized local setup)

Quick Start (Automated Docker / Podman Setup)
The entire application stack—Flask Web Application, MySQL 8.0, ChromaDB vector store, and Ollama AI Engine—is pre-configured to launch automatically with zero manual database or model setup required.

1. Extract the Archive & Navigate to Directory
Unzip final_project.zip and open a terminal inside the project root:

Bash
cd final_project
2. Launch the Automated Container Stack
Run the following command to build and launch all containers in the background:

Bash
# Using Docker Compose:
docker compose up --build -d

# Using Podman Compose (Fedora native):
podman-compose up --build -d
What happens automatically on boot:
MySQL Container (db): Boots MySQL 8.0 and automatically imports the database schema and sample data from gawlearning.sql.

ChromaDB Container (chromadb): Starts the HTTP vector database service on port 8000.

Ollama Container (ollama): Starts the local LLM server on port 11434.

Model Initialization (ollama-pull-models): Automatically downloads the llama3.2 and nomic-embed-text models into the Ollama container volume.

Flask Web Application (web): Starts Gunicorn on port 5000 after dependent services are initialized.

3. Access the Application
Open your web browser and visit:

Plaintext
http://localhost:5000
(or [http://127.0.0.1:5000](http://127.0.0.1:5000))

Application Verification & Usage
AI Chatbot & RAG Integration
Navigating to the AI Chatbot sidebar allows asking questions based on indexed PDF books.

PDF uploads in the Admin Panel automatically trigger text extraction, vector chunking via nomic-embed-text, and indexing into ChromaDB and MySQL.

File Uploads & Local Fallback
If AWS S3 environment keys are not configured, the app automatically switches to the built-in local file storage fallback in uploads/books/ and uploads/covers/.

Book categories
Admins can enter comma-separated categories when creating or editing a book. Existing categories are reused, and new ones are added automatically. The Books page filters the catalog by category, and each book's categories link back to the filtered catalog.

Shutting Down the Stack
To stop all services and preserve data volumes:

Bash
docker compose down
# or: podman-compose down
To stop all services and clear database volumes completely:

Bash
docker compose down -v
# or: podman-compose down -v