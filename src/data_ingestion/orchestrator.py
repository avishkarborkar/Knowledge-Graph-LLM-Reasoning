"""
Data Ingestion Orchestrator

Coordinates all data extractors and provides a unified interface for processing
different types of data sources.
"""

import os
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path

from .base_extractor import BaseExtractor, ProcessedDocument
from .pdf_extractor import PDFExtractor
from .csv_extractor import CSVExtractor
from .sql_extractor import SQLExtractor


class DataIngestionOrchestrator:
    """Orchestrates data ingestion from multiple sources."""
    
    def __init__(self, output_dir: str = "data/processed", chunk_size: int = 1000, overlap: int = 100):
        self.output_dir = output_dir
        self.chunk_size = chunk_size
        self.overlap = overlap
        
        # Initialize extractors
        self.extractors: List[BaseExtractor] = [
            PDFExtractor(chunk_size, overlap),
            CSVExtractor(chunk_size, overlap),
            SQLExtractor(chunk_size, overlap)
        ]
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
        self._setup_logging()
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
    
    def _setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('data_ingestion.log'),
                logging.StreamHandler()
            ]
        )
    
    def get_supported_extensions(self) -> List[str]:
        """Get list of supported file extensions."""
        extensions = []
        for extractor in self.extractors:
            if hasattr(extractor, 'can_process'):
                # This is a simplified approach - in practice, you'd want to check
                # what each extractor can actually process
                if isinstance(extractor, PDFExtractor):
                    extensions.append('.pdf')
                elif isinstance(extractor, CSVExtractor):
                    extensions.append('.csv')
                elif isinstance(extractor, SQLExtractor):
                    extensions.extend(['.db', '.sqlite', '.sqlite3'])
        return extensions
    
    def find_extractor(self, source: str) -> Optional[BaseExtractor]:
        """Find the appropriate extractor for a given source."""
        for extractor in self.extractors:
            if extractor.can_process(source):
                return extractor
        return None
    
    def process_single_source(self, source: str) -> Optional[ProcessedDocument]:
        """Process a single data source."""
        self.logger.info(f"Processing source: {source}")
        
        # Find appropriate extractor
        extractor = self.find_extractor(source)
        if not extractor:
            self.logger.error(f"No suitable extractor found for: {source}")
            return None
        
        try:
            # Extract and process
            processed_doc = extractor.extract(source)
            
            # Save to disk
            output_path = extractor.save_processed_document(processed_doc, self.output_dir)
            self.logger.info(f"Saved processed document to: {output_path}")
            
            return processed_doc
            
        except Exception as e:
            self.logger.error(f"Error processing {source}: {e}")
            return None
    
    def process_directory(self, directory_path: str, recursive: bool = True) -> List[ProcessedDocument]:
        """Process all supported files in a directory."""
        self.logger.info(f"Processing directory: {directory_path}")
        
        processed_docs = []
        supported_extensions = self.get_supported_extensions()
        
        # Walk through directory
        for root, dirs, files in os.walk(directory_path):
            if not recursive and root != directory_path:
                continue
            
            for file in files:
                file_path = os.path.join(root, file)
                file_ext = Path(file).suffix.lower()
                
                # Check if file is supported
                if file_ext in supported_extensions:
                    processed_doc = self.process_single_source(file_path)
                    if processed_doc:
                        processed_docs.append(processed_doc)
                else:
                    self.logger.debug(f"Skipping unsupported file: {file_path}")
        
        self.logger.info(f"Processed {len(processed_docs)} documents from directory")
        return processed_docs
    
    def process_multiple_sources(self, sources: List[str]) -> List[ProcessedDocument]:
        """Process multiple data sources."""
        self.logger.info(f"Processing {len(sources)} sources")
        
        processed_docs = []
        
        for source in sources:
            if os.path.isdir(source):
                # Process directory
                docs = self.process_directory(source)
                processed_docs.extend(docs)
            elif os.path.isfile(source):
                # Process single file
                doc = self.process_single_source(source)
                if doc:
                    processed_docs.append(doc)
            else:
                # Try as database connection string
                doc = self.process_single_source(source)
                if doc:
                    processed_docs.append(doc)
        
        self.logger.info(f"Successfully processed {len(processed_docs)} documents")
        return processed_docs
    
    def get_processing_summary(self, processed_docs: List[ProcessedDocument]) -> Dict[str, Any]:
        """Generate a summary of processed documents."""
        if not processed_docs:
            return {"message": "No documents processed"}
        
        summary = {
            "total_documents": len(processed_docs),
            "source_types": {},
            "total_chunks": 0,
            "total_content_length": 0,
            "processing_timestamp": datetime.now().isoformat(),
            "documents": []
        }
        
        for doc in processed_docs:
            # Count by source type
            source_type = doc.metadata.source_type
            summary["source_types"][source_type] = summary["source_types"].get(source_type, 0) + 1
            
            # Count chunks and content
            summary["total_chunks"] += len(doc.chunks)
            summary["total_content_length"] += len(doc.content)
            
            # Document details
            summary["documents"].append({
                "id": doc.id,
                "title": doc.title,
                "source": doc.source,
                "source_type": doc.metadata.source_type,
                "chunks": len(doc.chunks),
                "content_length": len(doc.content),
                "processing_timestamp": doc.processing_timestamp.isoformat()
            })
        
        return summary
    
    def validate_processed_documents(self, processed_docs: List[ProcessedDocument]) -> Dict[str, Any]:
        """Validate all processed documents."""
        validation_results = {
            "total_documents": len(processed_docs),
            "valid_documents": 0,
            "invalid_documents": 0,
            "validation_errors": []
        }
        
        for doc in processed_docs:
            try:
                # Use the base extractor's validation
                extractor = self.find_extractor(doc.source)
                if extractor and extractor.validate_document(doc):
                    validation_results["valid_documents"] += 1
                else:
                    validation_results["invalid_documents"] += 1
                    validation_results["validation_errors"].append({
                        "document_id": doc.id,
                        "source": doc.source,
                        "error": "Document validation failed"
                    })
            except Exception as e:
                validation_results["invalid_documents"] += 1
                validation_results["validation_errors"].append({
                    "document_id": doc.id,
                    "source": doc.source,
                    "error": str(e)
                })
        
        return validation_results
    
    def cleanup_processed_documents(self, processed_docs: List[ProcessedDocument]) -> None:
        """Clean up processed documents (optional - for memory management)."""
        for doc in processed_docs:
            # Clear large content to free memory
            doc.content = ""
            doc.chunks = []
        
        self.logger.info("Cleaned up processed documents")
    
    def export_processing_report(self, processed_docs: List[ProcessedDocument], 
                               output_file: str = "processing_report.json") -> str:
        """Export a detailed processing report."""
        import json
        
        report = {
            "processing_summary": self.get_processing_summary(processed_docs),
            "validation_results": self.validate_processed_documents(processed_docs),
            "export_timestamp": datetime.now().isoformat()
        }
        
        report_path = os.path.join(self.output_dir, output_file)
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Exported processing report to: {report_path}")
        return report_path
