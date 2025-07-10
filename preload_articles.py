#!/usr/bin/env python3
"""
Script to preload common Wikipedia articles into the vector store.
This will significantly speed up responses for common queries.
"""

import sys
from pathlib import Path

# Add the app directory to the Python path
sys.path.append(str(Path(__file__).parent / "app"))

from app.data_ingestion import wikipedia_ingester
from app.database import vector_store
from app.config import settings

# Common articles to preload
COMMON_ARTICLES = [
    # General knowledge
    "Artificial intelligence",
    "Machine learning",
    "Computer science",
    "Programming",
    "Python (programming language)",
    "JavaScript",
    "HTML",
    "CSS",
    "Database",
    "Internet",
    
    # Technology
    "World Wide Web",
    "Cloud computing",
    "Mobile phone",
    "Smartphone",
    "Social media",
    "Email",
    "Search engine",
    "Web browser",
    
    # Science
    "Physics",
    "Chemistry",
    "Biology",
    "Mathematics",
    "Statistics",
    "Psychology",
    "Medicine",
    "Climate change",
    
    # History and Geography
    "United States",
    "Europe",
    "Asia",
    "Africa",
    "World War II",
    "Cold War",
    "Industrial Revolution",
    
    # Business and Economics
    "Economics",
    "Business",
    "Marketing",
    "Finance",
    "Stock market",
    "Entrepreneurship",
    
    # Arts and Culture
    "Music",
    "Film",
    "Literature",
    "Art",
    "Photography",
    "Architecture",
    "Fashion",
    
    # Sports
    "Football",
    "Basketball",
    "Baseball",
    "Soccer",
    "Olympic Games",
    "Tennis",
    
    # Food and Health
    "Cooking",
    "Nutrition",
    "Exercise",
    "Mental health",
    "Diet",
    "Vegetarianism",
    
    # Education
    "Education",
    "University",
    "School",
    "Learning",
    "Teaching",
    "Research"
]

def main():
    """Preload common articles into the vector store"""
    print("🚀 Starting article preloading...")
    print(f"📚 Will preload {len(COMMON_ARTICLES)} common articles")
    
    try:
        # Fetch and process all articles
        chunks, metadatas = wikipedia_ingester.preload_common_articles(COMMON_ARTICLES)
        
        if chunks:
            print(f"\n💾 Adding {len(chunks)} chunks to vector store...")
            vector_store.add_texts(chunks, metadatas)
            print("✅ Successfully preloaded articles into vector store!")
            print(f"📊 Total chunks stored: {len(chunks)}")
        else:
            print("❌ No articles were successfully loaded")
            
    except Exception as e:
        print(f"❌ Error during preloading: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main() 