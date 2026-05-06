import os
import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

# --- INIT MCP SERVER ---
mcp = FastMCP("research-tools")

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY")

if not SERPAPI_API_KEY:
    raise ValueError("Missing SERPAPI_API_KEY in .env")


# --- TOOL: GOOGLE SCHOLAR SEARCH ---
@mcp.tool()
def search_scholar(query: str, num_results: int = 5) -> list:
    """
    Search Google Scholar using SerpAPI and return structured paper results.

    Args:
        query: search query (e.g., "CRISPR gene editing 2026")
        num_results: number of papers to return

    Returns:
        List of dictionaries with:
        - title
        - authors
        - publication_info
        - snippet
        - link
    """

    url = "https://serpapi.com/search.json"

    params = {
        "engine": "google_scholar",
        "q": query,
        "num": num_results,
        "api_key": SERPAPI_API_KEY,
        "hl": "en"
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

        results = []

        for item in data.get("organic_results", []):
            paper = {
                "title": item.get("title"),
                "authors": item.get("publication_info", {}).get("authors"),
                "publication_info": item.get("publication_info", {}).get("summary"),
                "snippet": item.get("snippet"),
                "link": item.get("link"),
            }
            results.append(paper)

        return results

    except Exception as e:
        return [{"error": str(e)}]


# --- OPTIONAL: HEALTH CHECK TOOL ---
@mcp.tool()
def ping() -> str:
    """Simple health check."""
    return "MCP server is running."


# --- RUN SERVER ---
if __name__ == "__main__":
    # Default runs on http://localhost:8000
    mcp.run()