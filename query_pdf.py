#!/usr/bin/env python3
"""
Simple PDF query tool - No API keys required!
Searches PDF using keyword matching and TF-IDF
"""

import sys
from pathlib import Path
from rag.ingestion import extract_pages, chunk_pages
from rag.retrieval import HybridRetriever

def main():
    pdf_path = Path('report.pdf')
    
    if not pdf_path.exists():
        print(f"Error: {pdf_path} not found")
        sys.exit(1)
    
    print("\n" + "="*70)
    print("  PDF Query Tool (No API Required)")
    print("="*70)
    print("\nBuilding search index...")
    
    # Extract and chunk PDF
    pages = extract_pages(pdf_path)
    chunks = chunk_pages(pages)
    
    print(f"✓ Indexed {len(chunks)} chunks from {len(pages)} pages\n")
    
    # Initialize retriever
    retriever = HybridRetriever(chunks)
    
    # Interactive query loop
    print("Type 'exit' or 'quit' to stop.\n")
    
    while True:
        try:
            query = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n[Session ended]")
            break
        
        if not query:
            continue
        
        if query.lower() in {"exit", "quit", "q"}:
            print("[Session ended]")
            break
        
        # Retrieve relevant chunks
        results = retriever.retrieve(query, top_k=5)
        
        if not results:
            print("\nAssistant: No relevant information found.\n")
            continue
        
        # Display results
        print("\nAssistant:")
        print("-" * 70)
        
        for i, (chunk, score) in enumerate(results, 1):
            print(f"\n[Result {i}] Relevance: {score:.2%}")
            print(f"Source: Page {chunk.page_start}-{chunk.page_end}")
            print(f"\n{chunk.text}\n")
        
        print("-" * 70 + "\n")

if __name__ == "__main__":
    main()
