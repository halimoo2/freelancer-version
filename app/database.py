"""
Database layer for the Rantilini Portfolio Backend
Handles data persistence, caching, and query optimization
"""

import sqlite3
import json
import asyncio
import aiosqlite
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging
from pathlib import Path

from app.models import ProjectEntry, AffiliateInstitution, ProjectEntryResponse, MediaContent, ExternalLink

logger = logging.getLogger(__name__)


class Database:
    """Database manager for portfolio data."""
    
    def __init__(self, database_url: str = "sqlite:///./portfolio.db"):
        self.database_url = database_url
        self.db_path = database_url.replace("sqlite:///", "")
        self.connection = None
        self._cache: Dict[str, Any] = {}
        self.cache_ttl = 300  # 5 minutes
        self.cache_timestamps: Dict[str, datetime] = {}
        
    async def initialize(self):
        """Initialize database tables and connections."""
        try:
            # Ensure database directory exists
            db_dir = Path(self.db_path).parent
            db_dir.mkdir(parents=True, exist_ok=True)
            
            # Create tables
            await self._create_tables()
            logger.info(f"Database initialized at {self.db_path}")
            
        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
    
    async def _create_tables(self):
        """Create database tables."""
        async with aiosqlite.connect(self.db_path) as db:
            # Projects table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    brief TEXT NOT NULL,
                    summary TEXT, -- JSON array of paragraphs
                    date_start TEXT NOT NULL,
                    date_end TEXT,
                    status TEXT NOT NULL DEFAULT 'completed',
                    priority INTEGER DEFAULT 0,
                    disciplines TEXT, -- JSON array
                    industries TEXT, -- JSON array
                    keywords TEXT, -- JSON array
                    thumbnail_url TEXT,
                    media TEXT, -- JSON array of media objects
                    affiliate_institutions TEXT, -- JSON array
                    skills TEXT, -- JSON object
                    external_links TEXT, -- JSON array
                    nda_required BOOLEAN DEFAULT FALSE,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            
            # Search index for full-text search
            await db.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS projects_fts USING fts5(
                    project_id,
                    title,
                    brief,
                    summary,
                    disciplines,
                    industries,
                    keywords,
                    content='projects',
                    content_rowid='rowid'
                )
            """)
            
            # Triggers to maintain FTS index
            await db.execute("""
                CREATE TRIGGER IF NOT EXISTS projects_fts_insert AFTER INSERT ON projects
                BEGIN
                    INSERT INTO projects_fts(
                        project_id, title, brief, summary, disciplines, industries, keywords
                    ) VALUES (
                        new.id, new.title, new.brief, new.summary,
                        new.disciplines, new.industries, new.keywords
                    );
                END
            """)
            
            await db.execute("""
                CREATE TRIGGER IF NOT EXISTS projects_fts_update AFTER UPDATE ON projects
                BEGIN
                    UPDATE projects_fts SET
                        title = new.title,
                        brief = new.brief,
                        summary = new.summary,
                        disciplines = new.disciplines,
                        industries = new.industries,
                        keywords = new.keywords
                    WHERE project_id = new.id;
                END
            """)
            
            await db.execute("""
                CREATE TRIGGER IF NOT EXISTS projects_fts_delete AFTER DELETE ON projects
                BEGIN
                    DELETE FROM projects_fts WHERE project_id = old.id;
                END
            """)
            
            # Indexes for better query performance
            await db.execute("CREATE INDEX IF NOT EXISTS idx_projects_nda ON projects(nda_required)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_projects_priority ON projects(priority DESC)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_projects_date_start ON projects(date_start DESC)")
            
            await db.commit()
    
    async def close(self):
        """Close database connections."""
        if self.connection:
            await self.connection.close()
            self.connection = None
        logger.info("Database connections closed")
    
    def _is_cache_valid(self, key: str) -> bool:
        """Check if cached data is still valid."""
        if key not in self._cache:
            return False
        
        if key not in self.cache_timestamps:
            return False
        
        elapsed = (datetime.utcnow() - self.cache_timestamps[key]).total_seconds()
        return elapsed < self.cache_ttl
    
    def _set_cache(self, key: str, value: Any):
        """Set cached data."""
        self._cache[key] = value
        self.cache_timestamps[key] = datetime.utcnow()
    
    def _get_cache(self, key: str) -> Optional[Any]:
        """Get cached data if valid."""
        if self._is_cache_valid(key):
            return self._cache[key]
        return None
    
    def _clear_cache(self, pattern: Optional[str] = None):
        """Clear cache entries matching pattern."""
        if pattern is None:
            self._cache.clear()
            self.cache_timestamps.clear()
        else:
            keys_to_remove = [k for k in self._cache.keys() if pattern in k]
            for key in keys_to_remove:
                del self._cache[key]
                if key in self.cache_timestamps:
                    del self.cache_timestamps[key]
    
    async def save_project(self, project: ProjectEntry) -> bool:
        """Save or update a project entry."""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                # Convert complex fields to JSON
                data = {
                    'id': project.id,
                    'title': project.title,
                    'brief': project.brief,
                    'summary': json.dumps(project.summary),
                    'date_start': project.date_start.isoformat(),
                    'date_end': project.date_end.isoformat() if project.date_end else None,
                    'status': project.status.value,
                    'priority': project.priority,
                    'disciplines': json.dumps(project.disciplines),
                    'industries': json.dumps(project.industries),
                    'keywords': json.dumps(project.keywords),
                    'thumbnail_url': project.thumbnail_url,
                    'media': json.dumps([m.dict() for m in project.media]),
                    'affiliate_institutions': json.dumps([i.dict() for i in project.affiliate_institutions]),
                    'skills': json.dumps(project.skills),
                    'external_links': json.dumps([l.dict() for l in project.external_links]),
                    'nda_required': project.nda_required,
                    'created_at': project.created_at.isoformat(),
                    'updated_at': datetime.utcnow().isoformat()
                }
                
                # Use INSERT OR REPLACE for upsert behavior
                await db.execute("""
                    INSERT OR REPLACE INTO projects (
                        id, title, brief, summary, date_start, date_end, status, priority,
                        disciplines, industries, keywords, thumbnail_url, media,
                        affiliate_institutions, skills, external_links, nda_required,
                        created_at, updated_at
                    ) VALUES (
                        :id, :title, :brief, :summary, :date_start, :date_end, :status, :priority,
                        :disciplines, :industries, :keywords, :thumbnail_url, :media,
                        :affiliate_institutions, :skills, :external_links, :nda_required,
                        :created_at, :updated_at
                    )
                """, data)
                
                await db.commit()
                
                # Clear related cache
                self._clear_cache("projects")
                
                logger.info(f"Saved project: {project.title}")
                return True
                
        except Exception as e:
            logger.error(f"Failed to save project {project.title}: {e}")
            return False
    
    async def get_project_by_id(self, project_id: str) -> Optional[ProjectEntry]:
        """Get a project by ID."""
        cache_key = f"project_{project_id}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                
                cursor = await db.execute(
                    "SELECT * FROM projects WHERE id = ?", (project_id,)
                )
                row = await cursor.fetchone()
                
                if not row:
                    return None
                
                project = self._row_to_project(row)
                self._set_cache(cache_key, project)
                return project
                
        except Exception as e:
            logger.error(f"Failed to get project {project_id}: {e}")
            return None
    
    async def get_projects(self, include_nda: bool = False, limit: int = 100, offset: int = 0) -> List[ProjectEntry]:
        """Get all projects with optional filtering."""
        cache_key = f"projects_nda{include_nda}_limit{limit}_offset{offset}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                
                if include_nda:
                    query = """
                        SELECT * FROM projects 
                        ORDER BY priority DESC, date_start DESC 
                        LIMIT ? OFFSET ?
                    """
                    params = (limit, offset)
                else:
                    query = """
                        SELECT * FROM projects 
                        WHERE nda_required = FALSE 
                        ORDER BY priority DESC, date_start DESC 
                        LIMIT ? OFFSET ?
                    """
                    params = (limit, offset)
                
                cursor = await db.execute(query, params)
                rows = await cursor.fetchall()
                
                projects = [self._row_to_project(row) for row in rows]
                self._set_cache(cache_key, projects)
                return projects
                
        except Exception as e:
            logger.error(f"Failed to get projects: {e}")
            return []
    
    async def search_projects(self, query: str, include_nda: bool = False) -> List[ProjectEntry]:
        """Search projects using full-text search."""
        cache_key = f"search_{hash(query)}_nda{include_nda}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                
                # Use FTS for text search
                if include_nda:
                    sql = """
                        SELECT p.* FROM projects p
                        JOIN projects_fts fts ON p.id = fts.project_id
                        WHERE projects_fts MATCH ?
                        ORDER BY bm25(projects_fts), p.priority DESC, p.date_start DESC
                    """
                    params = (query,)
                else:
                    sql = """
                        SELECT p.* FROM projects p
                        JOIN projects_fts fts ON p.id = fts.project_id
                        WHERE projects_fts MATCH ? AND p.nda_required = FALSE
                        ORDER BY bm25(projects_fts), p.priority DESC, p.date_start DESC
                    """
                    params = (query,)
                
                cursor = await db.execute(sql, params)
                rows = await cursor.fetchall()
                
                projects = [self._row_to_project(row) for row in rows]
                self._set_cache(cache_key, projects)
                return projects
                
        except Exception as e:
            logger.error(f"Failed to search projects: {e}")
            return []
    
    async def filter_projects(self, disciplines: Optional[List[str]] = None,
                            industries: Optional[List[str]] = None,
                            include_nda: bool = False) -> List[ProjectEntry]:
        """Filter projects by disciplines and industries."""
        cache_key = f"filter_{hash(str(disciplines))}{hash(str(industries))}_nda{include_nda}"
        cached = self._get_cache(cache_key)
        if cached:
            return cached
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                
                # Build dynamic query
                conditions = []
                params = []
                
                if not include_nda:
                    conditions.append("nda_required = FALSE")
                
                if disciplines:
                    # Use JSON functions to check if any discipline matches
                    discipline_conditions = []
                    for discipline in disciplines:
                        discipline_conditions.append("disciplines LIKE ?")
                        params.append(f'%"{discipline}"%')
                    if discipline_conditions:
                        conditions.append(f"({' OR '.join(discipline_conditions)})")
                
                if industries:
                    # Use JSON functions to check if any industry matches
                    industry_conditions = []
                    for industry in industries:
                        industry_conditions.append("industries LIKE ?")
                        params.append(f'%"{industry}"%')
                    if industry_conditions:
                        conditions.append(f"({' OR '.join(industry_conditions)})")
                
                where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
                
                query = f"""
                    SELECT * FROM projects 
                    {where_clause}
                    ORDER BY priority DESC, date_start DESC
                """
                
                cursor = await db.execute(query, params)
                rows = await cursor.fetchall()
                
                projects = [self._row_to_project(row) for row in rows]
                self._set_cache(cache_key, projects)
                return projects
                
        except Exception as e:
            logger.error(f"Failed to filter projects: {e}")
            return []
    
    async def get_project_count(self, include_nda: bool = False) -> int:
        """Get total number of projects."""
        try:
            async with aiosqlite.connect(self.db_path) as db:
                if include_nda:
                    cursor = await db.execute("SELECT COUNT(*) FROM projects")
                else:
                    cursor = await db.execute("SELECT COUNT(*) FROM projects WHERE nda_required = FALSE")
                
                result = await cursor.fetchone()
                return result[0] if result else 0
                
        except Exception as e:
            logger.error(f"Failed to get project count: {e}")
            return 0
    
    def _row_to_project(self, row: aiosqlite.Row) -> ProjectEntry:
        """Convert database row to ProjectEntry object."""
        from datetime import datetime, date
        
        # Parse JSON fields
        summary = json.loads(row['summary']) if row['summary'] else []
        disciplines = json.loads(row['disciplines']) if row['disciplines'] else []
        industries = json.loads(row['industries']) if row['industries'] else []
        keywords = json.loads(row['keywords']) if row['keywords'] else []
        media = [MediaContent(**m) for m in json.loads(row['media'])] if row['media'] else []
        affiliate_institutions = [AffiliateInstitution(**i) for i in json.loads(row['affiliate_institutions'])] if row['affiliate_institutions'] else []
        skills = json.loads(row['skills']) if row['skills'] else {}
        external_links = [ExternalLink(**l) for l in json.loads(row['external_links'])] if row['external_links'] else []
        
        return ProjectEntry(
            id=row['id'],
            title=row['title'],
            brief=row['brief'],
            summary=summary,
            date_start=datetime.fromisoformat(row['date_start']).date(),
            date_end=datetime.fromisoformat(row['date_end']).date() if row['date_end'] else None,
            status=row['status'],
            priority=row['priority'],
            disciplines=disciplines,
            industries=industries,
            keywords=keywords,
            thumbnail_url=row['thumbnail_url'],
            media=media,
            affiliate_institutions=affiliate_institutions,
            skills=skills,
            external_links=external_links,
            nda_required=bool(row['nda_required']),
            created_at=datetime.fromisoformat(row['created_at']),
            updated_at=datetime.fromisoformat(row['updated_at'])
        )
