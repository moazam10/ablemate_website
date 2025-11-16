/**
 * File Upload Handler for Aadhaar PDF uploads
 * Provides drag & drop, file validation, and preview functionality
 */

class FileUploadHandler {
    constructor() {
        this.maxFileSize = 5 * 1024 * 1024; // 5MB
        this.allowedTypes = ['application/pdf'];
        this.init();
    }
    
    init() {
        this.setupFileInputs();
        this.setupDragAndDrop();
    }
    
    setupFileInputs() {
        const fileInputs = document.querySelectorAll('input[type="file"]');
        
        fileInputs.forEach(input => {
            const uploadArea = input.closest('.upload-area');
            if (!uploadArea) return;
            
            // File selection handler
            input.addEventListener('change', (e) => {
                this.handleFileSelection(e.target, uploadArea);
            });
            
            // Click handler for upload area
            uploadArea.addEventListener('click', (e) => {
                if (e.target === uploadArea || uploadArea.contains(e.target)) {
                    input.click();
                }
            });
        });
    }
    
    setupDragAndDrop() {
        const uploadAreas = document.querySelectorAll('.upload-area');
        
        uploadAreas.forEach(area => {
            // Prevent default drag behaviors
            ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
                area.addEventListener(eventName, this.preventDefaults, false);
                document.body.addEventListener(eventName, this.preventDefaults, false);
            });
            
            // Highlight drop area when item is dragged over it
            ['dragenter', 'dragover'].forEach(eventName => {
                area.addEventListener(eventName, () => this.highlight(area), false);
            });
            
            ['dragleave', 'drop'].forEach(eventName => {
                area.addEventListener(eventName, () => this.unhighlight(area), false);
            });
            
            // Handle dropped files
            area.addEventListener('drop', (e) => {
                const files = e.dataTransfer.files;
                const input = area.querySelector('input[type="file"]');
                
                if (files.length > 0 && input) {
                    // Update input with dropped file
                    input.files = files;
                    this.handleFileSelection(input, area);
                }
            }, false);
        });
    }
    
    preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    highlight(area) {
        area.classList.add('dragover');
    }
    
    unhighlight(area) {
        area.classList.remove('dragover');
    }
    
    handleFileSelection(input, uploadArea) {
        const file = input.files[0];
        
        if (!file) {
            this.showPlaceholder(uploadArea);
            return;
        }
        
        // Validate file
        const validation = this.validateFile(file);
        
        if (!validation.isValid) {
            this.showError(uploadArea, validation.error);
            input.value = ''; // Clear invalid file
            return;
        }
        
        // Show preview
        this.showPreview(uploadArea, file);
        
        // Add upload progress animation
        this.showUploadProgress(uploadArea);
    }
    
    validateFile(file) {
        // Check file type
        if (!this.allowedTypes.includes(file.type)) {
            return {
                isValid: false,
                error: 'Only PDF files are allowed. Please select a valid Aadhaar PDF document.'
            };
        }
        
        // Check file size
        if (file.size > this.maxFileSize) {
            return {
                isValid: false,
                error: `File size (${this.formatFileSize(file.size)}) exceeds the 5MB limit. Please compress your PDF or use a smaller file.`
            };
        }
        
        // Check filename for suspicious content
        const filename = file.name.toLowerCase();
        const suspiciousWords = ['fake', 'sample', 'test', 'demo', 'specimen'];
        
        if (suspiciousWords.some(word => filename.includes(word))) {
            return {
                isValid: false,
                error: 'Please upload a genuine Aadhaar document. The filename suggests this may not be an authentic document.'
            };
        }
        
        return { isValid: true };
    }
    
    showPreview(uploadArea, file) {
        const placeholder = uploadArea.querySelector('.upload-placeholder');
        const preview = uploadArea.querySelector('.upload-preview');
        
        if (placeholder && preview) {
            placeholder.classList.add('d-none');
            preview.classList.remove('d-none');
            
            // Update preview content
            const fileName = preview.querySelector('.file-name');
            const fileSize = preview.querySelector('.file-size');
            
            if (fileName) fileName.textContent = file.name;
            if (fileSize) fileSize.textContent = this.formatFileSize(file.size);
        }
        
        // Remove any existing error messages
        this.clearErrors(uploadArea);
        
        // Add success styling
        uploadArea.classList.remove('border-danger');
        uploadArea.classList.add('border-success');
    }
    
    showPlaceholder(uploadArea) {
        const placeholder = uploadArea.querySelector('.upload-placeholder');
        const preview = uploadArea.querySelector('.upload-preview');
        
        if (placeholder && preview) {
            placeholder.classList.remove('d-none');
            preview.classList.add('d-none');
        }
        
        // Remove styling
        uploadArea.classList.remove('border-success', 'border-danger');
        this.clearErrors(uploadArea);
    }
    
    showError(uploadArea, errorMessage) {
        // Show placeholder instead of preview
        this.showPlaceholder(uploadArea);
        
        // Add error styling
        uploadArea.classList.remove('border-success');
        uploadArea.classList.add('border-danger');
        
        // Show error message
        let errorDiv = uploadArea.parentNode.querySelector('.file-upload-error');
        
        if (!errorDiv) {
            errorDiv = document.createElement('div');
            errorDiv.className = 'file-upload-error invalid-feedback d-block mt-2';
            uploadArea.parentNode.appendChild(errorDiv);
        }
        
        errorDiv.innerHTML = `<i class="fas fa-exclamation-triangle me-2"></i>${errorMessage}`;
        errorDiv.style.display = 'block';
    }
    
    clearErrors(uploadArea) {
        const errorDiv = uploadArea.parentNode.querySelector('.file-upload-error');
        if (errorDiv) {
            errorDiv.style.display = 'none';
        }
    }
    
    showUploadProgress(uploadArea) {
        // Add progress bar
        let progressBar = uploadArea.querySelector('.file-upload-progress');
        
        if (!progressBar) {
            progressBar = document.createElement('div');
            progressBar.className = 'file-upload-progress';
            uploadArea.appendChild(progressBar);
        }
        
        // Remove progress bar after animation
        setTimeout(() => {
            if (progressBar.parentNode) {
                progressBar.remove();
            }
        }, 2000);
    }
    
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }
    
    // Public method to get file validation status
    getFileStatus(input) {
        const file = input.files[0];
        if (!file) return { hasFile: false };
        
        const validation = this.validateFile(file);
        return {
            hasFile: true,
            isValid: validation.isValid,
            error: validation.error || null,
            file: file
        };
    }
}

// Initialize file upload handler when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.fileUploadHandler = new FileUploadHandler();
    
    // Add form validation enhancement
    const forms = document.querySelectorAll('form[enctype="multipart/form-data"]');
    
    forms.forEach(form => {
        form.addEventListener('submit', (e) => {
            const fileInputs = form.querySelectorAll('input[type="file"][required]');
            let hasErrors = false;
            
            fileInputs.forEach(input => {
                const status = window.fileUploadHandler.getFileStatus(input);
                
                if (!status.hasFile) {
                    e.preventDefault();
                    hasErrors = true;
                    
                    const uploadArea = input.closest('.upload-area');
                    if (uploadArea) {
                        window.fileUploadHandler.showError(uploadArea, 'Please upload your Aadhaar card PDF to continue.');
                    }
                } else if (!status.isValid) {
                    e.preventDefault();
                    hasErrors = true;
                }
            });
            
            if (!hasErrors) {
                // Show loading state
                const submitBtn = form.querySelector('button[type="submit"]');
                if (submitBtn) {
                    submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Processing & Verifying...';
                    submitBtn.disabled = true;
                }
            }
        });
    });
});

// Export for use in other scripts
window.FileUploadHandler = FileUploadHandler;