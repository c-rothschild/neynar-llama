# Neynar RAG Assistant

A conversational AI assistant built with LlamaIndex that provides intelligent responses about Neynar, Farcaster Frames, and protocol development. Features a modern web interface with Farcaster's signature purple and white color scheme.

## 🏗️ Architecture

- **Backend**: Python FastAPI server with LlamaIndex RAG agent
- **Frontend**: Next.js TypeScript application with Tailwind CSS
- **Containerized**: Docker containers for easy deployment
- **Future-ready**: Designed to be converted into a Farcaster Frame

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API key
- Neynar API key (optional, for frontend features)

### 1. Environment Setup

```bash
# Copy environment template
cp env.example .env

# Edit .env with your API keys
# OPENAI_API_KEY=your_openai_api_key_here
# NEYNAR_API_KEY=your_neynar_api_key_here
```

### 2. Build and Run with Docker

```bash
# Build and start all services
docker-compose up --build

# Or run in detached mode
docker-compose up --build -d
```

### 3. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## 🛠️ Development

### Backend Development

```bash
cd backend

# Install dependencies
uv pip install -r pyproject.toml

# Run the API server
python api.py

# Or run the CLI agent
python neynar_rag_agent.py chat
```

### Frontend Development

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### Ingest Documentation

```bash
# Build the knowledge base from Neynar docs
cd backend
python neynar_rag_agent.py ingest
```

## 📁 Project Structure

```
neynar-llama/
├── backend/                 # Python FastAPI backend
│   ├── neynar_rag_agent.py  # Main RAG agent
│   ├── api.py              # FastAPI server
│   ├── storage/            # Vector index storage
│   └── Dockerfile
├── frontend/               # Next.js frontend
│   ├── src/
│   │   ├── app/           # Next.js app router
│   │   └── components/    # React components
│   └── Dockerfile
├── docker-compose.yml      # Container orchestration
└── README.md
```

## 🎨 Features

### Chat Interface
- Modern, responsive design with Farcaster branding
- Real-time message streaming
- Source citations for transparency
- Thinking process visualization
- Mobile-optimized interface

### RAG Capabilities
- Knowledge base from official Neynar documentation
- Intelligent retrieval of relevant information
- Support for Farcaster Frames development
- Vibecode tools for Next.js project scaffolding

### API Endpoints
- `POST /chat` - Main chat endpoint
- `GET /health` - Health check
- `GET /` - API information

## 🔧 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI API key for LLM | Yes |
| `NEYNAR_API_KEY` | Neynar API key | No |
| `BACKEND_URL` | Backend API URL | No |
| `NEYNAR_RAG_PERSIST` | Storage directory path | No |

### Customization

- **Colors**: Modify `frontend/tailwind.config.ts` for theme changes
- **Sources**: Update `DOC_URLS` in `backend/neynar_rag_agent.py`
- **Tools**: Add new tools in the `make_tools()` function

## 🚀 Deployment

### Vercel Deployment (Frontend)

1. Connect your repository to Vercel
2. Set environment variables in Vercel dashboard
3. Deploy automatically on push to main

### Backend Deployment

The backend can be deployed to any container platform:
- Railway
- Render
- Google Cloud Run
- AWS ECS

## 🔮 Future: Farcaster Frame

This application is designed to be easily converted into a Farcaster Frame:

1. **Frame Meta Tags**: Already supported in the vibecode tools
2. **Responsive Design**: Mobile-optimized interface
3. **Interactive Elements**: Button-based interactions
4. **State Management**: Session-based conversations

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test with Docker
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🆘 Support

- Check the [API documentation](http://localhost:8000/docs) when running locally
- Review the [Neynar documentation](https://docs.neynar.com) for protocol details
- Open an issue for bugs or feature requests
