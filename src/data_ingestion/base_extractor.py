"""
Base Extractor Class

Defines the interface for all data extractors in the system.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os


@dataclass
class DocumentChunk:
    """Represents a chunk of text from a document."""
    chunk_id: str
    text: str
    start_char: int
    end_char: int
    metadata: Optional[Dict[str, Any]] = None


@dataclass
class DocumentMetadata:
    """Represents metadata about a document."""
    title: str
    author: Optional[str] = None
    created_date: Optional[datetime] = None
    modified_date: Optional[datetime] = None
    language: str = "en"
    file_size: Optional[int] = None
    page_count: Optional[int] = None
    source_type: str = "unknown"
    tags: Optional[List[str]] = None


@dataclass
class ProcessedDocument:
    """Represents a fully processed document."""
    id: str
    source: str
    title: str
    author: Optional[str]
    created_date: Optional[datetime]
    content: str
    metadata: DocumentMetadata
    chunks: List[DocumentChunk]
    processing_timestamp: datetime
    raw_metadata: Dict[str, Any]


class BaseExtractor(ABC):
    """Abstract base class for all data extractors."""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap
    
    @abstractmethod
    def can_process(self, source: str) -> bool:
        """Check if this extractor can process the given source."""
        pass
    
    @abstractmethod
    def extract(self, source: str) -> ProcessedDocument:
        """Extract and process data from the given source."""
        pass
    
    def generate_document_id(self, source: str, title: str) -> str:
        """Generate a unique document ID based on source and title."""
        content = f"{source}:{title}:{datetime.now().isoformat()}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def chunk_text(self, text: str) -> List[DocumentChunk]:
        """Split text into overlapping chunks."""
        chunks = []
        start = 0
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk_text = text[start:end]
            
            # Create chunk
            chunk = DocumentChunk(
                chunk_id=f"chunk_{len(chunks) + 1}",
                text=chunk_text,
                start_char=start,
                end_char=end
            )
            chunks.append(chunk)
            
            # Move to next chunk with overlap
            start = end - self.overlap if end < len(text) else end
        
        return chunks
    
    def save_processed_document(self, doc: ProcessedDocument, output_dir: str) -> str:
        """Save a processed document to disk."""
        os.makedirs(output_dir, exist_ok=True)
        
        # Convert datetime objects to ISO strings for JSON serialization
        def convert_datetime(obj):
            """Recursively convert datetime objects to ISO strings."""
            if isinstance(obj, datetime):
                return obj.isoformat()
            elif isinstance(obj, dict):
                return {key: convert_datetime(value) for key, value in obj.items()}
            elif isinstance(obj, list):
                return [convert_datetime(item) for item in obj]
            else:
                return obj
        
        doc_dict = {
            "id": doc.id,
            "source": doc.source,
            "title": doc.title,
            "author": doc.author,
            "created_date": doc.created_date.isoformat() if doc.created_date else None,
            "content": doc.content,
            "metadata": {
                "title": doc.metadata.title,
                "author": doc.metadata.author,
                "created_date": doc.metadata.created_date.isoformat() if doc.metadata.created_date else None,
                "modified_date": doc.metadata.modified_date.isoformat() if doc.metadata.modified_date else None,
                "language": doc.metadata.language,
                "file_size": doc.metadata.file_size,
                "page_count": doc.metadata.page_count,
                "source_type": doc.metadata.source_type,
                "tags": doc.metadata.tags
            },
            "chunks": [
                {
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "start_char": chunk.start_char,
                    "end_char": chunk.end_char,
                    "metadata": chunk.metadata
                }
                for chunk in doc.chunks
            ],
            "processing_timestamp": doc.processing_timestamp.isoformat(),
            "raw_metadata": convert_datetime(doc.raw_metadata)
        }
        
        # Create filename
        safe_title = "".join(c for c in doc.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_title = safe_title.replace(' ', '_')
        filename = f"{doc.id}_{safe_title}.json"
        filepath = os.path.join(output_dir, filename)
        
        # Save to disk
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(doc_dict, f, indent=2, ensure_ascii=False)
        
        return filepath
    
    def validate_document(self, doc: ProcessedDocument) -> bool:
        """Validate that a processed document meets quality standards."""
        if not doc.content or len(doc.content.strip()) == 0:
            return False
        
        if not doc.chunks or len(doc.chunks) == 0:
            return False
        
        if not doc.title or len(doc.title.strip()) == 0:
            return False
        
        return True
