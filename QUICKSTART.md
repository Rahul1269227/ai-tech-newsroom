# 🚀 Quick Start Guide

Get your AI Tech Newsroom up and running in minutes!

## Prerequisites

- Docker & Docker Compose installed
- NewsAPI key (free at https://newsapi.org)
- Your Azure OpenAI credentials (already configured)

## Step 1: Configuration

```bash
# Navigate to project directory
cd ai-tech-newsroom

# Copy environment template
cp .env.example .env

# Edit .env file
# Add your NewsAPI key:
# NEWS_API_KEY=your_key_from_newsapi.org
```

Your Azure OpenAI is already configured with:
- Endpoint: https://your-azure-openai-endpoint.openai.azure.com/
- Deployment: gpt-5
- API Key: Already set in .env

## Step 2: Start Everything with Docker

```bash
# Start all services (frontend, backend, database, redis, weaviate)
docker-compose up -d

# Check if all services are running
docker-compose ps

# View logs
docker-compose logs -f
```

## Step 3: Access Your Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

## Step 4: Test the API

```bash
# Health check
curl http://localhost:8000/api/health

# Database health
curl http://localhost:8000/api/health/db

# Get articles (will be empty initially)
curl http://localhost:8000/api/articles/

# Trigger search agent (uses the ADMIN_API_KEY value from .env)
curl -X POST http://localhost:8000/api/agents/search -H "X-API-Key: $ADMIN_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"category": "AI"}'
```

## Step 5: Train the Humanizer Agent

Add your writing samples to train the humanizer on your style:

```bash
# Create samples directory if not exists
mkdir -p backend/training/style_samples

# Add your articles (20-30 recommended)
# Copy your best articles as .txt or .md files
cp ~/my-article-1.md backend/training/style_samples/
cp ~/my-article-2.md backend/training/style_samples/
# ... add 20-30 samples
```

## Step 6: Generate Your First Article

```bash
# Trigger the complete workflow
curl -X POST http://localhost:8000/api/agents/workflow/daily -H "X-API-Key: $ADMIN_API_KEY"

# Check workflow status
curl http://localhost:8000/api/agents/stats -H "X-API-Key: $ADMIN_API_KEY"
```

## Development Mode (Without Docker)

### Backend Only

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start database services only
docker-compose up -d postgres redis weaviate

# Update DATABASE_URL in .env to:
# DATABASE_URL=postgresql://newsroom:newsroom_password@localhost:5432/newsroom_db

# Run backend
python -m uvicorn api.main:app --reload --port 8000
```

### Frontend Only

```bash
cd frontend

# Install dependencies
npm install

# Create .env.local
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local

# Run frontend
npm run dev
```

## Troubleshooting

### Port Already in Use

```bash
# Check what's using port 3000, 8000, 5432, etc.
lsof -i :3000
lsof -i :8000

# Stop conflicting services or change ports in docker-compose.yml
```

### Database Connection Error

```bash
# Ensure PostgreSQL is running
docker-compose ps postgres

# Reset database
docker-compose down -v
docker-compose up -d postgres

# Check logs
docker-compose logs postgres
```

### Backend Import Errors

```bash
# Make sure you're in the backend directory
cd backend

# Reinstall dependencies
pip install -r requirements.txt

# Or rebuild Docker container
docker-compose up -d --build backend
```

### Frontend Build Errors

```bash
cd frontend

# Clear cache and reinstall
rm -rf node_modules .next
npm install
npm run dev
```

## What's Next?

1. **Get API Keys**: Sign up for NewsAPI (required for trending topics)
2. **Add Writing Samples**: Train the humanizer agent on your style
3. **Set Up Cron**: Schedule daily article generation
4. **Customize Frontend**: Edit `frontend/app/page.tsx` for your design
5. **Deploy**: Follow deployment guide in README.md

## Useful Commands

```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Restart a service
docker-compose restart backend

# Stop all services
docker-compose down

# Stop and remove volumes (reset database)
docker-compose down -v

# Rebuild and restart
docker-compose up -d --build
```

## API Endpoints Overview

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/articles/` | GET | List all articles |
| `/api/articles/{id}` | GET | Get article by ID |
| `/api/articles/slug/{slug}` | GET | Get article by slug |
| `/api/agents/search` | POST | Trigger search agent |
| `/api/agents/write` | POST | Trigger writer agent |
| `/api/agents/workflow/daily` | POST | Run full workflow |

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `AZURE_OPENAI_API_KEY` | ✅ | Your Azure OpenAI key |
| `NEWS_API_KEY` | ✅ | NewsAPI key |
| `DATABASE_URL` | ✅ | PostgreSQL connection string |
| `REDDIT_CLIENT_ID` | ❌ | Reddit API (optional) |
| `AMAZON_ASSOCIATE_TAG` | ❌ | Amazon affiliate tag |

## Getting Help

- 📖 Full documentation in `README.md`
- 🐛 Issues: Create a GitHub issue
- 💬 Questions: Check the docs/ folder

---

**Ready to build? Start with `docker-compose up -d` and visit http://localhost:3000!** 🎉
