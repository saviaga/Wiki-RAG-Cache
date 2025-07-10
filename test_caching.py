#!/usr/bin/env python3
"""
Test script to demonstrate caching and vector database integration.
Run this to see how the system works with caching enabled.
"""

import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.append(str(Path(__file__).parent / "app"))

from app.data_ingestion import wikipedia_ingester
from app.database import vector_store
from app.cache import wikipedia_cache

def test_caching_flow():
    """Test the caching and vector database integration"""
    print("🧪 Testing Caching and Vector Database Integration")
    print("=" * 50)
    
    # Test query
    query = "Python programming"
    
    print(f"\n1️⃣ First request for: '{query}'")
    print("-" * 30)
    
    # First request - should fetch from Wikipedia and cache
    chunks1, metadatas1 = wikipedia_ingester.search_and_fetch(query, max_articles=2)
    if chunks1:
        vector_store.add_texts(chunks1, metadatas1)
        print(f"✅ Added {len(chunks1)} chunks to vector store")
    
    print(f"\n2️⃣ Second request for: '{query}'")
    print("-" * 30)
    
    # Second request - should use cache
    chunks2, metadatas2 = wikipedia_ingester.search_and_fetch(query, max_articles=2)
    if chunks2:
        vector_store.add_texts(chunks2, metadatas2)
        print(f"✅ Added {len(chunks2)} chunks to vector store")
    
    print(f"\n3️⃣ Cache Statistics")
    print("-" * 30)
    cache_stats = wikipedia_cache.get_stats()
    print(f"📊 Cached articles: {cache_stats.get('total_articles', 0)}")
    print(f"💾 Cache size: {cache_stats.get('total_size_mb', 0)} MB")
    print(f"📁 Cache directory: {cache_stats.get('cache_dir', 'N/A')}")
    
    print(f"\n4️⃣ Vector Database Statistics")
    print("-" * 30)
    vector_count = vector_store.get_document_count()
    print(f"🧠 Vector store chunks: {vector_count}")
    
    print(f"\n✅ Test completed! Check the logs above to see caching in action.")

if __name__ == "__main__":
    test_caching_flow() 