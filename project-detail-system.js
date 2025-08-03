/**
 * Project Detail System - Interactive Frontend Implementation
 * Phase 4: Portfolio Website Development
 * 
 * Handles project detail view, media switching, and integration with NDA system
 * Supports both public and NDA-protected project entries
 */

class ProjectDetailSystem {
    constructor() {
        this.modal = null;
        this.currentProject = null;
        this.mediaViewers = {};
        this.isOpen = false;
        this.apiCache = new Map();
        this.cacheExpiry = 5 * 60 * 1000; // 5 minutes

        // Legacy project data templates (fallback)
        this.projectTemplates = {
            'Project M-AI-D': {
                title: 'Project M-AI-D',
                dateRange: 'Jan 2023 - Dec 2024',
                status: 'Completed',
                summary: [
                    'MRC-funded project applying computer vision with transfer learning for lumbar spine vertebrae detection in medical imaging. This innovative research combines state-of-the-art machine learning techniques with clinical applications.',
                    'The project addresses critical challenges in automated medical diagnosis, developing robust algorithms that can accurately identify and classify vertebrae structures in complex imaging data, improving diagnostic efficiency and reducing human error.'
                ],
                disciplines: ['AI/ML', 'Computer Vision'],
                industries: ['Healthcare'],
                institutions: [{
                    name: 'Imperial College London',
                    country: 'United Kingdom',
                    flag: 'https://flagcdn.com/w20/gb.png',
                    logo: 'https://via.placeholder.com/80x80/4A7CB2/ffffff?text=ICL',
                    website: 'https://www.imperial.ac.uk'
                }],
                skills: {
                    'Programming Languages': ['Python', 'MATLAB'],
                    'Frameworks & Tools': ['TensorFlow', 'OpenCV', 'scikit-learn'],
                    'Medical Imaging': ['DICOM', 'ITK', 'VTK']
                },
                links: [
                    { type: 'github', title: 'GitHub Repository', description: 'View source code and documentation', url: '#' },
                    { type: 'publication', title: 'Research Publication', description: 'Read the academic paper', url: '#' },
                    { type: 'demo', title: 'Interactive Demo', description: 'Try the vertebrae detection system', url: '#' }
                ],
                media: {
                    image: 'https://via.placeholder.com/600x400/4A7CB2/ffffff?text=M-AI-D+Project',
                    video: null,
                    '3d': null
                }
            },
            'THRILS': {
                title: 'THRILS',
                dateRange: 'Mar 2022 - Nov 2023',
                status: 'Completed',
                summary: [
                    'Immersive learning platform for surgical skills using extended reality and novel force measurement technologies. THRILS represents a breakthrough in medical education, combining cutting-edge XR technology with precise haptic feedback.',
                    'The system enables medical students and professionals to practice complex surgical procedures in a safe, controlled virtual environment, significantly reducing the learning curve and improving surgical outcomes through repetitive, risk-free training.'
                ],
                disciplines: ['AR/VR', 'Robotics'],
                industries: ['Surgery'],
                institutions: [{
                    name: 'Bournemouth University',
                    country: 'United Kingdom',
                    flag: 'https://flagcdn.com/w20/gb.png',
                    logo: 'https://via.placeholder.com/80x80/B04477/ffffff?text=BU',
                    website: 'https://www.bournemouth.ac.uk'
                }],
                skills: {
                    'Programming Languages': ['C#', 'JavaScript', 'C++'],
                    'Frameworks & Tools': ['Unity', 'OpenXR', 'Node.js'],
                    'Hardware': ['HoloLens', 'Force Sensors', 'Custom Controllers']
                },
                links: [
                    { type: 'demo', title: 'VR Demo Experience', description: 'Try the immersive surgical training', url: '#' },
                    { type: 'publication', title: 'Conference Paper', description: 'THRILS: Revolutionary Surgical Training', url: '#' }
                ],
                media: {
                    image: 'https://via.placeholder.com/600x400/B04477/ffffff?text=THRILS+VR',
                    video: 'demo-video.mp4',
                    '3d': null
                }
            },
            'SMART OR': {
                title: 'SMART OR',
                dateRange: 'Jun 2021 - Feb 2022',
                status: 'Completed',
                summary: [
                    'Automated surgical light operation using gaze-contingent eye-tracking technology with Raspberry Pi implementation. This project revolutionizes operating room efficiency by automatically adjusting lighting based on surgeon\'s focus.',
                    'The system uses advanced computer vision and machine learning to track eye movements in real-time, predicting lighting needs and automatically adjusting surgical lights to optimize visibility and reduce fatigue during complex procedures.'
                ],
                disciplines: ['Computer Vision', 'Electronics'],
                industries: ['Surgery'],
                institutions: [{
                    name: 'Bournemouth University',
                    country: 'United Kingdom',
                    flag: 'https://flagcdn.com/w20/gb.png',
                    logo: 'https://via.placeholder.com/80x80/FFA630/000000?text=BU',
                    website: 'https://www.bournemouth.ac.uk'
                }],
                skills: {
                    'Programming Languages': ['Python', 'C++'],
                    'Frameworks & Tools': ['OpenCV', 'dlib', 'Flask'],
                    'Hardware': ['Raspberry Pi', 'Eye Tracker', 'Servo Motors']
                },
                links: [
                    { type: 'github', title: 'Hardware Schematics', description: 'Complete build documentation', url: '#' },
                    { type: 'demo', title: 'System Demonstration', description: 'Watch the eye-tracking in action', url: '#' }
                ],
                media: {
                    image: 'https://via.placeholder.com/600x400/FFA630/000000?text=SMART+OR',
                    video: null,
                    '3d': 'smart-or-3d-model'
                }
            },
            'Confidential Healthcare Project': {
                title: 'Confidential Healthcare Project',
                dateRange: 'Jan 2022 - Jun 2024',
                status: 'Completed',
                isNDA: true,
                summary: [
                    'A comprehensive healthcare AI solution involving advanced machine learning algorithms for patient data analysis and predictive diagnostics. This project represents a significant advancement in personalized medicine.',
                    'The system processes complex multi-modal medical data to provide actionable insights for healthcare providers, improving patient outcomes through early detection and personalized treatment recommendations.'
                ],
                disciplines: ['AI/ML'],
                industries: ['Healthcare'],
                institutions: [{
                    name: 'Confidential Partner',
                    country: 'United Kingdom',
                    flag: 'https://flagcdn.com/w20/gb.png',
                    logo: 'https://via.placeholder.com/80x80/8FBA61/ffffff?text=CONF',
                    website: '#'
                }],
                skills: {
                    'Programming Languages': ['Python', 'R'],
                    'Frameworks & Tools': ['TensorFlow', 'PyTorch', 'Apache Spark'],
                    'Cloud Platforms': ['AWS', 'Azure', 'Docker']
                },
                links: [
                    { type: 'publication', title: 'Confidential Research', description: 'Available under NDA agreement', url: '#' }
                ],
                media: {
                    image: 'https://via.placeholder.com/600x400/8FBA61/ffffff?text=Confidential+Healthcare',
                    video: null,
                    '3d': null
                }
            },
            'Industrial Automation Project': {
                title: 'Industrial Automation Project',
                dateRange: 'Sep 2021 - Dec 2023',
                status: 'Completed',
                isNDA: true,
                summary: [
                    'Advanced robotics and automation solution for agricultural applications, incorporating machine learning for crop optimization and yield prediction. This project transforms traditional farming practices.',
                    'The system combines IoT sensors, computer vision, and autonomous robotics to create a comprehensive smart farming solution that maximizes crop yield while minimizing resource consumption and environmental impact.'
                ],
                disciplines: ['Robotics', 'Electronics'],
                industries: ['Agriculture'],
                institutions: [{
                    name: 'Confidential Partner',
                    country: 'United Kingdom',
                    flag: 'https://flagcdn.com/w20/gb.png',
                    logo: 'https://via.placeholder.com/80x80/4DA1A9/ffffff?text=CONF',
                    website: '#'
                }],
                skills: {
                    'Programming Languages': ['C++', 'Python', 'JavaScript'],
                    'Frameworks & Tools': ['ROS', 'OpenCV', 'TensorFlow'],
                    'Hardware': ['Arduino', 'Raspberry Pi', 'Custom Sensors']
                },
                links: [
                    { type: 'publication', title: 'Proprietary Technology', description: 'Available under NDA agreement', url: '#' }
                ],
                media: {
                    image: 'https://via.placeholder.com/600x400/4DA1A9/ffffff?text=Industrial+Automation',
                    video: 'automation-demo.mp4',
                    '3d': null
                }
            }
        };
        
        this.init();
    }
    
    init() {
        this.setupElements();
        this.setupEventListeners();
        this.setupKeyboardNavigation();
        
        console.log('Project Detail System initialized');
    }
    
    setupElements() {
        // Modal elements
        this.modal = document.getElementById('projectDetailModal');
        this.modalBackdrop = this.modal?.querySelector('.project-detail-backdrop');
        this.modalClose = this.modal?.querySelector('.project-detail-close');
        this.modalBack = this.modal?.querySelector('.project-detail-back');
        
        // Content elements
        this.titleElement = document.getElementById('projectDetailTitle');
        this.dateRangeElement = this.modal?.querySelector('.project-date-range');
        this.statusElement = this.modal?.querySelector('.project-status');
        this.summaryElement = this.modal?.querySelector('.project-summary');
        this.ndaBadge = this.modal?.querySelector('.nda-access-badge');
        this.ndaOverlay = this.modal?.querySelector('.nda-protected-overlay');
        this.ndaUnlockBtn = this.modal?.querySelector('.nda-unlock-btn');
        
        // Media elements
        this.mediaViewer = this.modal?.querySelector('.media-viewer');
        this.mediaControls = this.modal?.querySelector('.media-controls');
        this.mediaButtons = Array.from(this.modal?.querySelectorAll('.media-btn') || []);
        
        // Tag elements
        this.disciplinesTags = this.modal?.querySelector('.disciplines-tags');
        this.industriesTags = this.modal?.querySelector('.industries-tags');
        
        // Other sections
        this.institutionsContainer = this.modal?.querySelector('.institutions-container');
        this.skillsContainer = this.modal?.querySelector('.skills-container');
        this.linksContainer = this.modal?.querySelector('.external-links-container');
        
        // Project cards
        this.projectCards = Array.from(document.querySelectorAll('.entry-card'));
        
        console.log(`Found ${this.projectCards.length} project cards`);
    }

    async fetchProjectById(projectId) {
        // Check cache first
        const cacheKey = `project_${projectId}`;
        const cached = this.apiCache.get(cacheKey);
        if (cached && (Date.now() - cached.timestamp) < this.cacheExpiry) {
            return cached.data;
        }

        try {
            const headers = {};

            // Add authentication token if available
            if (window.ndaSystem && window.ndaSystem.authToken) {
                headers['Authorization'] = `Bearer ${window.ndaSystem.authToken}`;
            }

            const response = await fetch(`/api/entries/${projectId}`, { headers });

            if (!response.ok) {
                if (response.status === 401) {
                    throw new Error('NDA authentication required');
                } else if (response.status === 404) {
                    throw new Error('Project not found');
                } else {
                    throw new Error(`API error: ${response.status}`);
                }
            }

            const projectData = await response.json();

            // Cache the result
            this.apiCache.set(cacheKey, {
                data: projectData,
                timestamp: Date.now()
            });

            return projectData;

        } catch (error) {
            console.error(`Failed to fetch project ${projectId}:`, error);
            throw error;
        }
    }

    async fetchProjectSummaries() {
        const cacheKey = 'project_summaries';
        const cached = this.apiCache.get(cacheKey);
        if (cached && (Date.now() - cached.timestamp) < this.cacheExpiry) {
            return cached.data;
        }

        try {
            const headers = {};

            // Add authentication token if available
            if (window.ndaSystem && window.ndaSystem.authToken) {
                headers['Authorization'] = `Bearer ${window.ndaSystem.authToken}`;
            }

            const response = await fetch('/api/entries?limit=100', { headers });

            if (!response.ok) {
                throw new Error(`API error: ${response.status}`);
            }

            const data = await response.json();

            // Cache the result
            this.apiCache.set(cacheKey, {
                data: data.entries,
                timestamp: Date.now()
            });

            return data.entries;

        } catch (error) {
            console.error('Failed to fetch project summaries:', error);
            throw error;
        }
    }
    
    setupEventListeners() {
        // Project card click handlers
        this.projectCards.forEach(card => {
            card.addEventListener('click', (e) => {
                // Don't interfere with NDA system for locked cards
                if (card.classList.contains('nda-gated') && !card.classList.contains('unlocked')) {
                    return; // Let NDA system handle this
                }
                
                e.preventDefault();
                e.stopPropagation();
                this.openProjectDetail(card);
            });
        });
        
        // Modal close handlers
        if (this.modalClose) {
            this.modalClose.addEventListener('click', () => this.closeModal());
        }
        
        if (this.modalBack) {
            this.modalBack.addEventListener('click', () => this.closeModal());
        }
        
        if (this.modalBackdrop) {
            this.modalBackdrop.addEventListener('click', () => this.closeModal());
        }
        
        // ESC key to close modal
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.modal?.classList.contains('show')) {
                this.closeModal();
            }
        });
        
        // Media control handlers
        this.mediaButtons.forEach(btn => {
            btn.addEventListener('click', () => {
                const mediaType = btn.getAttribute('data-media');
                this.switchMedia(mediaType);
            });
        });
        
        // NDA unlock button
        if (this.ndaUnlockBtn) {
            this.ndaUnlockBtn.addEventListener('click', () => {
                // Trigger NDA modal
                if (window.ndaSystem) {
                    window.ndaSystem.openModal();
                }
            });
        }
    }
    
    async openProjectDetail(card) {
        const projectId = card.getAttribute('data-id') || card.getAttribute('data-title');

        if (!projectId) {
            console.warn('No project ID found on card');
            return;
        }

        try {
            // Show loading state
            this.showModal();
            this.showLoadingState();

            // Fetch project data from API
            const projectData = await this.fetchProjectById(projectId);
            this.currentProject = projectData;

            // Check if project is NDA protected and user is not authenticated
            if (projectData.nda_required && !this.isNDAAuthenticated()) {
                this.showNDAProtectedView();
            } else {
                this.showProjectContent();
            }

            console.log(`Opened project detail for: ${projectData.title}`);

        } catch (error) {
            console.error('Failed to open project detail:', error);

            // Fallback to template data if API fails
            const projectTitle = card.getAttribute('data-title') || 'Unknown Project';
            const templateData = this.projectTemplates[projectTitle];

            if (templateData) {
                this.currentProject = templateData;

                if (templateData.isNDA && !this.isNDAAuthenticated()) {
                    this.showNDAProtectedView();
                } else {
                    this.showProjectContent();
                }

                console.log(`Opened project detail (fallback) for: ${projectTitle}`);
            } else {
                this.showErrorState(error.message);
            }
        }
    }
    
    showProjectContent() {
        if (!this.currentProject) return;
        
        // Hide NDA overlay
        if (this.ndaOverlay) {
            this.ndaOverlay.style.display = 'none';
        }
        
        // Show/hide NDA badge
        if (this.ndaBadge) {
            this.ndaBadge.style.display = this.currentProject.isNDA ? 'flex' : 'none';
        }
        
        // Update title and meta
        if (this.titleElement) {
            this.titleElement.textContent = this.currentProject.title;
        }
        
        if (this.dateRangeElement) {
            this.dateRangeElement.textContent = this.currentProject.dateRange;
        }
        
        if (this.statusElement) {
            this.statusElement.textContent = this.currentProject.status;
        }
        
        // Update summary
        if (this.summaryElement) {
            this.summaryElement.innerHTML = this.currentProject.summary
                .map(paragraph => `<p>${paragraph}</p>`)
                .join('');
        }
        
        // Update tags
        this.updateTags();
        
        // Update institutions
        this.updateInstitutions();
        
        // Update skills
        this.updateSkills();
        
        // Update external links
        this.updateExternalLinks();
        
        // Update media
        this.updateMedia();
    }
    
    showLoadingState() {
        // Hide NDA overlay
        if (this.ndaOverlay) {
            this.ndaOverlay.style.display = 'none';
        }

        // Show loading content
        if (this.titleElement) {
            this.titleElement.textContent = 'Loading...';
        }

        if (this.dateRangeElement) {
            this.dateRangeElement.textContent = '...';
        }

        if (this.statusElement) {
            this.statusElement.textContent = 'Loading';
        }

        if (this.summaryElement) {
            this.summaryElement.innerHTML = '<p>Loading project details...</p>';
        }
    }

    showErrorState(errorMessage) {
        // Hide NDA overlay
        if (this.ndaOverlay) {
            this.ndaOverlay.style.display = 'none';
        }

        // Show error content
        if (this.titleElement) {
            this.titleElement.textContent = 'Error Loading Project';
        }

        if (this.summaryElement) {
            this.summaryElement.innerHTML = `<p>Failed to load project details: ${errorMessage}</p><p>Please try again later.</p>`;
        }
    }

    showNDAProtectedView() {
        // Show NDA overlay
        if (this.ndaOverlay) {
            this.ndaOverlay.style.display = 'flex';
        }

        // Update basic project info
        if (this.titleElement) {
            this.titleElement.textContent = this.currentProject.title;
        }

        if (this.dateRangeElement) {
            this.dateRangeElement.textContent = '●●●● ●●●● - ●●●● ●●●●';
        }

        if (this.statusElement) {
            this.statusElement.textContent = 'Protected';
        }
    }
    
    updateTags() {
        if (this.disciplinesTags) {
            this.disciplinesTags.innerHTML = this.currentProject.disciplines
                .map(discipline => `<span class="project-tag discipline-tag">${discipline}</span>`)
                .join('');
        }
        
        if (this.industriesTags) {
            this.industriesTags.innerHTML = this.currentProject.industries
                .map(industry => `<span class="project-tag industry-tag">${industry}</span>`)
                .join('');
        }
    }
    
    updateInstitutions() {
        if (!this.institutionsContainer) return;
        
        this.institutionsContainer.innerHTML = this.currentProject.institutions
            .map(institution => `
                <div class="institution-card">
                    <div class="institution-logo">
                        <img src="${institution.logo}" alt="${institution.name} logo" class="logo-image">
                    </div>
                    <div class="institution-info">
                        <h3 class="institution-name">${institution.name}</h3>
                        <div class="institution-details">
                            <span class="institution-country">
                                <img src="${institution.flag}" alt="${institution.country} flag" class="country-flag">
                                ${institution.country}
                            </span>
                            ${institution.website !== '#' ? `
                                <a href="${institution.website}" target="_blank" rel="noopener noreferrer" class="institution-link">
                                    <i class="fas fa-external-link-alt" aria-hidden="true"></i>
                                    Visit Website
                                </a>
                            ` : ''}
                        </div>
                    </div>
                </div>
            `).join('');
    }
    
    updateSkills() {
        if (!this.skillsContainer) return;
        
        this.skillsContainer.innerHTML = Object.entries(this.currentProject.skills)
            .map(([category, skills]) => `
                <div class="skill-category">
                    <h3 class="skill-category-title">${category}</h3>
                    <div class="skill-tags">
                        ${skills.map(skill => `<span class="skill-tag">${skill}</span>`).join('')}
                    </div>
                </div>
            `).join('');
    }
    
    updateExternalLinks() {
        if (!this.linksContainer) return;
        
        const linkIcons = {
            github: 'fab fa-github',
            demo: 'fas fa-play-circle',
            publication: 'fas fa-file-alt'
        };
        
        this.linksContainer.innerHTML = this.currentProject.links
            .map(link => `
                <a href="${link.url}" class="external-link ${link.type}-link" target="_blank" rel="noopener noreferrer">
                    <div class="link-icon">
                        <i class="${linkIcons[link.type] || 'fas fa-link'}" aria-hidden="true"></i>
                    </div>
                    <div class="link-info">
                        <span class="link-title">${link.title}</span>
                        <span class="link-description">${link.description}</span>
                    </div>
                    <i class="fas fa-external-link-alt link-arrow" aria-hidden="true"></i>
                </a>
            `).join('');
    }
    
    updateMedia() {
        if (!this.mediaViewer) return;
        
        const media = this.currentProject.media;
        
        // Update media placeholders
        const imagePlaceholder = this.mediaViewer.querySelector('[data-media-type="image"]');
        const videoPlaceholder = this.mediaViewer.querySelector('[data-media-type="video"]');
        const threeDPlaceholder = this.mediaViewer.querySelector('[data-media-type="3d"]');
        
        if (imagePlaceholder && media.image) {
            const img = imagePlaceholder.querySelector('.media-image');
            if (img) {
                img.src = media.image;
                img.alt = `${this.currentProject.title} project image`;
            }
        }
        
        // Update media button availability
        this.mediaButtons.forEach(btn => {
            const mediaType = btn.getAttribute('data-media');
            const isAvailable = media[mediaType] !== null;
            
            btn.disabled = !isAvailable;
            btn.style.opacity = isAvailable ? '1' : '0.5';
            
            if (!isAvailable) {
                btn.style.cursor = 'not-allowed';
            }
        });
        
        // Set default active media
        this.switchMedia('image');
    }
    
    switchMedia(mediaType) {
        // Update media viewer
        const placeholders = this.mediaViewer?.querySelectorAll('.media-placeholder');
        placeholders?.forEach(placeholder => {
            placeholder.classList.remove('active');
            if (placeholder.getAttribute('data-media-type') === mediaType) {
                placeholder.classList.add('active');
            }
        });
        
        // Update media buttons
        this.mediaButtons.forEach(btn => {
            btn.classList.remove('active');
            if (btn.getAttribute('data-media') === mediaType) {
                btn.classList.add('active');
            }
        });
    }
    
    showModal() {
        if (!this.modal) return;
        
        this.modal.classList.add('show');
        this.modal.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';
        this.isOpen = true;
        
        // Focus management
        setTimeout(() => {
            this.modalClose?.focus();
        }, 100);
    }
    
    closeModal() {
        if (!this.modal) return;
        
        this.modal.classList.remove('show');
        this.modal.setAttribute('aria-hidden', 'true');
        document.body.style.overflow = '';
        this.isOpen = false;
        this.currentProject = null;
        
        console.log('Project detail modal closed');
    }
    
    isNDAAuthenticated() {
        // Check if NDA system exists and user is authenticated
        return window.ndaSystem && window.ndaSystem.isAuthenticated;
    }
    
    setupKeyboardNavigation() {
        // Enhanced keyboard navigation for accessibility
        this.modal?.addEventListener('keydown', (e) => {
            if (e.key === 'Tab') {
                this.handleTabNavigation(e);
            }
        });
    }
    
    handleTabNavigation(event) {
        const focusableElements = this.modal.querySelectorAll(
            'button, a, input, select, textarea, [tabindex]:not([tabindex="-1"])'
        );
        
        const focusableArray = Array.from(focusableElements);
        const currentIndex = focusableArray.indexOf(document.activeElement);
        
        if (event.shiftKey) {
            // Shift + Tab (backward)
            if (currentIndex <= 0) {
                event.preventDefault();
                focusableArray[focusableArray.length - 1].focus();
            }
        } else {
            // Tab (forward)
            if (currentIndex >= focusableArray.length - 1) {
                event.preventDefault();
                focusableArray[0].focus();
            }
        }
    }
    
    // Public API
    refreshNDAState() {
        // Called when NDA authentication state changes
        if (this.isOpen && this.currentProject?.isNDA) {
            if (this.isNDAAuthenticated()) {
                this.showProjectContent();
            } else {
                this.showNDAProtectedView();
            }
        }
    }
    
    getProjectData(title) {
        return this.projectTemplates[title] || null;
    }
}

// Initialize the Project Detail system when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.projectDetailSystem = new ProjectDetailSystem();
    
    // Integrate with NDA system
    if (window.ndaSystem) {
        // Override NDA system's authenticate method to refresh project detail view
        const originalAuthenticate = window.ndaSystem.authenticate.bind(window.ndaSystem);
        window.ndaSystem.authenticate = function() {
            originalAuthenticate();
            // Refresh project detail view if open
            if (window.projectDetailSystem) {
                window.projectDetailSystem.refreshNDAState();
            }
        };
        
        // Override reset method
        const originalReset = window.ndaSystem.reset.bind(window.ndaSystem);
        window.ndaSystem.reset = function() {
            originalReset();
            // Refresh project detail view if open
            if (window.projectDetailSystem) {
                window.projectDetailSystem.refreshNDAState();
            }
        };
    }
    
    console.log('Project Detail System integrated with NDA system');
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ProjectDetailSystem;
}
