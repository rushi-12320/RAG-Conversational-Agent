#!/usr/bin/env python3
"""
PDF Query Tool - Simple terminal version
Usage: python pdf_query.py "your question" [pdf_file]
"""

import sys
from pathlib import Path
from rag.ingestion import extract_pages, chunk_pages
from rag.retrieval import HybridRetriever

def search_pdf(query, pdf_file="report.pdf"):
    """Search PDF and return results"""
    pdf_path = Path(pdf_file)
    
    if not pdf_path.exists():
        print(f"❌ Error: {pdf_file} not found\n")
        return False
    
    try:
        print(f"\n🔍 Searching '{pdf_file}' for: {query}\n")
        print("="*70)
        
        # Extract and chunk
        pages = extract_pages(pdf_path)
        chunks = chunk_pages(pages)
        
        # Search
        retriever = HybridRetriever(chunks)
        results = retriever.retrieve(query, top_k=5)
        
        if not results:
            print("❌ Not found in the document.\n")
            return True
        
        # Display results
        print(f"✅ Found {len(results)} relevant sections:\n")
        
        for i, (chunk, score) in enumerate(results, 1):
            print(f"📄 Result {i} | Relevance: {score:.1%} | Page {chunk.page_start}-{chunk.page_end}")
            print("-" * 70)
            print(chunk.text[:600] + ("..." if len(chunk.text) > 600 else ""))
            print()
        
        print("="*70)
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}\n")
        return False

def main():
    if len(sys.argv) < 2:
        print("\n📖 PDF Query Tool")
        print("="*70)
        print("Usage:")
        print("  python pdf_query.py \"your question\"")
        print("  python pdf_query.py \"your question\" filename.pdf\n")
        print("Examples:")
        print("  python pdf_query.py \"What are business segments?\"")
        print("  python pdf_query.py \"What is total income?\" earnings.pdf")
        print("="*70 + "\n")
        sys.exit(1)
    
    query = sys.argv[1]
    pdf_file = sys.argv[2] if len(sys.argv) > 2 else "report.pdf"
    
    success = search_pdf(query, pdf_file)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
