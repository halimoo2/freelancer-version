"""
Data models for the Rantilini Portfolio Backend
Defines the structure for projects, institutions, and API requests/responses
"""

from pydantic import BaseModel, Field, HttpUrl, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime, date
from enum import Enum
import uuid


class ProjectStatus(str, Enum):
    """Project status enumeration."""
    COMPLETED = "completed"
    IN_PROGRESS = "in_progress"
    PLANNED = "planned"
    ON_HOLD = "on_hold"


class MediaType(str, Enum):
    """Media content type enumeration."""
    IMAGE = "image"
    VIDEO = "video"
    EMBED = "embed"
    THREE_D = "3d"


class LinkType(str, Enum):
    """External link type enumeration."""
    GITHUB = "github"
    DEMO = "demo"
    PUBLICATION = "publication"
    WEBSITE = "website"
    OTHER = "other"


class MediaContent(BaseModel):
    """Media content model for project media assets."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: MediaType
    url: str = Field(..., description="URL to the media content")
    title: Optional[str] = Field(None, description="Media title or caption")
    description: Optional[str] = Field(None, description="Media description")
    thumbnail_url: Optional[str] = Field(None, description="Thumbnail URL for videos/3D models")
    alt_text: Optional[str] = Field(None, description="Alternative text for accessibility")
    
    @validator('url')
    def validate_url(cls, v):
        """Validate URL format."""
        if not v:
            raise ValueError("URL cannot be empty")
        return v


class ExternalLink(BaseModel):
    """External link model for project resources."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: LinkType
    title: str = Field(..., description="Link title")
    description: Optional[str] = Field(None, description="Link description")
    url: str = Field(..., description="External URL")
    icon: Optional[str] = Field(None, description="Icon class or URL")
    
    @validator('url')
    def validate_url(cls, v):
        """Validate URL format."""
        if not v:
            raise ValueError("URL cannot be empty")
        return v


class AffiliateInstitution(BaseModel):
    """Affiliate institution model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(..., description="Institution name")
    logo_url: Optional[str] = Field(None, description="Institution logo URL")
    website_url: Optional[str] = Field(None, description="Institution website URL")
    location: Optional[str] = Field(None, description="Institution location")
    country: Optional[str] = Field(None, description="Country name")
    country_flag_url: Optional[str] = Field(None, description="Country flag URL")
    description: Optional[str] = Field(None, description="Institution description")
    
    @validator('website_url', 'logo_url', 'country_flag_url')
    def validate_urls(cls, v):
        """Validate URL formats."""
        if v and not v.strip():
            return None
        return v


class ProjectEntry(BaseModel):
    """Complete project entry model."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = Field(..., description="Project title")
    brief: str = Field(..., description="Brief project description")
    summary: List[str] = Field(default=[], description="Detailed project summary paragraphs")
    
    # Dates
    date_start: date = Field(..., description="Project start date")
    date_end: Optional[date] = Field(None, description="Project end date")
    
    # Status and priority
    status: ProjectStatus = Field(default=ProjectStatus.COMPLETED)
    priority: int = Field(default=0, description="Project priority for sorting")
    
    # Categories and tags
    disciplines: List[str] = Field(default=[], description="Technical disciplines")
    industries: List[str] = Field(default=[], description="Target industries")
    keywords: List[str] = Field(default=[], description="Searchable keywords")
    
    # Media content
    thumbnail_url: Optional[str] = Field(None, description="Project thumbnail URL")
    media: List[MediaContent] = Field(default=[], description="Project media content")
    
    # Institutional affiliations
    affiliate_institutions: List[AffiliateInstitution] = Field(
        default=[], 
        description="Affiliated institutions"
    )
    
    # Skills and technologies
    skills: Dict[str, List[str]] = Field(
        default={}, 
        description="Skills organized by category"
    )
    
    # External resources
    external_links: List[ExternalLink] = Field(
        default=[], 
        description="External project links"
    )
    
    # Access control
    nda_required: bool = Field(default=False, description="Whether NDA access is required")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    @validator('date_end')
    def validate_dates(cls, v, values):
        """Validate that end date is after start date."""
        if v and 'date_start' in values and v < values['date_start']:
            raise ValueError("End date must be after start date")
        return v
    
    @validator('disciplines', 'industries', 'keywords')
    def normalize_tags(cls, v):
        """Normalize tags to consistent format."""
        if not v:
            return []
        return [tag.strip() for tag in v if tag.strip()]
    
    @property
    def date_range_display(self) -> str:
        """Get formatted date range for display."""
        start = self.date_start.strftime("%b %Y")
        if self.date_end:
            end = self.date_end.strftime("%b %Y")
            return f"{start} - {end}"
        else:
            return f"{start} - Present"
    
    @property
    def primary_discipline(self) -> Optional[str]:
        """Get the primary discipline (first in list)."""
        return self.disciplines[0] if self.disciplines else None
    
    @property
    def primary_industry(self) -> Optional[str]:
        """Get the primary industry (first in list)."""
        return self.industries[0] if self.industries else None


class ProjectEntryResponse(BaseModel):
    """Response model for project entries (may exclude sensitive data)."""
    id: str
    title: str
    brief: str
    summary: List[str]
    date_start: date
    date_end: Optional[date]
    date_range_display: str
    status: ProjectStatus
    priority: int
    disciplines: List[str]
    industries: List[str]
    keywords: List[str]
    thumbnail_url: Optional[str]
    media: List[MediaContent]
    affiliate_institutions: List[AffiliateInstitution]
    skills: Dict[str, List[str]]
    external_links: List[ExternalLink]
    nda_required: bool
    created_at: datetime
    updated_at: datetime
    
    @classmethod
    def from_project_entry(cls, entry: ProjectEntry) -> "ProjectEntryResponse":
        """Create response model from project entry."""
        return cls(
            id=entry.id,
            title=entry.title,
            brief=entry.brief,
            summary=entry.summary,
            date_start=entry.date_start,
            date_end=entry.date_end,
            date_range_display=entry.date_range_display,
            status=entry.status,
            priority=entry.priority,
            disciplines=entry.disciplines,
            industries=entry.industries,
            keywords=entry.keywords,
            thumbnail_url=entry.thumbnail_url,
            media=entry.media,
            affiliate_institutions=entry.affiliate_institutions,
            skills=entry.skills,
            external_links=entry.external_links,
            nda_required=entry.nda_required,
            created_at=entry.created_at,
            updated_at=entry.updated_at
        )


class ProjectEntrySummary(BaseModel):
    """Summary model for project entries in listings."""
    id: str
    title: str
    brief: str
    date_range_display: str
    status: ProjectStatus
    disciplines: List[str]
    industries: List[str]
    thumbnail_url: Optional[str]
    nda_required: bool
    
    @classmethod
    def from_project_entry(cls, entry: ProjectEntry) -> "ProjectEntrySummary":
        """Create summary model from project entry."""
        return cls(
            id=entry.id,
            title=entry.title,
            brief=entry.brief,
            date_range_display=entry.date_range_display,
            status=entry.status,
            disciplines=entry.disciplines,
            industries=entry.industries,
            thumbnail_url=entry.thumbnail_url,
            nda_required=entry.nda_required
        )


# API Request/Response Models

class NDAAuthRequest(BaseModel):
    """Request model for NDA authentication."""
    code: str = Field(..., min_length=1, max_length=50, description="NDA access code")
    
    @validator('code')
    def validate_code(cls, v):
        """Validate NDA code format."""
        if not v or not v.strip():
            raise ValueError("NDA code cannot be empty")
        return v.strip()


class NDAAuthResponse(BaseModel):
    """Response model for NDA authentication."""
    success: bool
    message: str
    token: Optional[str] = Field(None, description="JWT token for authenticated access")
    expires_at: Optional[datetime] = Field(None, description="Token expiration time")


class EntriesFilterRequest(BaseModel):
    """Request model for filtering project entries."""
    disciplines: Optional[List[str]] = Field(None, description="Filter by disciplines")
    industries: Optional[List[str]] = Field(None, description="Filter by industries")
    keywords: Optional[str] = Field(None, description="Search keywords")
    status: Optional[ProjectStatus] = Field(None, description="Filter by status")
    nda_code: Optional[str] = Field(None, description="NDA access code")
    limit: Optional[int] = Field(default=50, le=100, description="Maximum number of results")
    offset: Optional[int] = Field(default=0, ge=0, description="Result offset for pagination")
    
    @validator('disciplines', 'industries')
    def normalize_filter_lists(cls, v):
        """Normalize filter lists."""
        if not v:
            return None
        return [item.strip() for item in v if item.strip()]


class EntriesResponse(BaseModel):
    """Response model for project entries listing."""
    entries: List[ProjectEntrySummary]
    total_count: int
    filtered_count: int
    has_more: bool
    filters_applied: Dict[str, Any]


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    timestamp: datetime
    version: str
    uptime_seconds: Optional[float] = None
    database_status: str
    cache_status: str


class ErrorResponse(BaseModel):
    """Standard error response model."""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
