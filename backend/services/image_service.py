import requests
import os
import re
from dotenv import load_dotenv

load_dotenv()

UNSPLASH_KEY = os.getenv("UNSPLASH_ACCESS_KEY", "")

# Smart keyword extraction — maps common topics to better search queries
TOPIC_KEYWORDS = {
    "artificial intelligence": "artificial intelligence technology",
    "machine learning": "machine learning data science",
    "neural network": "neural network brain technology",
    "deep learning": "deep learning computer",
    "data": "data analytics visualization",
    "future": "futuristic technology innovation",
    "history": "historical archive vintage",
    "healthcare": "medical healthcare doctor",
    "climate": "nature environment climate",
    "space": "space galaxy stars cosmos",
    "business": "business office corporate",
    "finance": "finance money investment",
    "education": "education learning students",
    "science": "science laboratory research",
    "technology": "technology innovation digital",
    "security": "cybersecurity digital lock",
    "energy": "renewable energy solar wind",
    "robot": "robotics automation future",
    "computer": "computer programming code",
    "city": "city urban architecture",
    "nature": "nature landscape scenic",
    "team": "teamwork collaboration people",
    "growth": "growth success chart upward",
    "strategy": "strategy planning chess",
    "innovation": "innovation creative design",
    "network": "network connection global",
    "cloud": "cloud computing server",
    "mobile": "mobile smartphone app",
    "social": "social media network people",
    "marketing": "marketing brand creative",
    "startup": "startup entrepreneurship office",
}

def extract_keywords(title: str) -> str:
    """Extract smart search query from slide title."""
    title_lower = title.lower()

    # Check known topic mappings first
    for key, query in TOPIC_KEYWORDS.items():
        if key in title_lower:
            return query

    # Remove common stop words and return clean keywords
    stop_words = {
        'the','a','an','and','or','but','in','on','at','to','for',
        'of','with','by','from','as','is','are','was','were','be',
        'been','being','have','has','had','do','does','did','will',
        'would','could','should','may','might','shall','can',
        'introduction','overview','conclusion','summary','about',
        'what','how','why','when','where','who','which',
        'презентация','слайд','введение','заключение','вывод',
    }
    words = re.findall(r'\b[a-zA-Zа-яА-Я]{3,}\b', title_lower)
    keywords = [w for w in words if w not in stop_words]

    if keywords:
        return ' '.join(keywords[:3])

    return title


def get_image(title: str) -> str | None:
    """Fetch a relevant high-quality image for a slide title."""
    if not UNSPLASH_KEY:
        return None

    query = extract_keywords(title)

    try:
        url = "https://api.unsplash.com/photos/random"
        params = {
            "query": query,
            "client_id": UNSPLASH_KEY,
            "orientation": "landscape",
            "content_filter": "high",
        }
        res = requests.get(url, params=params, timeout=8)
        res.raise_for_status()
        data = res.json()

        if "urls" not in data:
            return None

        # Use regular size (1080px wide) for good quality
        return data["urls"]["regular"]

    except Exception:
        return None