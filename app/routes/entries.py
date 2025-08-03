"""
API routes for project entries
Handles listing, filtering, searching, and retrieving project details
"""

from fastapi import APIRouter, HTTPException, Query, Request, Depends
from typing import List, Optional
import logging

from app.models import (
    ProjectEntryResponse, ProjectEntrySummary, EntriesFilterRequest, 
    EntriesResponse, ErrorResponse
)
from app.database import Database
from app.services import FilterService
from app.auth import AuthManager
from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Dependency injection
async def get_database():
    """Dependency to get database instance."""
    return Database(settings.database_url)

async def get_auth_manager():
    """Dependency to get auth manager instance."""
    return AuthManager(settings.secret_key, settings.nda_codes)

async def get_filter_service():
    """Dependency to get filter service instance."""
    return FilterService()


@router.get("/entries", response_model=EntriesResponse)
async def get_entries(
    request: Request,
    disciplines: Optional[List[str]] = Query(None, description="Filter by disciplines"),
    industries: Optional[List[str]] = Query(None, description="Filter by industries"),
    keywords: Optional[str] = Query(None, description="Search keywords"),
    nda_code: Optional[str] = Query(None, description="NDA access code"),
    limit: Optional[int] = Query(50, le=100, description="Maximum number of results"),
    offset: Optional[int] = Query(0, ge=0, description="Result offset for pagination"),
    database: Database = Depends(get_database),
    auth_manager: AuthManager = Depends(get_auth_manager),
    filter_service: FilterService = Depends(get_filter_service)
):
    """
    Get filtered list of project entries.
    
    Supports filtering by disciplines, industries, and keywords.
    If a valid NDA code is provided, includes protected entries.
    """
    try:
        # Initialize database if needed
        if not database.connection:
            await database.initialize()
        
        # Check NDA authentication
        include_nda = False
        
        # Check if user has NDA authentication via token
        if auth_manager.is_nda_authenticated(request):
            include_nda = True
        
        # Check if NDA code is provided in query
        elif nda_code:
            if auth_manager.is_valid_nda_code(nda_code):
                include_nda = True
            else:
                # Don't fail the request, just don't include NDA entries
                logger.warning(f"Invalid NDA code provided in query from {auth_manager.get_client_ip(request)}")
        
        # Create filter request
        filter_request = EntriesFilterRequest(
            disciplines=disciplines,
            industries=industries,
            keywords=keywords,
            limit=limit,
            offset=offset
        )
        
        # Get filtered results
        result = await filter_service.filter_and_search_projects(
            database=database,
            filter_request=filter_request,
            include_nda=include_nda
        )
        
        logger.info(f"Served {len(result.entries)} entries (NDA: {include_nda})")
        return result
        
    except Exception as e:
        logger.error(f"Error getting entries: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="internal_error",
                message="Failed to retrieve project entries"
            ).dict()
        )


@router.get("/entries/{entry_id}", response_model=ProjectEntryResponse)
async def get_entry_by_id(
    entry_id: str,
    request: Request,
    database: Database = Depends(get_database),
    auth_manager: AuthManager = Depends(get_auth_manager)
):
    """
    Get detailed information for a specific project entry.
    
    Returns 401 if trying to access an NDA-protected entry without authentication.
    """
    try:
        # Initialize database if needed
        if not database.connection:
            await database.initialize()
        
        # Get the project (without NDA check first to see if it exists)
        project = await database.get_project_by_id(entry_id)
        
        if not project:
            raise HTTPException(
                status_code=404,
                detail=ErrorResponse(
                    error="not_found",
                    message=f"Project entry with ID '{entry_id}' not found"
                ).dict()
            )
        
        # Check if project requires NDA and user is authenticated
        if project.nda_required and not auth_manager.is_nda_authenticated(request):
            raise HTTPException(
                status_code=401,
                detail=ErrorResponse(
                    error="nda_required",
                    message="NDA authentication required to access this project entry"
                ).dict()
            )
        
        # Convert to response model
        response = ProjectEntryResponse.from_project_entry(project)
        
        logger.info(f"Served project details for {entry_id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting entry {entry_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="internal_error",
                message="Failed to retrieve project entry"
            ).dict()
        )


@router.get("/entries/filters/available")
async def get_available_filters(
    request: Request,
    database: Database = Depends(get_database),
    auth_manager: AuthManager = Depends(get_auth_manager),
    filter_service: FilterService = Depends(get_filter_service)
):
    """
    Get available filter options based on current projects.
    
    Useful for building dynamic filter UIs.
    """
    try:
        # Initialize database if needed
        if not database.connection:
            await database.initialize()
        
        # Check NDA authentication
        include_nda = auth_manager.is_nda_authenticated(request)
        
        # Get all projects
        projects = await database.get_projects(include_nda=include_nda, limit=1000)
        
        # Get available filters
        available_filters = filter_service.get_available_filters(projects)
        
        return {
            "filters": available_filters,
            "total_projects": len(projects),
            "nda_access": include_nda
        }
        
    except Exception as e:
        logger.error(f"Error getting available filters: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="internal_error",
                message="Failed to retrieve available filters"
            ).dict()
        )


@router.get("/entries/stats")
async def get_entries_stats(
    request: Request,
    database: Database = Depends(get_database),
    auth_manager: AuthManager = Depends(get_auth_manager)
):
    """
    Get statistics about project entries.
    
    Provides counts and breakdowns for analytics.
    """
    try:
        # Initialize database if needed
        if not database.connection:
            await database.initialize()
        
        # Check NDA authentication
        include_nda = auth_manager.is_nda_authenticated(request)
        
        # Get counts
        total_count = await database.get_project_count(include_nda=True)
        public_count = await database.get_project_count(include_nda=False)
        nda_count = total_count - public_count
        
        # Get projects for additional stats
        projects = await database.get_projects(include_nda=include_nda, limit=1000)
        
        # Count by discipline and industry
        discipline_counts = {}
        industry_counts = {}
        status_counts = {}
        
        for project in projects:
            for discipline in project.disciplines:
                discipline_counts[discipline] = discipline_counts.get(discipline, 0) + 1
            
            for industry in project.industries:
                industry_counts[industry] = industry_counts.get(industry, 0) + 1
            
            status = project.status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        return {
            "total_projects": total_count,
            "public_projects": public_count,
            "nda_projects": nda_count,
            "accessible_projects": len(projects),
            "nda_access": include_nda,
            "breakdown": {
                "by_discipline": discipline_counts,
                "by_industry": industry_counts,
                "by_status": status_counts
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting entries stats: {e}")
        raise HTTPException(
            status_code=500,
            detail=ErrorResponse(
                error="internal_error",
                message="Failed to retrieve project statistics"
            ).dict()
        )
