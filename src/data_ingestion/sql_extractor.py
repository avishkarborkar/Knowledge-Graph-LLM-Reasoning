"""
SQL Extractor

Handles extraction of data and metadata from SQL databases.
"""

import os
import sqlite3
import psycopg2
from typing import Dict, Any, Optional, List, Union
from datetime import datetime
import logging
import json

from .base_extractor import BaseExtractor, ProcessedDocument, DocumentMetadata, DocumentChunk


class SQLExtractor(BaseExtractor):
    """Extracts data and metadata from SQL databases."""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 100):
        super().__init__(chunk_size, overlap)
        self.logger = logging.getLogger(__name__)
        self.connection = None
    
    def can_process(self, source: str) -> bool:
        """Check if this extractor can process the given source."""
        # Check if it's a database connection string or file
        if source.startswith(('postgresql://', 'postgres://', 'mysql://', 'sqlite://')):
            return True
        # Check if it's a SQLite file
        if source.endswith('.db') or source.endswith('.sqlite') or source.endswith('.sqlite3'):
            return True
        return False
    
    def extract(self, source: str) -> ProcessedDocument:
        """Extract and process data from the given SQL database."""
        if not self.can_process(source):
            raise ValueError(f"Cannot process {source} as a SQL database")
        
        self.logger.info(f"Processing SQL database: {source}")
        
        # Connect to database
        self._connect(source)
        
        # Extract schema and data
        schema_info = self._extract_schema()
        sample_data = self._extract_sample_data()
        
        # Combine into text content
        text_content = self._combine_schema_and_data(schema_info, sample_data)
        
        # Extract metadata
        metadata = self._extract_metadata(source, schema_info)
        
        # Create document metadata
        doc_metadata = DocumentMetadata(
            title=metadata.get('title', f"Database: {source}"),
            author=metadata.get('author'),
            created_date=metadata.get('created_date'),
            modified_date=metadata.get('modified_date'),
            language="en",
            file_size=metadata.get('file_size'),
            page_count=None,  # Not applicable for databases
            source_type="sql_database",
            tags=["sql", "database", "schema"]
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
        
        # Close connection
        self._disconnect()
        
        self.logger.info(f"Successfully processed SQL database: {source} -> {len(chunks)} chunks")
        return processed_doc
    
    def _connect(self, source: str):
        """Connect to the database."""
        try:
            if source.startswith('sqlite://'):
                # SQLite connection
                db_path = source.replace('sqlite://', '')
                self.connection = sqlite3.connect(db_path)
                self.db_type = 'sqlite'
            elif source.startswith(('postgresql://', 'postgres://')):
                # PostgreSQL connection
                self.connection = psycopg2.connect(source)
                self.db_type = 'postgresql'
            elif source.endswith(('.db', '.sqlite', '.sqlite3')):
                # SQLite file
                self.connection = sqlite3.connect(source)
                self.db_type = 'sqlite'
            else:
                raise ValueError(f"Unsupported database type: {source}")
            
            self.logger.info(f"Connected to {self.db_type} database")
            
        except Exception as e:
            self.logger.error(f"Error connecting to database: {e}")
            raise
    
    def _disconnect(self):
        """Disconnect from the database."""
        if self.connection:
            self.connection.close()
            self.connection = None
    
    def _extract_schema(self) -> Dict[str, Any]:
        """Extract database schema information."""
        schema_info = {
            'tables': {},
            'views': {},
            'indexes': {},
            'total_tables': 0,
            'total_views': 0
        }
        
        try:
            cursor = self.connection.cursor()
            
            if self.db_type == 'sqlite':
                # Get tables
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = cursor.fetchall()
                
                for table in tables:
                    table_name = table[0]
                    schema_info['tables'][table_name] = self._get_sqlite_table_info(cursor, table_name)
                
                # Get views
                cursor.execute("SELECT name FROM sqlite_master WHERE type='view'")
                views = cursor.fetchall()
                
                for view in views:
                    view_name = view[0]
                    schema_info['views'][view_name] = self._get_sqlite_view_info(cursor, view_name)
                
            elif self.db_type == 'postgresql':
                # Get tables
                cursor.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                """)
                tables = cursor.fetchall()
                
                for table in tables:
                    table_name = table[0]
                    schema_info['tables'][table_name] = self._get_postgresql_table_info(cursor, table_name)
                
                # Get views
                cursor.execute("""
                    SELECT table_name 
                    FROM information_schema.views 
                    WHERE table_schema = 'public'
                """)
                views = cursor.fetchall()
                
                for view in views:
                    view_name = view[0]
                    schema_info['views'][view_name] = self._get_postgresql_view_info(cursor, view_name)
            
            schema_info['total_tables'] = len(schema_info['tables'])
            schema_info['total_views'] = len(schema_info['views'])
            
            cursor.close()
            
        except Exception as e:
            self.logger.error(f"Error extracting schema: {e}")
        
        return schema_info
    
    def _get_sqlite_table_info(self, cursor, table_name: str) -> Dict[str, Any]:
        """Get SQLite table information."""
        table_info = {
            'columns': [],
            'row_count': 0,
            'sql': ''
        }
        
        try:
            # Get column information
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()
            
            for col in columns:
                table_info['columns'].append({
                    'name': col[1],
                    'type': col[2],
                    'not_null': bool(col[3]),
                    'default': col[4],
                    'primary_key': bool(col[5])
                })
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            table_info['row_count'] = cursor.fetchone()[0]
            
            # Get table creation SQL
            cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{table_name}'")
            result = cursor.fetchone()
            if result:
                table_info['sql'] = result[0]
            
        except Exception as e:
            self.logger.error(f"Error getting SQLite table info for {table_name}: {e}")
        
        return table_info
    
    def _get_postgresql_table_info(self, cursor, table_name: str) -> Dict[str, Any]:
        """Get PostgreSQL table information."""
        table_info = {
            'columns': [],
            'row_count': 0
        }
        
        try:
            # Get column information
            cursor.execute(f"""
                SELECT column_name, data_type, is_nullable, column_default
                FROM information_schema.columns
                WHERE table_name = '{table_name}' AND table_schema = 'public'
                ORDER BY ordinal_position
            """)
            columns = cursor.fetchall()
            
            for col in columns:
                table_info['columns'].append({
                    'name': col[0],
                    'type': col[1],
                    'nullable': col[2] == 'YES',
                    'default': col[3]
                })
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            table_info['row_count'] = cursor.fetchone()[0]
            
        except Exception as e:
            self.logger.error(f"Error getting PostgreSQL table info for {table_name}: {e}")
        
        return table_info
    
    def _get_sqlite_view_info(self, cursor, view_name: str) -> Dict[str, Any]:
        """Get SQLite view information."""
        view_info = {
            'sql': ''
        }
        
        try:
            cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='view' AND name='{view_name}'")
            result = cursor.fetchone()
            if result:
                view_info['sql'] = result[0]
        except Exception as e:
            self.logger.error(f"Error getting SQLite view info for {view_name}: {e}")
        
        return view_info
    
    def _get_postgresql_view_info(self, cursor, view_name: str) -> Dict[str, Any]:
        """Get PostgreSQL view information."""
        view_info = {
            'sql': ''
        }
        
        try:
            cursor.execute(f"""
                SELECT view_definition
                FROM information_schema.views
                WHERE table_name = '{view_name}' AND table_schema = 'public'
            """)
            result = cursor.fetchone()
            if result:
                view_info['sql'] = result[0]
        except Exception as e:
            self.logger.error(f"Error getting PostgreSQL view info for {view_name}: {e}")
        
        return view_info
    
    def _extract_sample_data(self) -> Dict[str, Any]:
        """Extract sample data from tables."""
        sample_data = {}
        
        try:
            cursor = self.connection.cursor()
            
            for table_name in self._get_table_names():
                try:
                    # Get sample rows (limit to 10)
                    cursor.execute(f"SELECT * FROM {table_name} LIMIT 10")
                    rows = cursor.fetchall()
                    
                    # Get column names
                    cursor.execute(f"SELECT * FROM {table_name} LIMIT 0")
                    columns = [desc[0] for desc in cursor.description]
                    
                    sample_data[table_name] = {
                        'columns': columns,
                        'rows': [list(row) for row in rows],
                        'total_rows': len(rows)
                    }
                    
                except Exception as e:
                    self.logger.warning(f"Could not extract sample data from {table_name}: {e}")
            
            cursor.close()
            
        except Exception as e:
            self.logger.error(f"Error extracting sample data: {e}")
        
        return sample_data
    
    def _get_table_names(self) -> List[str]:
        """Get list of table names."""
        try:
            cursor = self.connection.cursor()
            
            if self.db_type == 'sqlite':
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            elif self.db_type == 'postgresql':
                cursor.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                """)
            
            tables = cursor.fetchall()
            cursor.close()
            
            return [table[0] for table in tables]
            
        except Exception as e:
            self.logger.error(f"Error getting table names: {e}")
            return []
    
    def _combine_schema_and_data(self, schema_info: Dict[str, Any], sample_data: Dict[str, Any]) -> str:
        """Combine schema and sample data into text representation."""
        text_parts = []
        
        # Database overview
        text_parts.append("=== DATABASE OVERVIEW ===")
        text_parts.append(f"Total tables: {schema_info['total_tables']}")
        text_parts.append(f"Total views: {schema_info['total_views']}")
        text_parts.append("")
        
        # Schema information
        text_parts.append("=== SCHEMA INFORMATION ===")
        for table_name, table_info in schema_info['tables'].items():
            text_parts.append(f"Table: {table_name}")
            text_parts.append(f"  Rows: {table_info['row_count']}")
            text_parts.append(f"  Columns: {len(table_info['columns'])}")
            
            for col in table_info['columns']:
                text_parts.append(f"    - {col['name']}: {col['type']}")
            
            if table_info.get('sql'):
                text_parts.append(f"  SQL: {table_info['sql']}")
            text_parts.append("")
        
        # Sample data
        text_parts.append("=== SAMPLE DATA ===")
        for table_name, data in sample_data.items():
            text_parts.append(f"Table: {table_name}")
            text_parts.append(f"Columns: {', '.join(data['columns'])}")
            text_parts.append("Sample rows:")
            
            for i, row in enumerate(data['rows'], 1):
                row_str = " | ".join(str(val) for val in row)
                text_parts.append(f"  {i}. {row_str}")
            text_parts.append("")
        
        return "\n".join(text_parts)
    
    def _extract_metadata(self, source: str, schema_info: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metadata from database."""
        metadata = {
            'title': f"Database: {source}",
            'db_type': self.db_type,
            'total_tables': schema_info['total_tables'],
            'total_views': schema_info['total_views'],
            'table_names': list(schema_info['tables'].keys()),
            'view_names': list(schema_info['views'].keys()),
            'created_date': datetime.now(),
            'modified_date': datetime.now()
        }
        
        # Add file size for SQLite files
        if self.db_type == 'sqlite' and os.path.exists(source.replace('sqlite://', '')):
            metadata['file_size'] = os.path.getsize(source.replace('sqlite://', ''))
        
        return metadata
