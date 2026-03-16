#!/usr/bin/env python3
"""
Simple PDF query tool - specify PDF and question
Usage:
    python ask_pdf.py earnings_presentation.pdf "your question here"
    python ask_pdf.py report.pdf "another question"
"""

import sys
from pathlib import Path
from rag.ingestion import extract_pages, chunk_pages
from rag.retrieval import HybridRetriever

def main():
    # Parse arguments
    if len(sys.argv) < 2:
        print("Usage: python ask_pdf.py <pdf_file> [question]")
        print("\nExample:")
        print('  python ask_pdf.py earnings_presentation.pdf "What are the key highlights?"')
        print('  python ask_pdf.py report.pdf "What is the total income?"')
        sys.exit(1)
    
    pdf_file = sys.argv[1]
    pdf_path = Path(pdf_file)
    
    if not pdf_path.exists():
        print(f"Error: {pdf_file} not found")
        sys.exit(1)
    
    # Get question from command line or input
    if len(sys.argv) > 2:
        query = ' '.join(sys.argv[2:])
    else:
        query = input(f"Enter your question about {pdf_file}: ").strip()
    
    if not query:
        print("No question provided")
        sys.exit(1)
    
    print("\n" + "="*70)
    print(f"  Searching: {pdf_file}")
    print("="*70)
    print("Building index...")
    
    # Extract and chunk PDF
    pages = extract_pages(pdf_path)
    chunks = chunk_pages(pages)
    
    print(f"✓ Indexed {len(chunks)} chunks from {len(pages)} pages")
    
    # Initialize retriever
    retriever = HybridRetriever(chunks)
    
    # Retrieve relevant chunks
    results = retriever.retrieve(query, top_k=5)
    
    if not results:
        print("\nNo relevant information found.\n")
        sys.exit(0)
    
    # Display results
    print(f"\nQuestion: {query}\n")
    print("Results:")
    print("-" * 70)
    
    for i, (chunk, score) in enumerate(results, 1):
        print(f"\n[Result {i}] Relevance: {score:.2%}")
        print(f"Source: Page {chunk.page_start}-{chunk.page_end}")
        print(f"\n{chunk.text}\n")
    
    print("-" * 70)

if __name__ == "__main__":
    main()
