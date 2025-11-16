"""
Aadhaar Card Verification Service
Handles PDF upload, validation, and basic authenticity checks without accessing government APIs
"""

import os
import re
import uuid
import hashlib
from datetime import datetime
from werkzeug.utils import secure_filename
import PyPDF2
from PIL import Image
import io
import fitz  # PyMuPDF for better PDF processing

class AadhaarVerificationService:
    def __init__(self, upload_folder='uploads/aadhaar'):
        self.upload_folder = upload_folder
        self.allowed_extensions = {'pdf'}
        self.max_file_size = 5 * 1024 * 1024  # 5MB
        
        # Create upload directory if it doesn't exist
        os.makedirs(upload_folder, exist_ok=True)
        
        # Aadhaar validation patterns
        self.aadhaar_patterns = [
            r'\b\d{4}\s*\d{4}\s*\d{4}\b',  # Standard format: XXXX XXXX XXXX
            r'\b\d{12}\b',  # Continuous format: XXXXXXXXXXXX
        ]
        
        # Expected keywords/phrases in legitimate Aadhaar cards
        self.expected_keywords = [
            'government of india',
            'unique identification authority',
            'aadhaar',
            'uid',
            'date of birth',
            'dob',
            'address',
            'enrolment no',
            'enrollment no'
        ]
        
        # Suspicious patterns that might indicate fake documents
        self.suspicious_patterns = [
            r'sample',
            r'specimen',
            r'demo',
            r'test',
            r'fake',
            r'duplicate'
        ]
    
    def verify_pdf_document(self, file_path, user_details=None):
        """
        Comprehensive verification of Aadhaar PDF document
        Returns verification result with detailed analysis
        """
        verification_result = {
            'is_valid': False,
            'confidence_score': 0,
            'issues': [],
            'extracted_info': {},
            'security_checks': {
                'file_integrity': False,
                'content_analysis': False,
                'format_validation': False,
                'aadhaar_number_found': False,
                'keyword_match': False
            }
        }
        
        try:
            # File integrity checks
            if not self._check_file_integrity(file_path):
                verification_result['issues'].append('File integrity check failed')
                return verification_result
            
            verification_result['security_checks']['file_integrity'] = True
            
            # Extract and analyze PDF content
            extracted_text = self._extract_pdf_text(file_path)
            if not extracted_text:
                verification_result['issues'].append('Unable to extract readable text from PDF')
                return verification_result
            
            # Format validation
            if self._validate_pdf_format(file_path):
                verification_result['security_checks']['format_validation'] = True
            else:
                verification_result['issues'].append('Invalid PDF format or structure')
            
            # Content analysis
            content_analysis = self._analyze_content(extracted_text)
            verification_result['extracted_info'] = content_analysis['extracted_info']
            verification_result['security_checks']['content_analysis'] = content_analysis['is_valid_content']
            
            # Aadhaar number validation
            aadhaar_numbers = self._extract_aadhaar_numbers(extracted_text)
            if aadhaar_numbers:
                verification_result['security_checks']['aadhaar_number_found'] = True
                verification_result['extracted_info']['aadhaar_numbers'] = aadhaar_numbers
                
                # Validate Aadhaar number using Verhoeff algorithm
                for aadhaar in aadhaar_numbers:
                    if self._validate_aadhaar_checksum(aadhaar):
                        verification_result['extracted_info']['valid_aadhaar'] = aadhaar
                        break
            else:
                verification_result['issues'].append('No valid Aadhaar number found')
            
            # Keyword matching
            keyword_score = self._check_expected_keywords(extracted_text)
            if keyword_score >= 0.3:  # At least 30% keyword match
                verification_result['security_checks']['keyword_match'] = True
            else:
                verification_result['issues'].append('Document does not contain expected Aadhaar keywords')
            
            # Suspicious content detection
            suspicious_content = self._detect_suspicious_content(extracted_text)
            if suspicious_content:
                verification_result['issues'].extend([f'Suspicious content detected: {item}' for item in suspicious_content])
            
            # Calculate confidence score
            verification_result['confidence_score'] = self._calculate_confidence_score(verification_result)
            
            # Final validation decision
            verification_result['is_valid'] = (
                verification_result['confidence_score'] >= 0.7 and
                verification_result['security_checks']['aadhaar_number_found'] and
                verification_result['security_checks']['keyword_match'] and
                len(suspicious_content) == 0
            )
            
            # Cross-reference with user details if provided
            if user_details:
                self._cross_reference_user_details(verification_result, user_details)
            
        except Exception as e:
            verification_result['issues'].append(f'Verification error: {str(e)}')
        
        return verification_result
    
    def save_uploaded_file(self, file):
        """Save uploaded file with secure filename and return file path"""
        if not self._allowed_file(file.filename):
            raise ValueError('Invalid file type. Only PDF files are allowed.')
        
        if not self._check_file_size(file):
            raise ValueError('File size exceeds 5MB limit.')
        
        # Generate secure filename
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        file_path = os.path.join(self.upload_folder, unique_filename)
        
        # Save file
        file.save(file_path)
        return file_path, unique_filename
    
    def _allowed_file(self, filename):
        """Check if file extension is allowed"""
        return '.' in filename and \
               filename.rsplit('.', 1)[1].lower() in self.allowed_extensions
    
    def _check_file_size(self, file):
        """Check if file size is within limits"""
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        return file_size <= self.max_file_size
    
    def _check_file_integrity(self, file_path):
        """Basic file integrity checks"""
        try:
            # Check if file exists and is readable
            if not os.path.exists(file_path) or not os.access(file_path, os.R_OK):
                return False
            
            # Try to open as PDF
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                # Check if PDF has at least one page
                return len(pdf_reader.pages) > 0
        
        except Exception:
            return False
    
    def _extract_pdf_text(self, file_path):
        """Extract text from PDF using multiple methods for better accuracy"""
        extracted_text = ""
        
        try:
            # Method 1: PyMuPDF (more accurate for complex PDFs)
            doc = fitz.open(file_path)
            for page in doc:
                extracted_text += page.get_text()
            doc.close()
        except Exception:
            pass
        
        # Method 2: PyPDF2 as fallback
        if not extracted_text.strip():
            try:
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page in pdf_reader.pages:
                        extracted_text += page.extract_text()
            except Exception:
                pass
        
        return extracted_text.lower()
    
    def _validate_pdf_format(self, file_path):
        """Validate PDF format and structure"""
        try:
            with open(file_path, 'rb') as file:
                # Check PDF header
                header = file.read(8)
                if not header.startswith(b'%PDF-'):
                    return False
                
                # Basic PDF structure validation using PyPDF2
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Check if PDF is encrypted (Aadhaar PDFs are typically not encrypted)
                if pdf_reader.is_encrypted:
                    return False
                
                # Check page count (Aadhaar is typically 1-2 pages)
                page_count = len(pdf_reader.pages)
                if page_count < 1 or page_count > 3:
                    return False
                
                return True
        
        except Exception:
            return False
    
    def _analyze_content(self, text):
        """Analyze extracted text for Aadhaar-specific content"""
        analysis = {
            'is_valid_content': False,
            'extracted_info': {}
        }
        
        # Extract name (look for patterns after common keywords)
        name_patterns = [
            r'name[:\s]+([a-z\s]+)',
            r'holder[:\s]+([a-z\s]+)',
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, text)
            if match:
                name = match.group(1).strip().title()
                if len(name) > 2:
                    analysis['extracted_info']['name'] = name
                    break
        
        # Extract date of birth
        dob_patterns = [
            r'dob[:\s]+(\d{2}[/-]\d{2}[/-]\d{4})',
            r'date of birth[:\s]+(\d{2}[/-]\d{2}[/-]\d{4})',
            r'birth[:\s]+(\d{2}[/-]\d{2}[/-]\d{4})',
        ]
        
        for pattern in dob_patterns:
            match = re.search(pattern, text)
            if match:
                analysis['extracted_info']['dob'] = match.group(1)
                break
        
        # Extract gender
        if re.search(r'\b(male|female|transgender)\b', text):
            gender_match = re.search(r'\b(male|female|transgender)\b', text)
            analysis['extracted_info']['gender'] = gender_match.group(1).title()
        
        # Check for address indicators
        address_keywords = ['address', 'house', 'street', 'city', 'state', 'pin', 'pincode']
        address_found = any(keyword in text for keyword in address_keywords)
        if address_found:
            analysis['extracted_info']['has_address'] = True
        
        # Content validity check
        required_elements = ['name', 'dob']
        found_elements = sum(1 for element in required_elements if element in analysis['extracted_info'])
        analysis['is_valid_content'] = found_elements >= 1
        
        return analysis
    
    def _extract_aadhaar_numbers(self, text):
        """Extract potential Aadhaar numbers from text"""
        aadhaar_numbers = []
        
        for pattern in self.aadhaar_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                # Clean the number (remove spaces and non-digits)
                clean_number = re.sub(r'\D', '', match)
                if len(clean_number) == 12:
                    aadhaar_numbers.append(clean_number)
        
        return list(set(aadhaar_numbers))  # Remove duplicates
    
    def _validate_aadhaar_checksum(self, aadhaar_number):
        """Validate Aadhaar number using Verhoeff algorithm"""
        # Verhoeff algorithm lookup tables
        multiplication_table = [
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
            [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
            [2, 3, 4, 0, 1, 7, 8, 9, 5, 6],
            [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
            [4, 0, 1, 2, 3, 9, 5, 6, 7, 8],
            [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
            [6, 5, 9, 8, 7, 1, 0, 4, 3, 2],
            [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
            [8, 7, 6, 5, 9, 3, 2, 1, 0, 4],
            [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]
        ]
        
        permutation_table = [
            [0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
            [1, 5, 7, 6, 2, 8, 3, 0, 9, 4],
            [5, 8, 0, 3, 7, 9, 6, 1, 4, 2],
            [8, 9, 1, 6, 0, 4, 3, 5, 2, 7],
            [9, 4, 5, 3, 1, 2, 6, 8, 7, 0],
            [4, 2, 8, 6, 5, 7, 3, 9, 0, 1],
            [2, 7, 9, 3, 8, 0, 6, 4, 1, 5],
            [7, 0, 4, 6, 9, 1, 3, 2, 5, 8]
        ]
        
        # Validate length
        if len(aadhaar_number) != 12 or not aadhaar_number.isdigit():
            return False
        
        # Apply Verhoeff algorithm
        check = 0
        for i, digit in enumerate(reversed(aadhaar_number)):
            check = multiplication_table[check][permutation_table[i % 8][int(digit)]]
        
        return check == 0
    
    def _check_expected_keywords(self, text):
        """Check for expected keywords in Aadhaar documents"""
        found_keywords = 0
        total_keywords = len(self.expected_keywords)
        
        for keyword in self.expected_keywords:
            if keyword in text:
                found_keywords += 1
        
        return found_keywords / total_keywords if total_keywords > 0 else 0
    
    def _detect_suspicious_content(self, text):
        """Detect suspicious patterns that might indicate fake documents"""
        suspicious_found = []
        
        for pattern in self.suspicious_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                suspicious_found.append(pattern)
        
        return suspicious_found
    
    def _calculate_confidence_score(self, verification_result):
        """Calculate overall confidence score based on various checks"""
        score = 0.0
        max_score = 1.0
        
        # Security checks weight
        security_weights = {
            'file_integrity': 0.15,
            'content_analysis': 0.25,
            'format_validation': 0.15,
            'aadhaar_number_found': 0.3,
            'keyword_match': 0.15
        }
        
        for check, weight in security_weights.items():
            if verification_result['security_checks'].get(check, False):
                score += weight
        
        # Penalty for issues
        issue_penalty = len(verification_result['issues']) * 0.1
        score = max(0, score - issue_penalty)
        
        return min(score, max_score)
    
    def _cross_reference_user_details(self, verification_result, user_details):
        """Cross-reference extracted information with user-provided details"""
        extracted_info = verification_result['extracted_info']
        
        # Name matching (basic fuzzy matching)
        if 'name' in extracted_info and user_details.get('first_name') and user_details.get('last_name'):
            user_full_name = f"{user_details['first_name']} {user_details['last_name']}".lower()
            extracted_name = extracted_info['name'].lower()
            
            # Simple word matching
            user_words = set(user_full_name.split())
            extracted_words = set(extracted_name.split())
            
            if user_words.intersection(extracted_words):
                verification_result['extracted_info']['name_match'] = True
            else:
                verification_result['issues'].append('Name mismatch with provided user details')
        
        # Add cross-reference score
        if verification_result['extracted_info'].get('name_match'):
            verification_result['confidence_score'] = min(1.0, verification_result['confidence_score'] + 0.1)

def get_verification_status_badge(status):
    """Get HTML badge for verification status"""
    status_badges = {
        'pending': '<span class="badge bg-warning">Pending Verification</span>',
        'verified': '<span class="badge bg-success">Verified</span>',
        'rejected': '<span class="badge bg-danger">Rejected</span>'
    }
    return status_badges.get(status, '<span class="badge bg-secondary">Unknown</span>')