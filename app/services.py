"""
Business logic services for the Rantilini Portfolio Backend
Handles project management, filtering, and search operations
"""

import json
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime, date
import logging
from pathlib import Path

from app.models import (
    ProjectEntry, ProjectEntryResponse, ProjectEntrySummary,
    AffiliateInstitution, MediaContent, ExternalLink,
    EntriesFilterRequest, EntriesResponse, ProjectStatus
)
from app.database import Database

logger = logging.getLogger(__name__)


class ProjectService:
    """Service for managing project entries."""
    
    def __init__(self, database: Database):
        self.db = database
        self.projects_loaded = False
    
    async def load_initial_data(self):
        """Load initial project data from JSON files."""
        if self.projects_loaded:
            return
        
        try:
            # Check if we already have projects in the database
            project_count = await self.db.get_project_count(include_nda=True)
            if project_count > 0:
                logger.info(f"Database already contains {project_count} projects")
                self.projects_loaded = True
                return
            
            # Load from data files
            data_dir = Path("data")
            if not data_dir.exists():
                logger.warning("Data directory not found, creating sample projects")
                await self._create_sample_projects()
            else:
                await self._load_projects_from_files()
            
            self.projects_loaded = True
            logger.info("Initial project data loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load initial data: {e}")
            # Fall back to creating sample projects
            await self._create_sample_projects()
            self.projects_loaded = True
    
    async def _load_projects_from_files(self):
        """Load projects from JSON files in the data directory."""
        data_dir = Path("data")
        
        for json_file in data_dir.glob("*.json"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if isinstance(data, list):
                    # Multiple projects in one file
                    for project_data in data:
                        project = self._dict_to_project(project_data)
                        await self.db.save_project(project)
                else:
                    # Single project in file
                    project = self._dict_to_project(data)
                    await self.db.save_project(project)
                
                logger.info(f"Loaded projects from {json_file}")
                
            except Exception as e:
                logger.error(f"Failed to load projects from {json_file}: {e}")
    
    async def _create_sample_projects(self):
        """Create sample projects for development/demo."""
        sample_projects = [
            {
                "title": "Project M-AI-D",
                "brief": "MRC-funded project applying computer vision with transfer learning for lumbar spine vertebrae detection in medical imaging.",
                "summary": [
                    "MRC-funded project applying computer vision with transfer learning for lumbar spine vertebrae detection in medical imaging. This innovative research combines state-of-the-art machine learning techniques with clinical applications.",
                    "The project addresses critical challenges in automated medical diagnosis, developing robust algorithms that can accurately identify and classify vertebrae structures in complex imaging data, improving diagnostic efficiency and reducing human error."
                ],
                "date_start": "2023-01-01",
                "date_end": "2024-12-31",
                "status": "completed",
                "priority": 10,
                "disciplines": ["AI/ML", "Computer Vision"],
                "industries": ["Healthcare"],
                "keywords": ["computer vision", "transfer learning", "lumbar spine", "vertebrae detection", "medical imaging", "MRC funded"],
                "thumbnail_url": "https://via.placeholder.com/300x200/4A7CB2/ffffff?text=M-AI-D",
                "nda_required": False,
                "affiliate_institutions": [
                    {
                        "name": "Imperial College London",
                        "logo_url": "https://via.placeholder.com/80x80/4A7CB2/ffffff?text=ICL",
                        "website_url": "https://www.imperial.ac.uk",
                        "location": "London",
                        "country": "United Kingdom",
                        "country_flag_url": "https://flagcdn.com/w20/gb.png"
                    }
                ],
                "skills": {
                    "Programming Languages": ["Python", "MATLAB"],
                    "Frameworks & Tools": ["TensorFlow", "OpenCV", "scikit-learn"],
                    "Medical Imaging": ["DICOM", "ITK", "VTK"]
                },
                "external_links": [
                    {
                        "type": "github",
                        "title": "GitHub Repository",
                        "description": "View source code and documentation",
                        "url": "#"
                    },
                    {
                        "type": "publication",
                        "title": "Research Publication",
                        "description": "Read the academic paper",
                        "url": "#"
                    }
                ],
                "media": [
                    {
                        "type": "image",
                        "url": "https://via.placeholder.com/600x400/4A7CB2/ffffff?text=M-AI-D+Project",
                        "title": "Project Overview",
                        "alt_text": "M-AI-D project visualization"
                    }
                ]
            },
            {
                "title": "THRILS",
                "brief": "Immersive learning platform for surgical skills using extended reality and novel force measurement technologies.",
                "summary": [
                    "Immersive learning platform for surgical skills using extended reality and novel force measurement technologies. THRILS represents a breakthrough in medical education, combining cutting-edge XR technology with precise haptic feedback.",
                    "The system enables medical students and professionals to practice complex surgical procedures in a safe, controlled virtual environment, significantly reducing the learning curve and improving surgical outcomes through repetitive, risk-free training."
                ],
                "date_start": "2022-03-01",
                "date_end": "2023-11-30",
                "status": "completed",
                "priority": 9,
                "disciplines": ["AR/VR", "Robotics"],
                "industries": ["Surgery"],
                "keywords": ["immersive learning", "surgical skills", "extended reality", "force measurement", "technologies"],
                "thumbnail_url": "https://via.placeholder.com/300x200/B04477/ffffff?text=THRILS",
                "nda_required": False,
                "affiliate_institutions": [
                    {
                        "name": "Bournemouth University",
                        "logo_url": "https://via.placeholder.com/80x80/B04477/ffffff?text=BU",
                        "website_url": "https://www.bournemouth.ac.uk",
                        "location": "Bournemouth",
                        "country": "United Kingdom",
                        "country_flag_url": "https://flagcdn.com/w20/gb.png"
                    }
                ],
                "skills": {
                    "Programming Languages": ["C#", "JavaScript", "C++"],
                    "Frameworks & Tools": ["Unity", "OpenXR", "Node.js"],
                    "Hardware": ["HoloLens", "Force Sensors", "Custom Controllers"]
                },
                "external_links": [
                    {
                        "type": "demo",
                        "title": "VR Demo Experience",
                        "description": "Try the immersive surgical training",
                        "url": "#"
                    },
                    {
                        "type": "publication",
                        "title": "Conference Paper",
                        "description": "THRILS: Revolutionary Surgical Training",
                        "url": "#"
                    }
                ],
                "media": [
                    {
                        "type": "image",
                        "url": "https://via.placeholder.com/600x400/B04477/ffffff?text=THRILS+VR",
                        "title": "VR Training Environment",
                        "alt_text": "THRILS VR surgical training interface"
                    }
                ]
            },
            {
                "title": "SMART OR",
                "brief": "Automated surgical light operation using gaze-contingent eye-tracking technology with Raspberry Pi implementation.",
                "summary": [
                    "Automated surgical light operation using gaze-contingent eye-tracking technology with Raspberry Pi implementation. This project revolutionizes operating room efficiency by automatically adjusting lighting based on surgeon's focus.",
                    "The system uses advanced computer vision and machine learning to track eye movements in real-time, predicting lighting needs and automatically adjusting surgical lights to optimize visibility and reduce fatigue during complex procedures."
                ],
                "date_start": "2021-06-01",
                "date_end": "2022-02-28",
                "status": "completed",
                "priority": 8,
                "disciplines": ["Computer Vision", "Electronics"],
                "industries": ["Surgery"],
                "keywords": ["automated", "surgical light", "operation", "gaze contingent", "eye tracking", "technology", "raspberry pi", "implementation"],
                "thumbnail_url": "https://via.placeholder.com/300x200/FFA630/000000?text=SMART+OR",
                "nda_required": False,
                "affiliate_institutions": [
                    {
                        "name": "Bournemouth University",
                        "logo_url": "https://via.placeholder.com/80x80/FFA630/000000?text=BU",
                        "website_url": "https://www.bournemouth.ac.uk",
                        "location": "Bournemouth",
                        "country": "United Kingdom",
                        "country_flag_url": "https://flagcdn.com/w20/gb.png"
                    }
                ],
                "skills": {
                    "Programming Languages": ["Python", "C++"],
                    "Frameworks & Tools": ["OpenCV", "dlib", "Flask"],
                    "Hardware": ["Raspberry Pi", "Eye Tracker", "Servo Motors"]
                },
                "external_links": [
                    {
                        "type": "github",
                        "title": "Hardware Schematics",
                        "description": "Complete build documentation",
                        "url": "#"
                    },
                    {
                        "type": "demo",
                        "title": "System Demonstration",
                        "description": "Watch the eye-tracking in action",
                        "url": "#"
                    }
                ],
                "media": [
                    {
                        "type": "image",
                        "url": "https://via.placeholder.com/600x400/FFA630/000000?text=SMART+OR",
                        "title": "Smart OR System",
                        "alt_text": "SMART OR eye-tracking surgical light system"
                    }
                ]
            },
            {
                "title": "Confidential Healthcare Project",
                "brief": "Advanced healthcare AI solution with machine learning algorithms for patient data analysis and predictive diagnostics.",
                "summary": [
                    "A comprehensive healthcare AI solution involving advanced machine learning algorithms for patient data analysis and predictive diagnostics. This project represents a significant advancement in personalized medicine.",
                    "The system processes complex multi-modal medical data to provide actionable insights for healthcare providers, improving patient outcomes through early detection and personalized treatment recommendations."
                ],
                "date_start": "2022-01-01",
                "date_end": "2024-06-30",
                "status": "completed",
                "priority": 7,
                "disciplines": ["AI/ML"],
                "industries": ["Healthcare"],
                "keywords": ["confidential", "healthcare", "medical", "ai", "machine learning"],
                "thumbnail_url": "https://via.placeholder.com/300x200/8FBA61/ffffff?text=Confidential",
                "nda_required": True,
                "affiliate_institutions": [
                    {
                        "name": "Confidential Partner",
                        "logo_url": "https://via.placeholder.com/80x80/8FBA61/ffffff?text=CONF",
                        "website_url": "#",
                        "location": "London",
                        "country": "United Kingdom",
                        "country_flag_url": "https://flagcdn.com/w20/gb.png"
                    }
                ],
                "skills": {
                    "Programming Languages": ["Python", "R"],
                    "Frameworks & Tools": ["TensorFlow", "PyTorch", "Apache Spark"],
                    "Cloud Platforms": ["AWS", "Azure", "Docker"]
                },
                "external_links": [
                    {
                        "type": "publication",
                        "title": "Confidential Research",
                        "description": "Available under NDA agreement",
                        "url": "#"
                    }
                ],
                "media": [
                    {
                        "type": "image",
                        "url": "https://via.placeholder.com/600x400/8FBA61/ffffff?text=Confidential+Healthcare",
                        "title": "Healthcare AI System",
                        "alt_text": "Confidential healthcare AI visualization"
                    }
                ]
            },
            {
                "title": "Industrial Automation Project",
                "brief": "Advanced robotics and automation solution for agricultural applications with machine learning optimization.",
                "summary": [
                    "Advanced robotics and automation solution for agricultural applications, incorporating machine learning for crop optimization and yield prediction. This project transforms traditional farming practices.",
                    "The system combines IoT sensors, computer vision, and autonomous robotics to create a comprehensive smart farming solution that maximizes crop yield while minimizing resource consumption and environmental impact."
                ],
                "date_start": "2021-09-01",
                "date_end": "2023-12-31",
                "status": "completed",
                "priority": 6,
                "disciplines": ["Robotics", "Electronics"],
                "industries": ["Agriculture"],
                "keywords": ["confidential", "industrial", "automation", "robotics", "electronics", "agriculture"],
                "thumbnail_url": "https://via.placeholder.com/300x200/4DA1A9/ffffff?text=Industrial",
                "nda_required": True,
                "affiliate_institutions": [
                    {
                        "name": "Confidential Partner",
                        "logo_url": "https://via.placeholder.com/80x80/4DA1A9/ffffff?text=CONF",
                        "website_url": "#",
                        "location": "Cambridge",
                        "country": "United Kingdom",
                        "country_flag_url": "https://flagcdn.com/w20/gb.png"
                    }
                ],
                "skills": {
                    "Programming Languages": ["C++", "Python", "JavaScript"],
                    "Frameworks & Tools": ["ROS", "OpenCV", "TensorFlow"],
                    "Hardware": ["Arduino", "Raspberry Pi", "Custom Sensors"]
                },
                "external_links": [
                    {
                        "type": "publication",
                        "title": "Proprietary Technology",
                        "description": "Available under NDA agreement",
                        "url": "#"
                    }
                ],
                "media": [
                    {
                        "type": "image",
                        "url": "https://via.placeholder.com/600x400/4DA1A9/ffffff?text=Industrial+Automation",
                        "title": "Industrial Automation System",
                        "alt_text": "Industrial automation and robotics system"
                    }
                ]
            }
        ]
        
        for project_data in sample_projects:
            project = self._dict_to_project(project_data)
            await self.db.save_project(project)
        
        logger.info(f"Created {len(sample_projects)} sample projects")
    
    def _dict_to_project(self, data: Dict[str, Any]) -> ProjectEntry:
        """Convert dictionary data to ProjectEntry."""
        # Parse dates
        date_start = datetime.fromisoformat(data['date_start']).date()
        date_end = datetime.fromisoformat(data['date_end']).date() if data.get('date_end') else None
        
        # Parse institutions
        institutions = []
        for inst_data in data.get('affiliate_institutions', []):
            institutions.append(AffiliateInstitution(**inst_data))
        
        # Parse media
        media = []
        for media_data in data.get('media', []):
            media.append(MediaContent(**media_data))
        
        # Parse external links
        external_links = []
        for link_data in data.get('external_links', []):
            external_links.append(ExternalLink(**link_data))
        
        return ProjectEntry(
            title=data['title'],
            brief=data['brief'],
            summary=data.get('summary', []),
            date_start=date_start,
            date_end=date_end,
            status=ProjectStatus(data.get('status', 'completed')),
            priority=data.get('priority', 0),
            disciplines=data.get('disciplines', []),
            industries=data.get('industries', []),
            keywords=data.get('keywords', []),
            thumbnail_url=data.get('thumbnail_url'),
            media=media,
            affiliate_institutions=institutions,
            skills=data.get('skills', {}),
            external_links=external_links,
            nda_required=data.get('nda_required', False)
        )
    
    async def get_project_by_id(self, project_id: str, include_nda: bool = False) -> Optional[ProjectEntryResponse]:
        """Get a project by ID."""
        project = await self.db.get_project_by_id(project_id)
        
        if not project:
            return None
        
        # Check NDA access
        if project.nda_required and not include_nda:
            return None
        
        return ProjectEntryResponse.from_project_entry(project)
    
    async def get_projects(self, include_nda: bool = False, limit: int = 50, offset: int = 0) -> List[ProjectEntrySummary]:
        """Get project summaries."""
        projects = await self.db.get_projects(include_nda=include_nda, limit=limit, offset=offset)
        return [ProjectEntrySummary.from_project_entry(p) for p in projects]


class FilterService:
    """Service for filtering and searching projects."""
    
    def __init__(self):
        self.discipline_weights = {
            # Primary disciplines get higher weight
            "AI/ML": 1.0,
            "Computer Vision": 1.0,
            "Robotics": 1.0,
            "Electronics": 1.0,
            "AR/VR": 1.0
        }
        
        self.industry_weights = {
            # Primary industries get higher weight
            "Healthcare": 1.0,
            "Surgery": 1.0,
            "Agriculture": 1.0,
            "Metrology": 1.0
        }
    
    async def filter_and_search_projects(
        self, 
        database: Database, 
        filter_request: EntriesFilterRequest,
        include_nda: bool = False
    ) -> EntriesResponse:
        """Filter and search projects with optimized sorting."""
        
        projects = []
        
        # Search by keywords if provided
        if filter_request.keywords:
            projects = await database.search_projects(
                filter_request.keywords, 
                include_nda=include_nda
            )
        else:
            # Filter by disciplines and industries
            projects = await database.filter_projects(
                disciplines=filter_request.disciplines,
                industries=filter_request.industries,
                include_nda=include_nda
            )
        
        # Apply additional filters
        if filter_request.status:
            projects = [p for p in projects if p.status == filter_request.status]
        
        # Calculate relevance scores and sort
        scored_projects = self._calculate_relevance_scores(
            projects, 
            filter_request.disciplines or [],
            filter_request.industries or []
        )
        
        # Apply pagination
        total_count = len(scored_projects)
        start_idx = filter_request.offset or 0
        end_idx = start_idx + (filter_request.limit or 50)
        paginated_projects = scored_projects[start_idx:end_idx]
        
        # Convert to summaries
        summaries = [ProjectEntrySummary.from_project_entry(p) for p in paginated_projects]
        
        return EntriesResponse(
            entries=summaries,
            total_count=await database.get_project_count(include_nda=include_nda),
            filtered_count=total_count,
            has_more=end_idx < total_count,
            filters_applied={
                "disciplines": filter_request.disciplines,
                "industries": filter_request.industries,
                "keywords": filter_request.keywords,
                "status": filter_request.status.value if filter_request.status else None,
                "include_nda": include_nda
            }
        )
    
    def _calculate_relevance_scores(
        self, 
        projects: List[ProjectEntry], 
        requested_disciplines: List[str],
        requested_industries: List[str]
    ) -> List[ProjectEntry]:
        """Calculate relevance scores and sort projects."""
        
        def calculate_score(project: ProjectEntry) -> Tuple[int, int, int, str]:
            """Calculate sorting key: (primary_match, total_matches, priority, date)"""
            
            primary_discipline_match = 0
            primary_industry_match = 0
            
            # Check if primary tags match (first in list)
            if project.disciplines and requested_disciplines:
                if project.disciplines[0] in requested_disciplines:
                    primary_discipline_match = 1
            
            if project.industries and requested_industries:
                if project.industries[0] in requested_industries:
                    primary_industry_match = 1
            
            # Count total matches
            discipline_matches = len(set(project.disciplines) & set(requested_disciplines))
            industry_matches = len(set(project.industries) & set(requested_industries))
            total_matches = discipline_matches + industry_matches
            
            # Primary match score (higher is better)
            primary_match_score = primary_discipline_match + primary_industry_match
            
            # Sort key: primary matches desc, total matches desc, priority desc, date desc
            return (
                -primary_match_score,  # Negative for descending
                -total_matches,        # Negative for descending
                -project.priority,     # Negative for descending
                project.date_start.isoformat()[::-1]  # Reverse date string for descending
            )
        
        # Sort projects by relevance
        return sorted(projects, key=calculate_score)
    
    def get_available_filters(self, projects: List[ProjectEntry]) -> Dict[str, List[str]]:
        """Get available filter options from projects."""
        disciplines = set()
        industries = set()
        statuses = set()
        
        for project in projects:
            disciplines.update(project.disciplines)
            industries.update(project.industries)
            statuses.add(project.status.value)
        
        return {
            "disciplines": sorted(list(disciplines)),
            "industries": sorted(list(industries)),
            "statuses": sorted(list(statuses))
        }
