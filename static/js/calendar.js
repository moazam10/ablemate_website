/**
 * Ablemate Calendar Enhancement
 * Enhanced datetime picker functionality with smart defaults and validation
 */

class AblemateCalendar {
    constructor() {
        this.timeSlots = {
            morning: { start: 9, end: 12, label: 'Morning (9 AM - 12 PM)' },
            afternoon: { start: 13, end: 17, label: 'Afternoon (1 PM - 5 PM)' },
            evening: { start: 18, end: 21, label: 'Evening (6 PM - 9 PM)' }
        };
        
        this.init();
    }
    
    init() {
        this.setupDateTimeEnhancements();
        this.setupTimeSlotSuggestions();
        this.setupDateValidation();
        this.setupBusinessHoursWarning();
    }
    
    setupDateTimeEnhancements() {
        const dateTimeInputs = document.querySelectorAll('.datetime-picker');
        
        dateTimeInputs.forEach(input => {
            // Set minimum date to current time
            this.setMinDateTime(input);
            
            // Add smart placeholder based on urgency
            this.updatePlaceholder(input);
            
            // Add visual indicators
            this.addVisualIndicators(input);
        });
    }
    
    setMinDateTime(input) {
        const now = new Date();
        // Add 1 hour buffer for minimum time
        now.setHours(now.getHours() + 1);
        now.setMinutes(0, 0, 0); // Round to nearest hour
        
        const minDateTime = this.formatDateTimeLocal(now);
        input.setAttribute('min', minDateTime);
        
        // Set a reasonable max date (6 months from now)
        const maxDate = new Date();
        maxDate.setMonth(maxDate.getMonth() + 6);
        input.setAttribute('max', this.formatDateTimeLocal(maxDate));
    }
    
    updatePlaceholder(input) {
        const urgencySelect = document.querySelector('[name="urgency_level"]');
        if (!urgencySelect) return;
        
        const urgencyLevel = parseInt(urgencySelect.value) || 1;
        const suggestions = {
            1: 'Flexible timing',
            2: 'Within a few days',
            3: 'Within 24 hours',
            4: 'Today if possible',
            5: 'As soon as possible'
        };
        
        input.setAttribute('title', suggestions[urgencyLevel]);
        
        // Update placeholder when urgency changes
        urgencySelect.addEventListener('change', () => {
            const newLevel = parseInt(urgencySelect.value) || 1;
            input.setAttribute('title', suggestions[newLevel]);
            
            // Auto-suggest time based on urgency
            if (newLevel >= 4 && !input.value) {
                this.suggestUrgentTime(input);
            }
        });
    }
    
    suggestUrgentTime(input) {
        const now = new Date();
        const suggested = new Date();
        
        // For urgent tasks, suggest next available hour
        if (now.getHours() < 17) {
            suggested.setHours(now.getHours() + 2, 0, 0, 0);
        } else {
            // If it's evening, suggest tomorrow morning
            suggested.setDate(now.getDate() + 1);
            suggested.setHours(9, 0, 0, 0);
        }
        
        input.value = this.formatDateTimeLocal(suggested);
        this.showSuggestionFeedback(input, 'Urgent time suggested');
    }
    
    addVisualIndicators(input) {
        const container = input.closest('.input-group') || input.parentNode;
        
        // Add status indicator
        const indicator = document.createElement('div');
        indicator.className = 'datetime-status-indicator';
        indicator.innerHTML = '<i class="fas fa-clock text-muted"></i>';
        
        // Insert after the input
        container.appendChild(indicator);
        
        // Update indicator based on input value
        input.addEventListener('change', () => {
            this.updateStatusIndicator(input, indicator);
        });
    }
    
    updateStatusIndicator(input, indicator) {
        if (!input.value) {
            indicator.innerHTML = '<i class="fas fa-clock text-muted"></i>';
            indicator.className = 'datetime-status-indicator';
            return;
        }
        
        const selectedDate = new Date(input.value);
        const now = new Date();
        const hoursUntil = (selectedDate - now) / (1000 * 60 * 60);
        
        if (hoursUntil < 0) {
            indicator.innerHTML = '<i class="fas fa-exclamation-triangle text-danger"></i>';
            indicator.className = 'datetime-status-indicator error';
            indicator.title = 'Selected time is in the past';
        } else if (hoursUntil < 2) {
            indicator.innerHTML = '<i class="fas fa-bolt text-warning"></i>';
            indicator.className = 'datetime-status-indicator urgent';
            indicator.title = 'Very urgent - less than 2 hours';
        } else if (hoursUntil < 24) {
            indicator.innerHTML = '<i class="fas fa-clock text-primary"></i>';
            indicator.className = 'datetime-status-indicator today';
            indicator.title = 'Scheduled for today';
        } else {
            indicator.innerHTML = '<i class="fas fa-check-circle text-success"></i>';
            indicator.className = 'datetime-status-indicator future';
            indicator.title = 'Good timing';
        }
    }
    
    setupTimeSlotSuggestions() {
        // Add time slot suggestions to the dropdown
        const dropdown = document.querySelector('.dropdown-menu');
        if (!dropdown) return;
        
        // Add divider
        const divider = document.createElement('li');
        divider.innerHTML = '<hr class="dropdown-divider">';
        dropdown.appendChild(divider);
        
        // Add time slot header
        const header = document.createElement('li');
        header.innerHTML = '<h6 class="dropdown-header">Suggested Times</h6>';
        dropdown.appendChild(header);
        
        // Add time slots
        Object.entries(this.timeSlots).forEach(([key, slot]) => {
            const item = document.createElement('li');
            item.innerHTML = `<a class="dropdown-item" href="#" data-time-slot="${key}">${slot.label}</a>`;
            dropdown.appendChild(item);
        });
        
        // Handle time slot clicks
        dropdown.addEventListener('click', (e) => {
            if (e.target.hasAttribute('data-time-slot')) {
                e.preventDefault();
                this.applyTimeSlot(e.target.getAttribute('data-time-slot'));
            }
        });
    }
    
    applyTimeSlot(slotKey) {
        const slot = this.timeSlots[slotKey];
        const input = document.querySelector('.datetime-picker');
        if (!input || !slot) return;
        
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);
        tomorrow.setHours(slot.start, 0, 0, 0);
        
        input.value = this.formatDateTimeLocal(tomorrow);
        this.showSuggestionFeedback(input, `${slot.label} selected`);
        
        // Update status indicator
        const indicator = input.parentNode.querySelector('.datetime-status-indicator');
        if (indicator) {
            this.updateStatusIndicator(input, indicator);
        }
    }
    
    setupDateValidation() {
        const form = document.getElementById('taskForm');
        if (!form) return;
        
        form.addEventListener('submit', (e) => {
            const input = form.querySelector('.datetime-picker');
            if (!input || !input.value) return;
            
            const selectedDate = new Date(input.value);
            const now = new Date();
            
            // Check if date is in the past
            if (selectedDate <= now) {
                e.preventDefault();
                this.showValidationError(input, 'Please select a future date and time');
                return;
            }
            
            // Check if it's very urgent (less than 30 minutes)
            const minutesUntil = (selectedDate - now) / (1000 * 60);
            if (minutesUntil < 30) {
                const confirmed = confirm(
                    'You\'ve selected a time less than 30 minutes from now. ' +
                    'This is very urgent. Are you sure this timing is necessary?'
                );
                if (!confirmed) {
                    e.preventDefault();
                    return;
                }
            }
        });
    }
    
    setupBusinessHoursWarning() {
        const input = document.querySelector('.datetime-picker');
        if (!input) return;
        
        input.addEventListener('change', () => {
            if (!input.value) return;
            
            const selectedDate = new Date(input.value);
            const hour = selectedDate.getHours();
            const day = selectedDate.getDay(); // 0 = Sunday, 6 = Saturday
            
            let warningMessage = '';
            
            // Check for weekend
            if (day === 0 || day === 6) {
                warningMessage = 'Note: You\'ve selected a weekend. Volunteer availability may be limited.';
            }
            // Check for late hours
            else if (hour < 7 || hour > 21) {
                warningMessage = 'Note: You\'ve selected outside typical hours (7 AM - 9 PM). Volunteer availability may be limited.';
            }
            
            if (warningMessage) {
                this.showBusinessHoursWarning(input, warningMessage);
            } else {
                this.hideBusinessHoursWarning(input);
            }
        });
    }
    
    showBusinessHoursWarning(input, message) {
        let warning = input.parentNode.querySelector('.business-hours-warning');
        
        if (!warning) {
            warning = document.createElement('div');
            warning.className = 'business-hours-warning alert alert-warning alert-sm mt-2';
            warning.style.fontSize = '0.875rem';
            input.parentNode.appendChild(warning);
        }
        
        warning.innerHTML = `<i class="fas fa-info-circle me-2"></i>${message}`;
        warning.style.display = 'block';
    }
    
    hideBusinessHoursWarning(input) {
        const warning = input.parentNode.querySelector('.business-hours-warning');
        if (warning) {
            warning.style.display = 'none';
        }
    }
    
    showValidationError(input, message) {
        input.classList.add('is-invalid');
        
        let feedback = input.parentNode.querySelector('.invalid-feedback');
        if (!feedback) {
            feedback = document.createElement('div');
            feedback.className = 'invalid-feedback';
            input.parentNode.appendChild(feedback);
        }
        
        feedback.textContent = message;
        feedback.style.display = 'block';
        
        // Focus the input
        input.focus();
        
        // Remove error after user makes changes
        input.addEventListener('change', () => {
            input.classList.remove('is-invalid');
            feedback.style.display = 'none';
        }, { once: true });
    }
    
    showSuggestionFeedback(input, message) {
        // Create temporary feedback element
        const feedback = document.createElement('div');
        feedback.className = 'suggestion-feedback';
        feedback.innerHTML = `<i class="fas fa-check text-success me-2"></i>${message}`;
        feedback.style.cssText = `
            position: absolute;
            top: -35px;
            left: 0;
            background: white;
            border: 1px solid #28a745;
            border-radius: 0.25rem;
            padding: 0.5rem;
            font-size: 0.875rem;
            color: #28a745;
            z-index: 1000;
            animation: suggestionFadeIn 0.3s ease;
        `;
        
        const container = input.closest('.input-group') || input.parentNode;
        container.style.position = 'relative';
        container.appendChild(feedback);
        
        // Remove after 3 seconds
        setTimeout(() => {
            if (feedback.parentNode) {
                feedback.remove();
            }
        }, 3000);
    }
    
    formatDateTimeLocal(date) {
        // Format date for datetime-local input
        const year = date.getFullYear();
        const month = (date.getMonth() + 1).toString().padStart(2, '0');
        const day = date.getDate().toString().padStart(2, '0');
        const hours = date.getHours().toString().padStart(2, '0');
        const minutes = date.getMinutes().toString().padStart(2, '0');
        
        return `${year}-${month}-${day}T${hours}:${minutes}`;
    }
}

// CSS for suggestion feedback animation
const style = document.createElement('style');
style.textContent = `
    @keyframes suggestionFadeIn {
        from {
            opacity: 0;
            transform: translateY(10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .datetime-status-indicator {
        position: absolute;
        right: 45px;
        top: 50%;
        transform: translateY(-50%);
        z-index: 10;
        pointer-events: none;
    }
    
    .datetime-status-indicator.error i {
        animation: pulse 1.5s infinite;
    }
    
    .datetime-status-indicator.urgent i {
        animation: flash 1s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    
    @keyframes flash {
        0%, 50% { opacity: 1; }
        25%, 75% { opacity: 0.3; }
    }
    
    .business-hours-warning {
        animation: slideIn 0.3s ease;
    }
    
    @keyframes slideIn {
        from {
            opacity: 0;
            transform: translateY(-10px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
`;
document.head.appendChild(style);

// Initialize calendar enhancements when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new AblemateCalendar();
});

// Export for use in other scripts
window.AblemateCalendar = AblemateCalendar;