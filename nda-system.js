/**
 * NDA Access System - Interactive Frontend Implementation
 * Phase 3: Portfolio Website Development
 * 
 * Handles NDA authentication, form interactions, and session management
 * No backend integration - simulates validation for demo purposes
 */

class NDAAccessSystem {
    constructor() {
        this.isAuthenticated = false;
        this.authToken = null;
        this.authExpiry = null;
        this.currentCode = '';
        this.digitInputs = [];
        this.modal = null;
        this.lockAnimationTimeout = null;

        this.init();
    }
    
    async init() {
        this.setupElements();
        this.setupEventListeners();
        this.setupKeyboardNavigation();

        // Check for existing authentication
        await this.checkExistingAuth();

        this.updateLockState();

        console.log('NDA Access System initialized');
    }

    async checkExistingAuth() {
        try {
            // Check localStorage for token
            const storedToken = localStorage.getItem('nda_token');
            const storedExpiry = localStorage.getItem('nda_expires');

            if (storedToken && storedExpiry) {
                const expiryDate = new Date(storedExpiry);
                if (expiryDate > new Date()) {
                    // Token is still valid, verify with backend
                    const response = await fetch('/api/auth/status', {
                        headers: {
                            'Authorization': `Bearer ${storedToken}`
                        }
                    });

                    if (response.ok) {
                        const data = await response.json();
                        if (data.authenticated) {
                            this.isAuthenticated = true;
                            this.authToken = storedToken;
                            this.authExpiry = storedExpiry;
                            this.unlockNDACards();
                            console.log('Restored NDA session from storage');
                            return;
                        }
                    }
                }

                // Token is invalid or expired, clear storage
                this.clearStoredAuth();
            }
        } catch (error) {
            console.error('Error checking existing auth:', error);
            this.clearStoredAuth();
        }
    }

    clearStoredAuth() {
        localStorage.removeItem('nda_token');
        localStorage.removeItem('nda_expires');
        this.authToken = null;
        this.authExpiry = null;
        this.isAuthenticated = false;
    }
    
    setupElements() {
        // Modal elements
        this.modal = document.getElementById('ndaModal');
        this.modalBackdrop = this.modal?.querySelector('.nda-modal-backdrop');
        this.modalClose = this.modal?.querySelector('.nda-modal-close');
        this.ndaForm = document.getElementById('ndaForm');
        
        // Input elements
        this.digitInputs = Array.from(document.querySelectorAll('.nda-digit-input'));
        this.submitBtn = document.querySelector('.nda-submit-btn');
        this.clearBtn = document.querySelector('.nda-clear-btn');
        
        // Message elements
        this.errorElement = document.getElementById('ndaError');
        this.successElement = document.getElementById('ndaSuccess');
        
        // Interactive letters
        this.ndaLetters = Array.from(document.querySelectorAll('.nda-letter'));
        
        // NDA-protected cards
        this.ndaCards = Array.from(document.querySelectorAll('.entry-card.nda-gated'));
        
        console.log(`Found ${this.ndaLetters.length} NDA letters and ${this.ndaCards.length} NDA cards`);
    }
    
    setupEventListeners() {
        // Letter 'a' click handlers
        this.ndaLetters.forEach(letter => {
            letter.addEventListener('click', () => this.openModal());
            letter.addEventListener('keydown', (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    this.openModal();
                }
            });
        });
        
        // NDA card click handlers
        this.ndaCards.forEach(card => {
            card.addEventListener('click', () => {
                if (!this.isAuthenticated) {
                    this.openModal();
                }
            });
        });
        
        // Modal close handlers
        if (this.modalClose) {
            this.modalClose.addEventListener('click', () => this.closeModal());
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
        
        // Form handlers
        if (this.ndaForm) {
            this.ndaForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.validateCode();
            });
        }
        
        if (this.clearBtn) {
            this.clearBtn.addEventListener('click', () => this.clearCode());
        }
        
        // Digit input handlers
        this.digitInputs.forEach((input, index) => {
            input.addEventListener('input', (e) => this.handleDigitInput(e, index));
            input.addEventListener('keydown', (e) => this.handleDigitKeydown(e, index));
            input.addEventListener('paste', (e) => this.handlePaste(e));
            input.addEventListener('focus', () => this.clearMessages());
        });
    }
    
    openModal() {
        if (!this.modal) return;
        
        this.modal.classList.add('show');
        this.modal.setAttribute('aria-hidden', 'false');
        document.body.style.overflow = 'hidden';
        
        // Focus first input
        if (this.digitInputs[0]) {
            setTimeout(() => this.digitInputs[0].focus(), 100);
        }
        
        // Animate lock icons
        this.animateLockIcons();
        
        console.log('NDA modal opened');
    }
    
    closeModal() {
        if (!this.modal) return;
        
        this.modal.classList.remove('show');
        this.modal.setAttribute('aria-hidden', 'true');
        document.body.style.overflow = '';
        
        // Clear form state
        this.clearCode();
        this.clearMessages();
        
        console.log('NDA modal closed');
    }
    
    handleDigitInput(event, index) {
        const input = event.target;
        const value = input.value;
        
        // Only allow digits
        if (!/^\d$/.test(value) && value !== '') {
            input.value = '';
            return;
        }
        
        // Update visual state
        if (value) {
            input.classList.add('filled');
            input.classList.remove('error');
        } else {
            input.classList.remove('filled');
        }
        
        // Auto-advance to next input
        if (value && index < this.digitInputs.length - 1) {
            this.digitInputs[index + 1].focus();
        }
        
        // Update current code
        this.updateCurrentCode();
        this.updateSubmitButton();
        this.clearMessages();
    }
    
    handleDigitKeydown(event, index) {
        const key = event.key;
        
        // Handle backspace
        if (key === 'Backspace') {
            const input = event.target;
            if (!input.value && index > 0) {
                this.digitInputs[index - 1].focus();
                this.digitInputs[index - 1].value = '';
                this.digitInputs[index - 1].classList.remove('filled');
            }
            this.updateCurrentCode();
            this.updateSubmitButton();
        }
        
        // Handle arrow keys
        if (key === 'ArrowLeft' && index > 0) {
            event.preventDefault();
            this.digitInputs[index - 1].focus();
        }
        
        if (key === 'ArrowRight' && index < this.digitInputs.length - 1) {
            event.preventDefault();
            this.digitInputs[index + 1].focus();
        }
        
        // Handle Enter key on last input
        if (key === 'Enter' && this.currentCode.length === 6) {
            event.preventDefault();
            this.validateCode();
        }
    }
    
    handlePaste(event) {
        event.preventDefault();
        const pastedData = event.clipboardData.getData('text');
        const digits = pastedData.replace(/\D/g, '').slice(0, 6);
        
        if (digits.length > 0) {
            this.clearCode();
            
            for (let i = 0; i < digits.length && i < this.digitInputs.length; i++) {
                this.digitInputs[i].value = digits[i];
                this.digitInputs[i].classList.add('filled');
            }
            
            // Focus next empty input or last input
            const nextIndex = Math.min(digits.length, this.digitInputs.length - 1);
            this.digitInputs[nextIndex].focus();
            
            this.updateCurrentCode();
            this.updateSubmitButton();
        }
    }
    
    updateCurrentCode() {
        this.currentCode = this.digitInputs.map(input => input.value).join('');
    }
    
    updateSubmitButton() {
        if (this.submitBtn) {
            this.submitBtn.disabled = this.currentCode.length !== 6;
        }
    }
    
    clearCode() {
        this.digitInputs.forEach(input => {
            input.value = '';
            input.classList.remove('filled', 'error');
        });
        
        this.currentCode = '';
        this.updateSubmitButton();
        
        if (this.digitInputs[0]) {
            this.digitInputs[0].focus();
        }
    }
    
    clearMessages() {
        if (this.errorElement) {
            this.errorElement.classList.remove('show');
            this.errorElement.setAttribute('aria-hidden', 'true');
        }
        
        if (this.successElement) {
            this.successElement.classList.remove('show');
            this.successElement.setAttribute('aria-hidden', 'true');
        }
    }
    
    showError(message = 'Invalid code. Please try again.') {
        if (this.errorElement) {
            this.errorElement.querySelector('.nda-error-text').textContent = message;
            this.errorElement.classList.add('show');
            this.errorElement.setAttribute('aria-hidden', 'false');
        }
        
        // Add error state to inputs
        this.digitInputs.forEach(input => {
            input.classList.add('error');
        });
        
        // Auto-clear after animation
        setTimeout(() => {
            this.digitInputs.forEach(input => {
                input.classList.remove('error');
            });
        }, 600);
    }
    
    showSuccess(message = 'Access granted! NDA-protected content is now unlocked.') {
        if (this.successElement) {
            this.successElement.querySelector('.nda-success-text').textContent = message;
            this.successElement.classList.add('show');
            this.successElement.setAttribute('aria-hidden', 'false');
        }
    }
    
    async validateCode() {
        console.log(`Validating code: ${this.currentCode}`);

        try {
            // Call backend API for authentication
            const response = await fetch('/api/auth/nda', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    code: this.currentCode
                })
            });

            const data = await response.json();

            if (response.ok && data.success) {
                this.authenticate(data);
            } else {
                this.showError(data.message || 'Invalid code. Please try again.');

                // Clear and focus first input after brief delay
                setTimeout(() => {
                    this.clearCode();
                }, 1500);
            }
        } catch (error) {
            console.error('Authentication error:', error);
            this.showError('Authentication service unavailable. Please try again later.');

            setTimeout(() => {
                this.clearCode();
            }, 1500);
        }
    }

    authenticate(authData) {
        this.isAuthenticated = true;
        this.authToken = authData.token;
        this.authExpiry = authData.expires_at;

        // Store token in localStorage for persistence
        if (authData.token) {
            localStorage.setItem('nda_token', authData.token);
            localStorage.setItem('nda_expires', authData.expires_at);
        }

        this.showSuccess(authData.message || 'Access granted! NDA-protected content is now unlocked.');

        // Update visual states
        this.updateLockState();
        this.unlockNDACards();

        // Auto-close modal after success
        setTimeout(() => {
            this.closeModal();
        }, 2000);

        console.log('NDA authentication successful');
    }
    
    updateLockState() {
        this.ndaLetters.forEach(letter => {
            letter.classList.remove('locked', 'unlocked');
            
            if (this.isAuthenticated) {
                letter.classList.add('unlocked');
            } else {
                letter.classList.add('locked');
            }
        });
    }
    
    unlockNDACards() {
        this.ndaCards.forEach(card => {
            card.classList.add('unlocked');
            
            // Remove click handler for unlocked cards
            const newCard = card.cloneNode(true);
            card.parentNode.replaceChild(newCard, card);
        });
        
        // Update the cards array reference
        this.ndaCards = Array.from(document.querySelectorAll('.entry-card.nda-gated'));
    }
    
    animateLockIcons() {
        this.ndaLetters.forEach((letter, index) => {
            setTimeout(() => {
                letter.style.transform = 'scale(1.2)';
                setTimeout(() => {
                    letter.style.transform = '';
                }, 200);
            }, index * 100);
        });
    }
    
    setupKeyboardNavigation() {
        // Enhanced keyboard navigation for accessibility
        this.ndaLetters.forEach(letter => {
            letter.setAttribute('tabindex', '0');
        });
        
        // Focus management for modal
        this.modal?.addEventListener('keydown', (e) => {
            if (e.key === 'Tab') {
                this.handleTabNavigation(e);
            }
        });
    }
    
    handleTabNavigation(event) {
        const focusableElements = this.modal.querySelectorAll(
            'button, input, select, textarea, [tabindex]:not([tabindex="-1"])'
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
    
    // Public API for external control
    async reset() {
        try {
            // Call logout API if authenticated
            if (this.isAuthenticated && this.authToken) {
                await fetch('/api/auth/logout', {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${this.authToken}`
                    }
                });
            }
        } catch (error) {
            console.error('Error during logout:', error);
        }

        // Clear local state
        this.isAuthenticated = false;
        this.clearStoredAuth();
        this.currentCode = '';
        this.clearCode();
        this.clearMessages();
        this.updateLockState();

        // Re-lock all NDA cards
        this.ndaCards.forEach(card => {
            card.classList.remove('unlocked');
        });

        console.log('NDA session reset');
    }
    
    getAuthStatus() {
        return {
            isAuthenticated: this.isAuthenticated,
            currentCode: this.currentCode.replace(/./g, '*') // Masked for security
        };
    }
}

// Initialize the NDA system when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.ndaSystem = new NDAAccessSystem();
    
    // Global access for debugging (remove in production)
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
        console.log('NDA System available as window.ndaSystem');
        console.log('Demo code: 123456');
    }
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = NDAAccessSystem;
}
