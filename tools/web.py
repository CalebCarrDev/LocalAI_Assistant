import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re


def search_wikipedia(query, num_results=3):
    """
    Search Wikipedia for factual information.
    
    Args:
        query: Search query
        num_results: Number of results to return
        
    Returns:
        List of Wikipedia articles with title, url, and summary
    """
    try:
        url = "https://en.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": num_results
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        
        results = []
        search_results = data.get('query', {}).get('search', [])
        
        for result in search_results:
            title = result.get('title', '')
            page_id = result.get('pageid', '')
            
            if title and page_id:
                # Get page extract
                extract_params = {
                    "action": "query",
                    "prop": "extracts",
                    "exintro": 1,
                    "explaintext": 1,
                    "pageids": page_id,
                    "format": "json"
                }
                
                extract_response = requests.get(url, params=extract_params, timeout=10)
                extract_data = extract_response.json()
                
                extract = extract_data.get('query', {}).get('pages', {}).get(str(page_id), {}).get('extract', '')
                
                # Truncate extract if too long
                if len(extract) > 500:
                    extract = extract[:500] + "..."
                
                results.append({
                    "title": title,
                    "url": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}",
                    "snippet": extract
                })
        
        return results
        
    except Exception as e:
        return {
            "error": f"Wikipedia search failed: {str(e)}",
            "results": []
        }


def search_web(query, num_results=5):
    """
    Search the web using multiple methods for reliability.
    Tries Wikipedia first for factual queries, then DuckDuckGo.

    Args:
        query: Search query string
        num_results: Number of results to return

    Returns:
        List of search results with title, url, and snippet
    """
    # Try Wikipedia first for factual queries
    wiki_results = search_wikipedia(query, num_results)
    if isinstance(wiki_results, list) and wiki_results:
        return wiki_results

    # Fallback to DuckDuckGo
    try:
        # Use DuckDuckGo's instant answer API (more reliable)
        url = "https://api.duckduckgo.com/"
        params = {
            "q": query,
            "format": "json",
            "no_html": 1,
            "skip_disambig": 0
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()

        data = response.json()

        results = []

        # Add abstract if available
        if data.get('Abstract'):
            results.append({
                "title": data.get('Heading', query),
                "url": data.get('AbstractURL', ''),
                "snippet": data.get('Abstract', '')
            })

        # Add related topics
        if data.get('RelatedTopics'):
            for topic in data.get('RelatedTopics', [])[:num_results]:
                if isinstance(topic, dict) and topic.get('Text') and topic.get('FirstURL'):
                    results.append({
                        "title": topic.get('Text', ''),
                        "url": topic.get('FirstURL', ''),
                        "snippet": topic.get('Text', '')
                    })

        # If no results from API, try HTML fallback
        if not results:
            return search_web_html_fallback(query, num_results)

        return results[:num_results]

    except Exception:
        return search_web_html_fallback(query, num_results)


def search_web_html_fallback(query, num_results=5):
    """
    Fallback to HTML scraping if API fails.
    """
    try:
        url = "https://html.duckduckgo.com/html/"
        params = {
            "q": query,
            "kl": "us-en"
        }

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

        response = requests.post(url, data=params, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, 'html.parser')

        results = []

        # Try different possible selectors
        result_divs = soup.find_all('div', class_='result')
        if not result_divs:
            result_divs = soup.find_all('div', class_='web-result')
        if not result_divs:
            result_divs = soup.find_all('article', class_='result')

        for div in result_divs[:num_results]:
            try:
                # Try multiple selectors for title
                title_tag = div.find('a', class_='result__a')
                if not title_tag:
                    title_tag = div.find('a', class_='result__url')
                if not title_tag:
                    title_tag = div.find('a', href=True)

                if title_tag:
                    title = title_tag.get_text(strip=True)
                    url = title_tag.get('href', '')

                    # Get snippet
                    snippet = ""
                    snippet_tag = div.find('a', class_='result__snippet')
                    if snippet_tag:
                        snippet = snippet_tag.get_text(strip=True)
                    else:
                        snippet_div = div.find('div', class_='result__snippet')
                        if snippet_div:
                            snippet = snippet_div.get_text(strip=True)

                    if title and url:
                        results.append({
                            "title": title,
                            "url": url,
                            "snippet": snippet
                        })

            except Exception as e:
                continue

        return results

    except Exception as e:
        return {
            "error": f"Web search failed: {str(e)}",
            "results": []
        }


def read_web_page(url, max_length=5000):
    """
    Read and extract text content from a web page.
    
    Args:
        url: URL to read
        max_length: Maximum characters to return
        
    Returns:
        Dictionary with title, content, and metadata
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Get title
        title = soup.title.string if soup.title else url
        
        # Get text content
        text = soup.get_text()
        
        # Clean up text
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = '\n'.join(chunk for chunk in chunks if chunk)
        
        # Truncate if too long
        if len(text) > max_length:
            text = text[:max_length] + "... [content truncated]"
        
        return {
            "success": True,
            "url": url,
            "title": title,
            "content": text,
            "length": len(text)
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": f"Failed to read web page: {str(e)}",
            "url": url
        }


def search_and_summarize(query, num_results=3):
    """
    Search the web and return summarized results.
    
    Args:
        query: Search query
        num_results: Number of results to fetch
        
    Returns:
        Search results with brief summaries
    """
    results = search_web(query, num_results)
    
    if isinstance(results, dict) and "error" in results:
        return results
    
    summarized_results = []
    for result in results:
        summarized_results.append({
            "title": result.get("title", ""),
            "url": result.get("url", ""),
            "snippet": result.get("snippet", "")
        })
    
    return {
        "success": True,
        "query": query,
        "results": summarized_results,
        "count": len(summarized_results)
    }
