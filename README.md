# Doc Reflection Agent 🦜🕸️

A RAG-based PDF chatbot application built with LangGraph, FastAPI, and React. Upload PDFs and chat with an AI assistant that answers questions using document context.

![App Screenshot](static/app.png)

## Features

- PDF upload with drag & drop
- Interactive chat interface
- RAG-powered question answering
- Pinecone vector storage
- Modern Material-UI interface

## Quick Start

### Backend Setup

```bash
cd backend
uv sync  # or: pip install -r requirements.txt

# Create .env file with:
# OPENAI_API_KEY=your_key
# PINECONE_API_KEY=your_key
# PINECONE_INDEX_NAME=doc-reflexion (optional)

uvicorn app:app --reload
```

### Frontend Setup

```bash
cd client
pnpm install
pnpm run dev
```

Visit `http://localhost:3000` to use the application.

## Tech Stack

- **Backend**: FastAPI, LangChain, LangGraph, Pinecone
- **Frontend**: React, TypeScript, Material-UI, Rsbuild
- **AI**: OpenAI GPT-4o-mini, text-embedding-3-small

## Usage

1. Upload a PDF file
2. Wait for processing confirmation
3. Ask questions about the document content
4. Chat with context-aware responses
