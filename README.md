# Rantilini Portfolio Website

A secure, full-stack portfolio website with NDA-gated content access, built with FastAPI backend and vanilla JavaScript frontend.

## 🌟 Features

- **Interactive Portfolio Grid**: Responsive project display with filtering and search
- **NDA-Protected Content**: Secure authentication system for confidential projects
- **Project Detail Views**: Rich, detailed project information with media support
- **Advanced Filtering**: Filter by disciplines, industries, institutions, and keywords
- **Rate-Limited Authentication**: Brute-force protection with IP-based lockouts
- **Responsive Design**: Mobile-first design that works on all devices
- **Dark/Light Theme**: Toggle between themes with persistent preference
- **RESTful API**: Well-documented JSON API for all operations
- **Performance Optimized**: <200ms response times with intelligent caching
- **Docker Ready**: Containerized for easy deployment to any platform

## 🚀 Quick Start

### Local Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd rantilini-portfolio
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Run the application**
   ```bash
   python main.py
   ```

5. **Access the application**
   - Frontend: http://localhost:8080
   - API Documentation: http://localhost:8080/api/docs
   - Health Check: http://localhost:8080/api/health

### Docker Development

1. **Build and run with Docker Compose**
   ```bash
   docker-compose up --build
   ```

2. **Access the application**
   - Frontend: http://localhost:8080
   - API: http://localhost:8080/api/

## 🏗️ Architecture

### Backend (FastAPI)

```
app/
├── models.py          # Pydantic data models
├── database.py        # SQLite database layer with FTS
├── auth.py           # JWT & NDA authentication
├── services.py       # Business logic services
├── config.py         # Environment configuration
└── routes/
    ├── entries.py    # Project API endpoints
    ├── auth.py       # Authentication endpoints
    └── health.py     # Health monitoring
```

### Frontend (Vanilla JavaScript)

- `index.html` - Main portfolio page
- `styles.css` - Responsive styling with CSS variables
- `nda-system.js` - NDA authentication system
- `project-detail-system.js` - Project detail modals

### Database Schema

- **Projects**: Complete project information with FTS indexing
- **SQLite with FTS5**: Full-text search capabilities
- **JSON Fields**: Flexible storage for complex data structures

## 🔐 Security Features

### NDA Authentication
- **Bcrypt Hashing**: Secure password hashing for NDA codes
- **JWT Tokens**: Stateless authentication with expiration
- **Rate Limiting**: Prevents brute-force attacks
- **IP Lockouts**: Temporary bans for repeated failures
- **Session Management**: Secure token lifecycle

### Security Headers
- HTTPS enforcement in production
- CORS configuration
- Trusted host middleware
- Input validation and sanitization

## 📊 API Documentation

### Core Endpoints

#### Get Project Entries
```http
GET /api/entries
```

**Query Parameters:**
- `disciplines[]`: Filter by disciplines
- `industries[]`: Filter by industries  
- `keywords`: Search keywords
- `nda_code`: NDA access code (alternative to JWT)
- `limit`: Maximum results (default: 50, max: 100)
- `offset`: Pagination offset

**Response:**
```json
{
  "entries": [...],
  "total_count": 25,
  "filtered_count": 10,
  "has_more": false,
  "filters_applied": {...}
}
```

#### Get Project Details
```http
GET /api/entries/{id}
```

**Headers:**
- `Authorization: Bearer <jwt_token>` (for NDA projects)

**Response:** Complete project information including media, institutions, and links.

#### NDA Authentication
```http
POST /api/auth/nda
```

**Request:**
```json
{
  "code": "123456"
}
```

**Response:**
```json
{
  "success": true,
  "message": "NDA authentication successful",
  "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "expires_at": "2025-08-04T22:03:27.830Z"
}
```

#### Health Check
```http
GET /api/health
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2025-08-03T22:03:27.830Z",
  "version": "1.0.0",
  "uptime_seconds": 3600,
  "database_status": "healthy",
  "cache_status": "healthy"
}
```

### Error Handling

All errors follow a consistent format:
```json
{
  "error": "error_code",
  "message": "Human readable message",
  "details": {...},
  "timestamp": "2025-08-03T22:03:27.830Z"
}
```

## 🎨 Frontend Integration

### NDA System Usage

```javascript
// Check authentication status
const isAuthenticated = window.ndaSystem.isAuthenticated;

// Open NDA modal
window.ndaSystem.openModal();

// Reset session
await window.ndaSystem.reset();
```

### Project Detail System

```javascript
// Open project detail
window.projectDetailSystem.openProjectDetail(cardElement);

// Get project data
const project = await window.projectDetailSystem.fetchProjectById('project-id');
```

### Filtering Integration

The frontend automatically integrates with the backend API for filtering. Project cards include data attributes that match the API filter parameters.

## 🚀 Deployment

### Hugging Face Spaces

1. **Create a new Space**
   - Choose "Docker" as the SDK
   - Set visibility to public or private

2. **Push your code**
   ```bash
   git remote add hf https://huggingface.co/spaces/your-username/portfolio
   git push hf main
   ```

3. **Configure environment variables** in the Space settings:
   ```
   SECRET_KEY=your-production-secret-key
   NDA_CODES={"123456": "$2b$12$..."}
   ENVIRONMENT=production
   ```

4. **The Space will automatically build and deploy**

### Docker Deployment

1. **Build the image**
   ```bash
   docker build -t rantilini-portfolio .
   ```

2. **Run the container**
   ```bash
   docker run -p 8080:7860 \
     -e SECRET_KEY=your-secret-key \
     -e NDA_CODES='{"123456": "$2b$12$..."}' \
     rantilini-portfolio
   ```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | JWT signing key | `dev-secret-key-change-in-production` |
| `NDA_CODES` | JSON map of codes to bcrypt hashes | `{"123456": "..."}` |
| `DEBUG` | Enable debug mode | `false` |
| `HOST` | Server host | `0.0.0.0` |
| `PORT` | Server port | `8080` |
| `DATABASE_URL` | SQLite database URL | `sqlite:///./portfolio.db` |
| `CORS_ORIGINS` | Allowed CORS origins | `["*"]` |
| `RATE_LIMIT_ATTEMPTS` | Max NDA attempts | `5` |
| `RATE_LIMIT_WINDOW` | Rate limit window (seconds) | `300` |
| `RATE_LIMIT_LOCKOUT` | Lockout duration (seconds) | `900` |

## 🔧 Configuration

### Adding New NDA Codes

1. **Generate bcrypt hash**
   ```bash
   python -c "from app.auth import generate_nda_codes; print(generate_nda_codes(['your-new-code']))"
   ```

2. **Update environment variable**
   ```json
   {
     "123456": "$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhM1/LeIgFrLJ2.R8SBo.S",
     "your-new-code": "$2b$12$..."
   }
   ```

### Adding New Projects

Projects are automatically loaded from the database. To add new projects:

1. **Create project data** (JSON format matching the ProjectEntry model)
2. **Use the API** to create projects programmatically
3. **Add to sample data** in `app/services.py` for development

### Customizing Filters

Filter options are automatically generated from project data:
- **Disciplines**: Extracted from all projects
- **Industries**: Extracted from all projects  
- **Institutions**: Extracted from affiliated institutions

## 📈 Performance

### Response Time Targets
- **API Endpoints**: <200ms for up to 100 entries
- **Database Queries**: Optimized with indexes and FTS
- **Frontend Loading**: <3s initial load, <1s subsequent navigation

### Caching Strategy
- **In-Memory Cache**: 5-minute TTL for frequently accessed data
- **Browser Cache**: Static assets cached with appropriate headers
- **API Cache**: Intelligent cache invalidation on updates

### Monitoring

- **Health Endpoints**: `/api/health`, `/api/health/ready`, `/api/health/live`
- **Structured Logging**: JSON-formatted logs for production
- **Error Tracking**: Comprehensive error handling and reporting

## 🧪 Testing

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/

# Run with coverage
pytest --cov=app tests/
```

### API Testing

```bash
# Test health endpoint
curl http://localhost:8080/api/health

# Test entries endpoint
curl http://localhost:8080/api/entries

# Test NDA authentication
curl -X POST http://localhost:8080/api/auth/nda \
  -H "Content-Type: application/json" \
  -d '{"code": "123456"}'
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Ensure all tests pass
6. Submit a pull request

## 📄 License

This project is private and proprietary. All rights reserved.

## 🆘 Support

For technical support or questions:
- Check the API documentation at `/api/docs`
- Review the logs for error details
- Ensure all environment variables are properly set
- Verify database connectivity and permissions

For deployment issues:
- Check Docker container logs
- Verify environment variables in deployment platform
- Test health endpoints for service status
- Monitor response times and error rates
