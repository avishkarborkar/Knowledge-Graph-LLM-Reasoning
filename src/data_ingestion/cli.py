"""
Command Line Interface for Data Ingestion

Provides a simple CLI to process data sources and test the ingestion pipeline.
"""

import click
import os
import sys
from pathlib import Path
from typing import List

from .orchestrator import DataIngestionOrchestrator


@click.group()
@click.option('--output-dir', default='data/processed', help='Output directory for processed documents')
@click.option('--chunk-size', default=1000, help='Size of text chunks')
@click.option('--overlap', default=100, help='Overlap between chunks')
@click.pass_context
def cli(ctx, output_dir, chunk_size, overlap):
    """Knowledge Graph LLM Reasoning - Data Ingestion CLI"""
    ctx.ensure_object(dict)
    ctx.obj['orchestrator'] = DataIngestionOrchestrator(
        output_dir=output_dir,
        chunk_size=chunk_size,
        overlap=overlap
    )


@cli.command()
@click.argument('source', type=click.Path(exists=True))
@click.pass_context
def process_file(ctx, source):
    """Process a single file."""
    orchestrator = ctx.obj['orchestrator']
    
    click.echo(f"Processing file: {source}")
    
    processed_doc = orchestrator.process_single_source(source)
    
    if processed_doc:
        click.echo(f"✅ Successfully processed: {processed_doc.title}")
        click.echo(f"   - Source: {processed_doc.source}")
        click.echo(f"   - Chunks: {len(processed_doc.chunks)}")
        click.echo(f"   - Content length: {len(processed_doc.content)}")
    else:
        click.echo(f"❌ Failed to process: {source}")
        sys.exit(1)


@cli.command()
@click.argument('directory', type=click.Path(exists=True, file_okay=False))
@click.option('--recursive/--no-recursive', default=True, help='Process subdirectories recursively')
@click.pass_context
def process_directory(ctx, directory, recursive):
    """Process all supported files in a directory."""
    orchestrator = ctx.obj['orchestrator']
    
    click.echo(f"Processing directory: {directory}")
    if recursive:
        click.echo("Recursive processing enabled")
    
    processed_docs = orchestrator.process_directory(directory, recursive=recursive)
    
    click.echo(f"✅ Successfully processed {len(processed_docs)} documents")
    
    # Show summary
    summary = orchestrator.get_processing_summary(processed_docs)
    click.echo("\n📊 Processing Summary:")
    click.echo(f"   - Total documents: {summary['total_documents']}")
    click.echo(f"   - Total chunks: {summary['total_chunks']}")
    click.echo(f"   - Total content length: {summary['total_content_length']}")
    
    if summary['source_types']:
        click.echo("   - Source types:")
        for source_type, count in summary['source_types'].items():
            click.echo(f"     * {source_type}: {count}")


@cli.command()
@click.argument('sources', nargs=-1, type=click.Path())
@click.pass_context
def process_multiple(ctx, sources):
    """Process multiple sources (files, directories, or database connections)."""
    orchestrator = ctx.obj['orchestrator']
    
    if not sources:
        click.echo("No sources provided")
        sys.exit(1)
    
    click.echo(f"Processing {len(sources)} sources:")
    for source in sources:
        click.echo(f"  - {source}")
    
    processed_docs = orchestrator.process_multiple_sources(list(sources))
    
    click.echo(f"\n✅ Successfully processed {len(processed_docs)} documents")
    
    # Show summary
    summary = orchestrator.get_processing_summary(processed_docs)
    click.echo("\n📊 Processing Summary:")
    click.echo(f"   - Total documents: {summary['total_documents']}")
    click.echo(f"   - Total chunks: {summary['total_chunks']}")
    click.echo(f"   - Total content length: {summary['total_content_length']}")


@cli.command()
@click.pass_context
def list_supported(ctx):
    """List supported file types and extensions."""
    orchestrator = ctx.obj['orchestrator']
    
    extensions = orchestrator.get_supported_extensions()
    
    click.echo("📋 Supported file types:")
    for ext in extensions:
        click.echo(f"  - {ext}")
    
    click.echo("\n🔗 Supported database connections:")
    click.echo("  - sqlite://path/to/database.db")
    click.echo("  - postgresql://user:password@host:port/database")
    click.echo("  - postgres://user:password@host:port/database")


@cli.command()
@click.argument('sources', nargs=-1, type=click.Path())
@click.option('--output-file', default='processing_report.json', help='Output file for the report')
@click.pass_context
def generate_report(ctx, sources, output_file):
    """Generate a detailed processing report."""
    orchestrator = ctx.obj['orchestrator']
    
    if not sources:
        click.echo("No sources provided")
        sys.exit(1)
    
    click.echo(f"Processing {len(sources)} sources and generating report...")
    
    processed_docs = orchestrator.process_multiple_sources(list(sources))
    
    if processed_docs:
        report_path = orchestrator.export_processing_report(processed_docs, output_file)
        click.echo(f"✅ Report generated: {report_path}")
        
        # Show quick summary
        summary = orchestrator.get_processing_summary(processed_docs)
        click.echo(f"\n📊 Quick Summary:")
        click.echo(f"   - Documents processed: {summary['total_documents']}")
        click.echo(f"   - Total chunks: {summary['total_chunks']}")
    else:
        click.echo("❌ No documents were processed successfully")


@cli.command()
@click.argument('source', type=click.Path(exists=True))
@click.pass_context
def test_extractor(ctx, source):
    """Test if a source can be processed by any extractor."""
    orchestrator = ctx.obj['orchestrator']
    
    click.echo(f"Testing source: {source}")
    
    extractor = orchestrator.find_extractor(source)
    
    if extractor:
        click.echo(f"✅ Found suitable extractor: {extractor.__class__.__name__}")
        
        # Try to extract metadata without full processing
        try:
            if hasattr(extractor, 'can_process') and extractor.can_process(source):
                click.echo("✅ Source can be processed")
            else:
                click.echo("❌ Source cannot be processed by this extractor")
        except Exception as e:
            click.echo(f"❌ Error testing extractor: {e}")
    else:
        click.echo("❌ No suitable extractor found")
        click.echo("\nSupported extensions:")
        for ext in orchestrator.get_supported_extensions():
            click.echo(f"  - {ext}")


if __name__ == '__main__':
    cli()
