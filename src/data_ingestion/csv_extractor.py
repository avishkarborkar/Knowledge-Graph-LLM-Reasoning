"""
CSV Extractor

Handles extraction of data and metadata from CSV files.
"""

import os
import pandas as pd
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

from .base_extractor import BaseExtractor, ProcessedDocument, DocumentMetadata, DocumentChunk


class CSVExtractor(BaseExtractor):
    """Extracts data and metadata from CSV files."""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 100):
        super().__init__(chunk_size, overlap)
        self.logger = logging.getLogger(__name__)
    
    def can_process(self, source: str) -> bool:
        """Check if this extractor can process the given source."""
        return source.lower().endswith('.csv') and os.path.exists(source)
    
    def extract(self, source: str) -> ProcessedDocument:
        """Extract and process data from the given CSV file."""
        if not self.can_process(source):
            raise ValueError(f"Cannot process {source} as a CSV file")
        
        self.logger.info(f"Processing CSV: {source}")
        
        # Read CSV file
        df = self._read_csv(source)
        
        # Extract text content (convert DataFrame to text)
        text_content = self._dataframe_to_text(df)
        
        # Extract metadata
        metadata = self._extract_metadata(source, df)
        
        # Create document metadata
        doc_metadata = DocumentMetadata(
            title=metadata.get('title', os.path.basename(source)),
            author=metadata.get('author'),
            created_date=metadata.get('created_date'),
            modified_date=metadata.get('modified_date'),
            language="en",
            file_size=os.path.getsize(source),
            page_count=None,  # Not applicable for CSV
            source_type="csv",
            tags=["csv", "data", "tabular"]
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
        
        self.logger.info(f"Successfully processed CSV: {source} -> {len(chunks)} chunks")
        return processed_doc
    
    def _read_csv(self, source: str) -> pd.DataFrame:
        """Read CSV file with pandas."""
        try:
            # Try to detect encoding
            encodings = ['utf-8', 'latin-1', 'cp1252']
            df = None
            
            for encoding in encodings:
                try:
                    df = pd.read_csv(source, encoding=encoding)
                    self.logger.info(f"Successfully read CSV with encoding: {encoding}")
                    break
                except UnicodeDecodeError:
                    continue
            
            if df is None:
                raise ValueError(f"Could not read CSV file with any encoding: {source}")
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error reading CSV file: {e}")
            raise
    
    def _dataframe_to_text(self, df: pd.DataFrame) -> str:
        """Convert DataFrame to text representation."""
        text_parts = []
        
        # Add column information
        text_parts.append("=== COLUMN INFORMATION ===")
        text_parts.append(f"Number of columns: {len(df.columns)}")
        text_parts.append(f"Number of rows: {len(df)}")
        text_parts.append("")
        
        # Add column names and data types
        text_parts.append("=== COLUMNS ===")
        for i, col in enumerate(df.columns, 1):
            dtype = str(df[col].dtype)
            non_null_count = df[col].count()
            text_parts.append(f"{i}. {col} ({dtype}) - {non_null_count} non-null values")
        text_parts.append("")
        
        # Add sample data
        text_parts.append("=== SAMPLE DATA ===")
        sample_size = min(10, len(df))
        sample_df = df.head(sample_size)
        
        # Convert sample to string representation
        sample_text = sample_df.to_string(index=False, max_cols=10, max_colwidth=50)
        text_parts.append(sample_text)
        text_parts.append("")
        
        # Add data summary
        text_parts.append("=== DATA SUMMARY ===")
        text_parts.append(df.describe().to_string())
        text_parts.append("")
        
        # Add full data (in chunks for large files)
        if len(df) <= 1000:  # For smaller files, include all data
            text_parts.append("=== FULL DATA ===")
            text_parts.append(df.to_string(index=False, max_cols=10, max_colwidth=50))
        else:
            text_parts.append("=== FIRST 1000 ROWS ===")
            text_parts.append(df.head(1000).to_string(index=False, max_cols=10, max_colwidth=50))
            text_parts.append("")
            text_parts.append("=== LAST 1000 ROWS ===")
            text_parts.append(df.tail(1000).to_string(index=False, max_cols=10, max_colwidth=50))
        
        return "\n".join(text_parts)
    
    def _extract_metadata(self, source: str, df: pd.DataFrame) -> Dict[str, Any]:
        """Extract metadata from CSV file and DataFrame."""
        metadata = {
            'title': os.path.basename(source),
            'file_size': os.path.getsize(source),
            'created_date': datetime.fromtimestamp(os.path.getctime(source)),
            'modified_date': datetime.fromtimestamp(os.path.getmtime(source)),
            'num_rows': len(df),
            'num_columns': len(df.columns),
            'column_names': list(df.columns),
            'data_types': {col: str(dtype) for col, dtype in df.dtypes.items()},
            'missing_values': df.isnull().sum().to_dict(),
            'memory_usage': int(df.memory_usage(deep=True).sum())
        }
        
        # Try to extract more metadata from file
        try:
            stat = os.stat(source)
            metadata.update({
                'created_date': datetime.fromtimestamp(stat.st_ctime),
                'modified_date': datetime.fromtimestamp(stat.st_mtime),
                'accessed_date': datetime.fromtimestamp(stat.st_atime)
            })
        except Exception as e:
            self.logger.warning(f"Could not extract file metadata: {e}")
        
        return metadata
    
    def get_dataframe(self, source: str) -> pd.DataFrame:
        """Get the raw DataFrame for further processing."""
        if not self.can_process(source):
            raise ValueError(f"Cannot process {source} as a CSV file")
        
        return self._read_csv(source)
    
    def get_column_info(self, source: str) -> Dict[str, Any]:
        """Get detailed information about columns."""
        df = self.get_dataframe(source)
        
        column_info = {}
        for col in df.columns:
            column_info[col] = {
                'dtype': str(df[col].dtype),
                'non_null_count': df[col].count(),
                'null_count': df[col].isnull().sum(),
                'unique_count': df[col].nunique(),
                'sample_values': df[col].dropna().head(5).tolist()
            }
        
        return column_info
