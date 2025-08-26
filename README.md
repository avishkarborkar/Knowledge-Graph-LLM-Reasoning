# Knowledge Graph + LLM Reasoning System

A comprehensive system that combines data ingestion, vector embeddings, knowledge graphs, and LLM reasoning for intelligent document analysis and question answering.

## 🏗️ Project Phases

### Phase 1 - Data Ingestion ✅ COMPLETED
- **PDF Extractor**: Handles PDF files with metadata extraction and text chunking
- **CSV Extractor**: Processes CSV files with pandas, extracting schema and data  
- **SQL Extractor**: Connects to databases (SQLite, PostgreSQL) and extracts schema + sample data
- **Unified Processing Pipeline**: Orchestrator that coordinates all extractors
- **CLI Interface**: Command-line tools for easy data processing
- **Sample Data**: Test files and database for validation

### Phase 2 - Text Embeddings + Storage (Next)
- Generate embeddings using Sentence-Transformers
- Store in vector database (PGVector/Weaviate)
- Implement semantic search

### Phase 3 - Knowledge Graph Construction
- Extract entities and relations using SpaCy
- Build graph database with Neo4j
- Enable graph-based queries

### Phase 4 - LLM Integration
- RAG pipeline with retrieval-augmented generation
- Combine embeddings + graph + LLM reasoning
- Conversational interface

### Phase 5 - Serving Layer
- FastAPI backend
- Streamlit/React frontend
- Interactive query interface

### Phase 6 - MLOps & Scaling
- Docker containerization
- Monitoring and logging
- Production deployment

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- pip

### Installation
```bash
# Clone the repository
cd knowlege-graph-llm-reasoning

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration
```

### Quick Start - Phase 1 (COMPLETED)
```bash
# Test the data ingestion system
python test_data_ingestion.py

# Use the CLI for processing files
python -m src.data_ingestion.cli process-file data/sample_data/sample.csv

# Process entire directory
python -m src.data_ingestion.cli process-directory data/sample_data/

# List supported file types
python -m src.data_ingestion.cli list-supported

# Generate processing report
python -m src.data_ingestion.cli generate-report data/sample_data/ --output-file my_report.json
```

## 📁 Project Structure

```
knowlege-graph-llm-reasoning/
├── src/
│   ├── data_ingestion/          # Phase 1: Data extraction & processing
│   ├── embeddings/              # Phase 2: Text embeddings & vector storage
│   ├── knowledge_graph/         # Phase 3: Entity extraction & graph construction
│   ├── llm_integration/         # Phase 4: RAG & reasoning
│   ├── api/                     # Phase 5: FastAPI backend
│   └── ui/                      # Phase 5: Frontend interface
├── data/
│   ├── raw/                     # Original data files
│   ├── processed/               # Cleaned & standardized data
│   └── metadata/                # Data lineage & metadata
├── tests/                       # Unit tests
├── config/                      # Configuration files
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

## 🔧 Configuration

Create a `.env` file with your settings:

```env
# Database connections
POSTGRES_URL=postgresql://user:pass@localhost:5432/dbname
SQLITE_PATH=data/raw/sample.db

# Processing settings
CHUNK_SIZE=1000
MAX_FILE_SIZE=50MB

# Output settings
OUTPUT_FORMAT=json
COMPRESSION=gzip
```

## 📊 Data Formats

### Input Sources
- **PDF**: Text extraction with metadata (title, author, pages)
- **CSV**: Tabular data with schema validation
- **SQL**: Database tables with relationships
- **DOCX**: Word documents with formatting

### Output Format
Standardized JSON structure:
```json
{
  "id": "unique_identifier",
  "source": "pdf|csv|sql|docx",
  "title": "Document title",
  "author": "Author name",
  "created_date": "2024-01-01",
  "content": "Extracted text content",
  "metadata": {
    "file_size": 1024,
    "page_count": 5,
    "language": "en"
  },
  "chunks": [
    {
      "chunk_id": "chunk_1",
      "text": "Text segment 1",
      "start_char": 0,
      "end_char": 100
    }
  ]
}
```

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/

# Run specific test suite
python -m pytest tests/test_data_ingestion.py
```

## 📈 Next Steps

After completing Phase 1:
1. Install Phase 2 dependencies: `pip install sentence-transformers`
2. Set up vector database (PGVector or Weaviate)
3. Implement embedding generation pipeline
4. Build semantic search functionality

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details
