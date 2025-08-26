"""
PDF Extractor

Handles extraction of text and metadata from PDF files.
"""

import os
import PyPDF2
import pdfplumber
from typing import Dict, Any, Optional
from datetime import datetime
import logging

from .base_extractor import BaseExtractor, ProcessedDocument, DocumentMetadata, DocumentChunk


class PDFExtractor(BaseExtractor):
    """Extracts text and metadata from PDF files."""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 100):
        super().__init__(chunk_size, overlap)
        self.logger = logging.getLogger(__name__)
    
    def can_process(self, source: str) -> bool:
        """Check if this extractor can process the given source."""
        return source.lower().endswith('.pdf') and os.path.exists(source)
    
    def extract(self, source: str) -> ProcessedDocument:
        """Extract and process data from the given PDF file."""
        if not self.can_process(source):
            raise ValueError(f"Cannot process {source} as a PDF file")
        
        self.logger.info(f"Processing PDF: {source}")
        
        # Extract text using pdfplumber (better for complex layouts)
        text_content = self._extract_text_with_pdfplumber(source)
        
        # Extract metadata using PyPDF2
        metadata = self._extract_metadata_with_pypdf2(source)
        
        # Create document metadata
        doc_metadata = DocumentMetadata(
            title=metadata.get('title', os.path.basename(source)),
            author=metadata.get('author'),
            created_date=self._parse_date(metadata.get('creation_date')),
            modified_date=self._parse_date(metadata.get('modification_date')),
            language="en",  # Default assumption
            file_size=os.path.getsize(source),
            page_count=metadata.get('page_count'),
            source_type="pdf",
            tags=["pdf", "document"]
        )
        
        # Generate document ID
        doc_id = self.generate_document_id(source, doc_metadata.title)
        
        # Create chunks
        chunks = self.chunk_text(text_content)
        
        # Create processed document
        processed_doc = ProcessedDocument(
            id=doc_id,
            source=source,
            title=doc_metadata.title,
            author=doc_metadata.author,
            created_date=doc_metadata.created_date,
            content=text_content,
            metadata=doc_metadata,
            chunks=chunks,
            processing_timestamp=datetime.now(),
            raw_metadata=metadata
        )
        
        # Validate document
        if not self.validate_document(processed_doc):
            raise ValueError(f"Failed to validate processed document: {source}")
        
        self.logger.info(f"Successfully processed PDF: {source} -> {len(chunks)} chunks")
        return processed_doc
    
    def _extract_text_with_pdfplumber(self, source: str) -> str:
        """Extract text using pdfplumber for better layout handling."""
        text_parts = []
        
        try:
            with pdfplumber.open(source) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"--- Page {page_num} ---\n{page_text}\n")
                    else:
                        self.logger.warning(f"No text extracted from page {page_num}")
        except Exception as e:
            self.logger.error(f"Error extracting text with pdfplumber: {e}")
            # Fallback to PyPDF2
            text_parts = [self._extract_text_with_pypdf2(source)]
        
        return "\n".join(text_parts)
    
    def _extract_text_with_pypdf2(self, source: str) -> str:
        """Extract text using PyPDF2 as fallback."""
        text_parts = []
        
        try:
            with open(source, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page_num, page in enumerate(pdf_reader.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(f"--- Page {page_num} ---\n{page_text}\n")
        except Exception as e:
            self.logger.error(f"Error extracting text with PyPDF2: {e}")
            raise
        
        return "\n".join(text_parts)
    
    def _extract_metadata_with_pypdf2(self, source: str) -> Dict[str, Any]:
        """Extract metadata using PyPDF2."""
        metadata = {}
        
        try:
            with open(source, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # Get document info
                if pdf_reader.metadata:
                    info = pdf_reader.metadata
                    metadata.update({
                        'title': info.get('/Title'),
                        'author': info.get('/Author'),
                        'subject': info.get('/Subject'),
                        'creator': info.get('/Creator'),
                        'producer': info.get('/Producer'),
                        'creation_date': info.get('/CreationDate'),
                        'modification_date': info.get('/ModDate')
                    })
                
                # Get page count
                metadata['page_count'] = len(pdf_reader.pages)
                
        except Exception as e:
            self.logger.error(f"Error extracting metadata: {e}")
        
        return metadata
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse PDF date string to datetime object."""
        if not date_str:
            return None
        
        try:
            # PDF dates are in format: D:YYYYMMDDHHmmSSOHH'mm'
            if date_str.startswith('D:'):
                date_str = date_str[2:]  # Remove 'D:' prefix
            
            # Extract year, month, day
            year = int(date_str[:4])
            month = int(date_str[4:6])
            day = int(date_str[6:8])
            
            # Extract hour, minute, second if available
            hour = int(date_str[8:10]) if len(date_str) > 8 else 0
            minute = int(date_str[10:12]) if len(date_str) > 10 else 0
            second = int(date_str[12:14]) if len(date_str) > 12 else 0
            
            return datetime(year, month, day, hour, minute, second)
        except (ValueError, IndexError):
            self.logger.warning(f"Could not parse date: {date_str}")
            return None
