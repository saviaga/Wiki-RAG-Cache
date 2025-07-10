## Author: Claudia Flores-Saviaga
## GitHub: @saviaga

import json
import hashlib
import os
from pathlib import Path
from typing import Dict, Optional, Tuple, List
from datetime import datetime, timedelta
from .config import settings

class WikipediaCache:
    def __init__(self, cache_dir: str = None):
        """Initialize Wikipedia cache"""
        if cache_dir is None:
            cache_dir = settings.DATA_DIR / "wikipedia_cache"
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Cache expiration (never - set to None)
        self.cache_expiry_days = None #or any number of days
        
    def _get_cache_key(self, title: str) -> str:
        """Generate cache key for article title"""
        # Normalize title and create hash
        normalized_title = title.strip().lower().replace(" ", "_")
        return hashlib.md5(normalized_title.encode()).hexdigest()
    
    def _get_cache_path(self, title: str) -> Path:
        """Get cache file path for article"""
        cache_key = self._get_cache_key(title)
        return self.cache_dir / f"{cache_key}.json"
    
    def get(self, title: str) -> Optional[Tuple[List[str], List[Dict]]]:
        """Get article from cache if it exists and is not expired"""
        cache_path = self._get_cache_path(title)
        
        if not cache_path.exists():
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
            
            # Check if cache is expired (skip if expiration is disabled)
            if self.cache_expiry_days is not None:
                cached_time = datetime.fromisoformat(cached_data['timestamp'])
                if datetime.now() - cached_time > timedelta(days=self.cache_expiry_days):
                    print(f"Cache expired for: {title}")
                    cache_path.unlink()  # Delete expired cache
                    return None
            # Cache never expires (cache_expiry_days = None)
            
            print(f"✓ Found cached article: {title}")
            return cached_data['chunks'], cached_data['metadatas']
            
        except Exception as e:
            print(f"Error reading cache for {title}: {str(e)}")
            return None
    
    def set(self, title: str, chunks: List[str], metadatas: List[Dict]) -> None:
        """Cache article data"""
        cache_path = self._get_cache_path(title)
        
        try:
            cache_data = {
                'title': title,
                'chunks': chunks,
                'metadatas': metadatas,
                'timestamp': datetime.now().isoformat(),
                'chunk_count': len(chunks)
            }
            
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
            
            print(f"💾 Cached article: {title} ({len(chunks)} chunks)")
            
        except Exception as e:
            print(f"Error caching {title}: {str(e)}")
    
    def clear(self) -> None:
        """Clear all cached articles"""
        try:
            for cache_file in self.cache_dir.glob("*.json"):
                cache_file.unlink()
            print("🗑️ Cleared all cached articles")
        except Exception as e:
            print(f"Error clearing cache: {str(e)}")
    
    def get_stats(self) -> Dict:
        """Get cache statistics"""
        try:
            cache_files = list(self.cache_dir.glob("*.json"))
            total_size = sum(f.stat().st_size for f in cache_files)
            
            return {
                'total_articles': len(cache_files),
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'cache_dir': str(self.cache_dir)
            }
        except Exception as e:
            print(f"Error getting cache stats: {str(e)}")
            return {}

# Create global cache instance
wikipedia_cache = WikipediaCache() 