# Semantic Search Tool

This project implements a **full-stack semantic search engine** that allows users to:
- Input any public webpage URL.
- Enter a search query.
- Retrieve the **most relevant content chunks** from the page.
- View results with **word count, token count, match percentage**, and toggle between **Clean Text** and **Raw HTML** views.

---

## 🚀 Features
- Web scraping with BeautifulSoup.
- Content chunking by token size (max 500 tokens).
- Embedding generation with `all-MiniLM-L6-v2`.
- Vector similarity search using Weaviate.
- Frontend interface with:
  - Website URL + query input.
  - Top-k relevant snippets with scores.
  - Word count, token count, match % badges.
  - Modal with **Clean Text** and **Raw HTML** views.
- Syntax highlighting for HTML (Prism.js).
- Color-coded similarity badges (green, yellow, red).

---

## 📂 Project Structure
fullstack-semantic-search-assignment/
│── backend/
│ ├── .venv   #Virtual Environment
│ ├── main.py # FastAPI app
│ ├── requirements.txt # Python dependencies
│
│── frontend/
│ ├── src/
│ │ ├── App.jsx # React frontend
│ │ └── styles.css # UI styling
│ ├── package.json # Node dependencies
│ └── vite.config.js # Vite config
│
│── README.md # This file

---

## ⚙️ Prerequisites
- **Python 3.9+**
- **Node.js 18+** and npm/yarn
- **Weaviate** (local via Docker or cloud)
- **Git**

---

## 🔧 Backend Setup (FastAPI)

- mkdir backend && cd backend
- python -m venv .venv
- source .venv/bin/activate   # Linux/Mac
- .venv\Scripts\activate      # Windows PowerShell
- pip install -r requirements.txt
- uvicorn main:app --reload --port 8000
- Runs at: http://127.0.0.1:8000
- Health Check: http://127.0.0.1:8000/health  → returns {"status": "ok"}

## 🎨 Frontend Setup (React + Vite)

- mkdir frontend && cd frontend
- npm create vite@latest . -- --template react   # When prompted about experimental rolldown: choose "No" 
- npm install
- npm run dev
- Runs at: http://localhost:5173

## 🗄️ Vector Database Setup (Weaviate)
  - **Weaviate** (tested with `semitechnologies/weaviate:latest` Docker image)
  - **Weaviate Python Client v3.x**

## Option 1: Run via Docker

docker run -d -p 8080:8080 \
  -e AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=true \
  semitechnologies/weaviate:latest

## Option 2: Use Weaviate Cloud (WCS)

Sign up at weaviate.io
Get your cluster URL and API key.
Update main.py:

client = weaviate.Client(
    url="YOUR-WEAVIATE-URL",
    auth_client_secret=weaviate.AuthApiKey(api_key="YOUR-API-KEY")
)

---

## ▶️ Running the Project

- Start Weaviate (local or cloud).
- Start backend (uvicorn).
- Start frontend (npm run dev).
- Open http://localhost:5173 in browser.

## ✅ Submission Checklist

- Complete source code (frontend + backend).
- README.md with setup instructions.
- Prerequisites and dependencies.
- Vector database configuration.
- Instructions for running locally.

---

## 📜 License

- This project is for educational and assessment purposes only.

---

## ✅ You can save this into a file named `README.md` in your project root.  

Do you want me to also include **screenshots and example outputs** (like your search results UI) in the README for a more professional submission? ​:contentReference[oaicite:0]{index=0}​

---

## Screenshots and Demo
- ![alt text](image.png)
- ![alt text](image-1.png)
- ![alt text](image-2.png)