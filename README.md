# Autonomous Browser Agent 🚀

An AI-powered browser automation agent that can search, click, fill forms, scrape data, and complete tasks autonomously.

## Features

- 🤖 AI-powered task execution
- 🌐 Real-time browser automation
- 📊 Beautiful dashboard with live monitoring
- 🎯 Task history and analytics
- 🔄 WebSocket-based real-time updates

## Tech Stack

- **Frontend**: React, Tailwind CSS, Vite
- **Backend**: Python, FastAPI, Playwright
- **AI**: OpenAI/Gemini API
- **Real-time**: WebSocket

## Setup

### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

Create a `.env` file in the backend directory:
```
OPENAI_API_KEY=your_openai_api_key
GEMINI_API_KEY=your_gemini_api_key
```

