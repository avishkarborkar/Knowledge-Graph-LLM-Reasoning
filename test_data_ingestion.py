#!/usr/bin/env python3
"""
Test Data Ingestion System

This script demonstrates the data ingestion pipeline by processing sample data.
"""

import os
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from data_ingestion.orchestrator import DataIngestionOrchestrator
from data_ingestion.create_sample_db import create_sample_database


def main():
    """Main test function."""
    print("🚀 Testing Knowledge Graph LLM Reasoning - Data Ingestion System")
    print("=" * 70)
    
    # Create sample database
    print("\n📊 Creating sample database...")
    create_sample_database()
    
    # Initialize orchestrator
    print("\n🔧 Initializing data ingestion orchestrator...")
    orchestrator = DataIngestionOrchestrator(
        output_dir="data/processed",
        chunk_size=1000,
        overlap=100
    )
    
    # List supported extensions
    print("\n📋 Supported file types:")
    extensions = orchestrator.get_supported_extensions()
    for ext in extensions:
        print(f"   - {ext}")
    
    # Test individual files
    print("\n🧪 Testing individual file processing...")
    
    # Test CSV file
    csv_file = "data/sample_data/sample.csv"
    if os.path.exists(csv_file):
        print(f"\n📄 Processing CSV file: {csv_file}")
        csv_doc = orchestrator.process_single_source(csv_file)
        if csv_doc:
            print(f"   ✅ Success: {csv_doc.title}")
            print(f"   📊 Chunks: {len(csv_doc.chunks)}")
            print(f"   📏 Content length: {len(csv_doc.content)}")
        else:
            print("   ❌ Failed to process CSV file")
    
    # Test SQLite database
    db_file = "data/sample_data/sample.db"
    if os.path.exists(db_file):
        print(f"\n🗄️ Processing SQLite database: {db_file}")
        db_doc = orchestrator.process_single_source(db_file)
        if db_doc:
            print(f"   ✅ Success: {db_doc.title}")
            print(f"   📊 Chunks: {len(db_doc.chunks)}")
            print(f"   📏 Content length: {len(db_doc.content)}")
        else:
            print("   ❌ Failed to process database")
    
    # Test directory processing
    print(f"\n📁 Processing entire sample data directory...")
    sample_dir = "data/sample_data"
    if os.path.exists(sample_dir):
        docs = orchestrator.process_directory(sample_dir)
        print(f"   ✅ Processed {len(docs)} documents from directory")
        
        # Show summary
        summary = orchestrator.get_processing_summary(docs)
        if summary.get('message'):
            print(f"\n📊 Processing Summary: {summary['message']}")
        else:
            print(f"\n📊 Processing Summary:")
            print(f"   - Total documents: {summary['total_documents']}")
            print(f"   - Total chunks: {summary['total_chunks']}")
            print(f"   - Total content length: {summary['total_content_length']}")
            
            if summary['source_types']:
                print("   - Source types:")
                for source_type, count in summary['source_types'].items():
                    print(f"     * {source_type}: {count}")
        
        # Validate documents
        if docs:
            print(f"\n🔍 Validating processed documents...")
            validation = orchestrator.validate_processed_documents(docs)
            print(f"   - Valid documents: {validation['valid_documents']}")
            print(f"   - Invalid documents: {validation['invalid_documents']}")
            
            if validation['validation_errors']:
                print("   - Validation errors:")
                for error in validation['validation_errors']:
                    print(f"     * {error['document_id']}: {error['error']}")
            
            # Export report
            print(f"\n📄 Exporting processing report...")
            report_path = orchestrator.export_processing_report(docs, "test_processing_report.json")
            print(f"   ✅ Report saved to: {report_path}")
        else:
            print(f"\n⚠️ No documents were processed successfully")
    
    print("\n🎉 Data ingestion test completed!")
    print("\n📁 Check the following directories for results:")
    print("   - data/processed/ - Processed documents")
    print("   - data/processed/test_processing_report.json - Processing report")
    print("   - data_ingestion.log - Processing logs")


if __name__ == '__main__':
    main()
