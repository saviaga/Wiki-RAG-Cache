## Author: Claudia Flores-Saviaga
## GitHub: @saviaga

import wikipediaapi
import requests
import os
from typing import List, Dict, Tuple
from langchain.text_splitter import RecursiveCharacterTextSplitter
from .config import settings
from .cache import wikipedia_cache
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get environment variables
WIKIPEDIA_USER_AGENT = os.getenv("WIKIPEDIA_USER_AGENT", "RAGApp/1.0")
WIKIPEDIA_CLIENT_ID = os.getenv("WIKIPEDIA_CLIENT_ID")
WIKIPEDIA_CLIENT_SECRET = os.getenv("WIKIPEDIA_CLIENT_SECRET")

class WikipediaDataIngester:
    def __init__(self):
        """Initialize Wikipedia data ingester"""
        # Initialize access token as None
        self.access_token = None
        
        # Try to get access token if credentials are available
        if WIKIPEDIA_CLIENT_ID and WIKIPEDIA_CLIENT_SECRET:
            self.access_token = self._get_access_token()
        
        # Initialize Wikipedia API client for content fetching
        self.wiki = wikipediaapi.Wikipedia(
            user_agent=WIKIPEDIA_USER_AGENT,
            language='en',
            extract_format=wikipediaapi.ExtractFormat.WIKI
        )
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len
        )

    def _get_access_token(self) -> str:
        """Get access token using client credentials"""
        print("\n=== Getting OAuth2 Access Token ===")
        token_url = "https://api.wikimedia.org/w/rest.php/oauth2/access_token"
        data = {
            'grant_type': 'client_credentials',
            'client_id': WIKIPEDIA_CLIENT_ID,
            'client_secret': WIKIPEDIA_CLIENT_SECRET
        }
        
        try:
            print(f"Requesting token with client ID: {WIKIPEDIA_CLIENT_ID[:10]}...")
            response = requests.post(token_url, data=data)
            print(f"Token request status code: {response.status_code}")
            
            if response.status_code == 200:
                token_data = response.json()
                print("✓ Successfully obtained OAuth2 access token")
                return token_data.get('access_token')
            else:
                print(f"✗ Failed to get OAuth2 token: {response.text}")
        except Exception as e:
            print(f"✗ Error getting OAuth2 token: {str(e)}")
        return None

    def search_wikipedia(self, query: str, max_results: int = 5) -> List[str]:
        """Search Wikipedia using authenticated API with fallback"""
        print(f"\n=== Wikipedia Search ===")
        print(f"Query: {query}")
        print(f"Max results: {max_results}")
        
        # Try authenticated search first if we have a token
        if self.access_token:
            try:
                print("\n[1/2] Attempting authenticated search with OAuth2 token...")
                titles = self._search_with_token(query, max_results)
                if titles:
                    print(f"✓ Successfully found {len(titles)} articles using authenticated API")
                    return titles
                print("✗ No results from authenticated search")
            except Exception as e:
                print(f"✗ Error with authenticated search: {str(e)}")
            print("→ Falling back to regular Wikipedia API")
        else:
            print("! No OAuth2 token available")
            print("→ Using regular Wikipedia API")
        
        # Fallback to regular MediaWiki API
        return self._search_without_token(query, max_results)

    def _search_with_token(self, query: str, max_results: int) -> List[str]:
        """Search using authenticated MediaWiki REST API"""
        url = "https://en.wikipedia.org/w/rest.php/v1/search/page"
        headers = {
            "User-Agent": WIKIPEDIA_USER_AGENT,
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json"
        }
        params = {
            "q": query,
            "limit": max_results
        }
        
        print(f"Making authenticated request to: {url}")
        response = requests.get(url, headers=headers, params=params)
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            pages = data.get("pages", [])
            titles = [page["title"] for page in pages]
            print(f"Found {len(titles)} articles")
            return titles
        else:
            print(f"Error response: {response.text}")
            return []

    def _search_without_token(self, query: str, max_results: int) -> List[str]:
        """Search using regular MediaWiki API"""
        print("\n[2/2] Using regular Wikipedia API...")
        url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "format": "json",
            "list": "search",
            "srsearch": query,
            "srlimit": max_results
        }
        headers = {"User-Agent": WIKIPEDIA_USER_AGENT}
        
        try:
            print(f"Making request to: {url}")
            response = requests.get(url, headers=headers, params=params)
            print(f"Response status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                results = data.get("query", {}).get("search", [])
                titles = [result["title"] for result in results]
                print(f"✓ Found {len(titles)} articles using regular API")
                return titles
            else:
                print(f"✗ API request failed: {response.text}")
        except Exception as e:
            print(f"✗ Error with regular search: {str(e)}")
        return []

    def fetch_article(self, title: str) -> Tuple[List[str], List[Dict]]:
        """Fetch and process a Wikipedia article"""
        print(f"Fetching article: {title}")
        
        # Check cache first
        cached_result = wikipedia_cache.get(title)
        if cached_result:
            chunks, metadatas = cached_result
            print(f"✓ Retrieved {len(chunks)} chunks from cache")
            return chunks, metadatas
        
        # If not in cache, fetch from Wikipedia
        print(f"📡 Fetching from Wikipedia: {title}")
        page = self.wiki.page(title)
        
        if not page.exists():
            print(f"Article not found: {title}")
            return [], []

        # Get the full text and truncate if necessary
        text = page.text[:settings.MAX_ARTICLE_LENGTH]
        print(f"Retrieved {len(text)} characters from article")
        
        # Split the text into chunks
        chunks = self.text_splitter.split_text(text)
        print(f"Split into {len(chunks)} chunks")
        
        # Create metadata for each chunk
        metadatas = [{
            'source': title,
            'url': page.fullurl,
            'chunk_index': i
        } for i in range(len(chunks))]
        
        # Cache the result
        wikipedia_cache.set(title, chunks, metadatas)
        
        return chunks, metadatas

    def search_and_fetch(self, query: str, max_articles: int = None) -> Tuple[List[str], List[Dict]]:
        """Search Wikipedia and fetch multiple articles"""
        print(f"\n=== Wikipedia Search and Fetch ===")
        print(f"Query: {query}")
        print(f"Max articles: {max_articles or settings.MAX_ARTICLES}")
        
        if max_articles is None:
            max_articles = settings.MAX_ARTICLES

        # Search for articles
        titles = self.search_wikipedia(query, max_articles)
        if not titles:
            print("✗ No relevant articles found")
            return [], []
        
        all_chunks = []
        all_metadatas = []
        cached_count = 0
        fetched_count = 0
        
        # Fetch each article
        for i, title in enumerate(titles, 1):
            print(f"\nProcessing article {i}/{len(titles)}: {title}")
            
            # Check cache first
            cached_result = wikipedia_cache.get(title)
            if cached_result:
                chunks, metadatas = cached_result
                print(f"✓ Retrieved {len(chunks)} chunks from cache")
                cached_count += 1
            else:
                # Fetch from Wikipedia and cache
                chunks, metadatas = self.fetch_article(title)
                fetched_count += 1
            
            all_chunks.extend(chunks)
            all_metadatas.extend(metadatas)
        
        print(f"\n📊 Summary:")
        print(f"  - Cached articles: {cached_count}")
        print(f"  - Newly fetched: {fetched_count}")
        print(f"  - Total chunks: {len(all_chunks)}")
        print("=== Search and Fetch Complete ===\n")
        return all_chunks, all_metadatas

    def preload_common_articles(self, article_titles: List[str]) -> Tuple[List[str], List[Dict]]:
        """Preload a list of common articles into the vector store"""
        print(f"\n=== Preloading Common Articles ===")
        print(f"Articles to preload: {len(article_titles)}")
        
        all_chunks = []
        all_metadatas = []
        
        for i, title in enumerate(article_titles, 1):
            print(f"\nPreloading article {i}/{len(article_titles)}: {title}")
            chunks, metadatas = self.fetch_article(title)
            all_chunks.extend(chunks)
            all_metadatas.extend(metadatas)
        
        print(f"\n✓ Total chunks preloaded: {len(all_chunks)}")
        print("=== Preloading Complete ===\n")
        return all_chunks, all_metadatas

# Create a global instance
wikipedia_ingester = WikipediaDataIngester() 