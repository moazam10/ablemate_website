/**
 * Ablemate Main JavaScript
 * Handles global functionality and interactions
 */

// Global app configuration
const Ablemate = {
    config: {
        animationDuration: 300,
        notificationTimeout: 5000,
        mapDefaultZoom: 12
    },
    
    // Initialize the application
    init() {
        this.setupEventListeners();
        this.setupAnimations();
        this.setupNotifications();
        this.setupFormValidation();
        this.setupAccessibility();
        console.log('Ablemate application initialized');
    },
    
    // Setup global event listeners
    setupEventListeners() {
        // Smooth scrolling for anchor links
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
        
        // Back to top functionality
        this.createBackToTopButton();
        
        // Form submission loading states
        document.querySelectorAll('form').forEach(form => {
            form.addEventListener('submit', function() {
                const submitBtn = form.querySelector('button[type="submit"]');
                if (submitBtn) {
                    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing...';
                    submitBtn.disabled = true;
                }
            });
        });
        
        // Auto-dismiss alerts
        this.setupAlertDismissal();
        
        // Card hover effects
        this.setupCardEffects();
    },
    
    // Setup animations
    setupAnimations() {
        // Intersection Observer for fade-in animations
        if ('IntersectionObserver' in window) {
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('fade-in');
                        observer.unobserve(entry.target);
                    }
                });
            }, {
                threshold: 0.1,
                rootMargin: '0px 0px -50px 0px'
            });
            
            // Observe elements that should fade in
            document.querySelectorAll('.card, .feature-card, .step-card').forEach(el => {
                observer.observe(el);
            });
        }
        
        // Counter animations for statistics
        this.animateCounters();
    },
    
    // Setup notification system
    setupNotifications() {
        // Auto-hide notifications after timeout
        const notifications = document.querySelectorAll('.alert:not(.alert-permanent)');
        notifications.forEach(notification => {
            setTimeout(() => {
                if (notification.parentNode) {
                    this.fadeOut(notification, () => {
                        notification.remove();
                    });
                }
            }, this.config.notificationTimeout);
        });
    },
    
    // Setup form validation
    setupFormValidation() {
        // Real-time validation for forms
        document.querySelectorAll('input, textarea, select').forEach(field => {
            field.addEventListener('blur', () => {
                Ablemate.validateField(field);
            });
            
            // Password strength indicator
            if (field.type === 'password' && field.id !== 'currentPassword') {
                field.addEventListener('input', () => {
                    Ablemate.showPasswordStrength(field);
                });
            }
        });
        
        // Phone number formatting
        document.querySelectorAll('input[type="tel"]').forEach(field => {
            field.addEventListener('input', this.formatPhoneNumber);
        });
    },
    
    // Setup accessibility features
    setupAccessibility() {
        // Skip to main content link
        this.createSkipLink();
        
        // Focus management for modals
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('shown.bs.modal', function() {
                const firstInput = modal.querySelector('input, textarea, select, button');
                if (firstInput) {
                    firstInput.focus();
                }
            });
        });
        
        // Keyboard navigation for custom components
        this.setupKeyboardNavigation();
        
        // ARIA live region for dynamic content
        this.createLiveRegion();
    },
    
    // Validation functions
    validateField(field) {
        const value = field.value.trim();
        let isValid = true;
        let message = '';
        
        // Remove existing validation classes
        field.classList.remove('is-valid', 'is-invalid');
        
        // Required field validation
        if (field.hasAttribute('required') && !value) {
            isValid = false;
            message = 'This field is required';
        }
        
        // Email validation
        if (field.type === 'email' && value) {
            const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailPattern.test(value)) {
                isValid = false;
                message = 'Please enter a valid email address';
            }
        }
        
        // Phone validation
        if (field.type === 'tel' && value) {
            const phonePattern = /^\(?([0-9]{3})\)?[-. ]?([0-9]{3})[-. ]?([0-9]{4})$/;
            if (!phonePattern.test(value.replace(/\s/g, ''))) {
                isValid = false;
                message = 'Please enter a valid phone number';
            }
        }
        
        // Password validation
        if (field.type === 'password' && value) {
            if (value.length < 6) {
                isValid = false;
                message = 'Password must be at least 6 characters long';
            }
        }
        
        // Apply validation styling
        field.classList.add(isValid ? 'is-valid' : 'is-invalid');
        
        // Show/hide validation message
        this.showValidationMessage(field, message, isValid);
        
        return isValid;
    },
    
    showValidationMessage(field, message, isValid) {
        let feedback = field.parentNode.querySelector('.invalid-feedback, .valid-feedback');
        
        if (!feedback) {
            feedback = document.createElement('div');
            field.parentNode.appendChild(feedback);
        }
        
        feedback.className = isValid ? 'valid-feedback' : 'invalid-feedback';
        feedback.textContent = message;
        feedback.style.display = message ? 'block' : 'none';
    },
    
    showPasswordStrength(field) {
        const password = field.value;
        let strength = 0;
        
        // Calculate strength
        if (password.length >= 6) strength++;
        if (password.match(/[a-z]/)) strength++;
        if (password.match(/[A-Z]/)) strength++;
        if (password.match(/[0-9]/)) strength++;
        if (password.match(/[^a-zA-Z0-9]/)) strength++;
        
        // Create or update strength indicator
        let indicator = field.parentNode.querySelector('.password-strength');
        if (!indicator) {
            indicator = document.createElement('div');
            indicator.className = 'password-strength mt-1';
            field.parentNode.appendChild(indicator);
        }
        
        const strengthTexts = ['Very Weak', 'Weak', 'Fair', 'Good', 'Strong'];
        const strengthColors = ['danger', 'warning', 'info', 'success', 'success'];
        
        indicator.innerHTML = `
            <div class="progress" style="height: 4px;">
                <div class="progress-bar bg-${strengthColors[strength - 1] || 'danger'}" 
                     style="width: ${(strength / 5) * 100}%"></div>
            </div>
            <small class="text-${strengthColors[strength - 1] || 'danger'}">
                ${strengthTexts[strength - 1] || 'Too short'}
            </small>
        `;
    },
    
    formatPhoneNumber(e) {
        let value = e.target.value.replace(/\D/g, '');
        
        if (value.length >= 6) {
            value = value.replace(/(\d{3})(\d{3})(\d{4})/, '($1) $2-$3');
        } else if (value.length >= 3) {
            value = value.replace(/(\d{3})(\d{0,3})/, '($1) $2');
        }
        
        e.target.value = value;
    },
    
    // Animation helpers
    fadeOut(element, callback) {
        element.style.opacity = '1';
        element.style.transition = 'opacity 0.3s ease';
        element.style.opacity = '0';
        
        setTimeout(() => {
            if (callback) callback();
        }, 300);
    },
    
    fadeIn(element, callback) {
        element.style.opacity = '0';
        element.style.transition = 'opacity 0.3s ease';
        element.style.display = 'block';
        
        setTimeout(() => {
            element.style.opacity = '1';
            if (callback) callback();
        }, 10);
    },
    
    animateCounters() {
        const counters = document.querySelectorAll('[data-counter]');
        
        if ('IntersectionObserver' in window) {
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        this.animateCounter(entry.target);
                        observer.unobserve(entry.target);
                    }
                });
            });
            
            counters.forEach(counter => observer.observe(counter));
        } else {
            counters.forEach(counter => this.animateCounter(counter));
        }
    },
    
    animateCounter(element) {
        const target = parseInt(element.dataset.counter) || 0;
        const duration = 2000;
        const start = performance.now();
        
        const animate = (currentTime) => {
            const elapsed = currentTime - start;
            const progress = Math.min(elapsed / duration, 1);
            
            const current = Math.floor(progress * target);
            element.textContent = current.toLocaleString();
            
            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };
        
        requestAnimationFrame(animate);
    },
    
    // UI Helper functions
    createBackToTopButton() {
        const button = document.createElement('button');
        button.innerHTML = '<i class="fas fa-chevron-up"></i>';
        button.className = 'btn btn-primary position-fixed bottom-0 end-0 m-3 rounded-circle';
        button.style.cssText = 'z-index: 1050; width: 50px; height: 50px; display: none;';
        button.setAttribute('aria-label', 'Back to top');
        
        document.body.appendChild(button);
        
        button.addEventListener('click', () => {
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
        
        window.addEventListener('scroll', () => {
            if (window.pageYOffset > 300) {
                button.style.display = 'block';
            } else {
                button.style.display = 'none';
            }
        });
    },
    
    createSkipLink() {
        const skipLink = document.createElement('a');
        skipLink.href = '#main';
        skipLink.textContent = 'Skip to main content';
        skipLink.className = 'sr-only sr-only-focusable btn btn-primary position-absolute';
        skipLink.style.cssText = 'z-index: 2000; top: 10px; left: 10px;';
        
        document.body.insertBefore(skipLink, document.body.firstChild);
        
        // Add main landmark if it doesn't exist
        const main = document.querySelector('main');
        if (main && !main.id) {
            main.id = 'main';
        }
    },
    
    createLiveRegion() {
        const liveRegion = document.createElement('div');
        liveRegion.setAttribute('aria-live', 'polite');
        liveRegion.setAttribute('aria-atomic', 'true');
        liveRegion.className = 'sr-only';
        liveRegion.id = 'live-region';
        
        document.body.appendChild(liveRegion);
        
        // Global function to announce messages
        window.announceToScreenReader = (message) => {
            liveRegion.textContent = message;
            setTimeout(() => {
                liveRegion.textContent = '';
            }, 1000);
        };
    },
    
    setupAlertDismissal() {
        document.querySelectorAll('.alert-dismissible').forEach(alert => {
            const closeBtn = alert.querySelector('.btn-close');
            if (closeBtn) {
                closeBtn.addEventListener('click', () => {
                    this.fadeOut(alert, () => alert.remove());
                });
            }
        });
    },
    
    setupCardEffects() {
        document.querySelectorAll('.card').forEach(card => {
            card.addEventListener('mouseenter', function() {
                this.style.transform = 'translateY(-2px)';
            });
            
            card.addEventListener('mouseleave', function() {
                this.style.transform = 'translateY(0)';
            });
        });
    },
    
    setupKeyboardNavigation() {
        // Add keyboard support for custom dropdowns and interactive elements
        document.addEventListener('keydown', (e) => {
            // Escape key closes modals
            if (e.key === 'Escape') {
                const openModal = document.querySelector('.modal.show');
                if (openModal) {
                    bootstrap.Modal.getInstance(openModal).hide();
                }
            }
            
            // Enter/Space for buttons with custom behavior
            if ((e.key === 'Enter' || e.key === ' ') && e.target.hasAttribute('data-bs-toggle')) {
                e.preventDefault();
                e.target.click();
            }
        });
    },
    
    // Utility functions
    showNotification(message, type = 'info', timeout = 5000) {
        const notification = document.createElement('div');
        notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        notification.style.cssText = 'top: 20px; right: 20px; z-index: 1060; min-width: 300px;';
        notification.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(notification);
        
        // Auto-remove after timeout
        setTimeout(() => {
            if (notification.parentNode) {
                this.fadeOut(notification, () => notification.remove());
            }
        }, timeout);
        
        // Announce to screen readers
        if (window.announceToScreenReader) {
            window.announceToScreenReader(message);
        }
    },
    
    loadingState(element, loading = true) {
        if (loading) {
            element.dataset.originalText = element.innerHTML;
            element.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Loading...';
            element.disabled = true;
        } else {
            element.innerHTML = element.dataset.originalText || element.innerHTML;
            element.disabled = false;
            delete element.dataset.originalText;
        }
    },
    
    // Location services
    getCurrentLocation() {
        return new Promise((resolve, reject) => {
            if (!navigator.geolocation) {
                reject(new Error('Geolocation is not supported'));
                return;
            }
            
            navigator.geolocation.getCurrentPosition(
                (position) => {
                    resolve({
                        lat: position.coords.latitude,
                        lng: position.coords.longitude,
                        accuracy: position.coords.accuracy
                    });
                },
                (error) => {
                    reject(error);
                },
                {
                    enableHighAccuracy: true,
                    timeout: 10000,
                    maximumAge: 300000 // 5 minutes
                }
            );
        });
    }
};

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    Ablemate.init();
});

// Export for global access
window.Ablemate = Ablemate;

// Service Worker registration for PWA capabilities
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        navigator.serviceWorker.register('/sw.js')
            .then((registration) => {
                console.log('SW registered: ', registration);
            })
            .catch((registrationError) => {
                console.log('SW registration failed: ', registrationError);
            });
    });
}

// Error handling
window.addEventListener('error', (e) => {
    console.error('Global error:', e.error);
    // You could send this to an error reporting service
});

window.addEventListener('unhandledrejection', (e) => {
    console.error('Unhandled promise rejection:', e.reason);
    // You could send this to an error reporting service
});
