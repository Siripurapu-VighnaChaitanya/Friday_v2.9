import os
import requests
from urllib.parse import quote
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

VALID_CATEGORIES = {
    "business", "entertainment", "general", "health", "science", "sports", "technology"
}


def get_news(category: str = "general") -> str:
    """
    Fetches the top 3 headlines from NewsAPI.org for the specified category.
    """
    api_key = os.getenv("NEWS_API_KEY")
    if not api_key:
        return "News API Key is not configured on this server, sir."

    cat = (category or "general").lower().strip()
    if cat not in VALID_CATEGORIES:
        cat = "general"

    url = f"https://newsapi.org/v2/top-headlines?country=us&category={quote(cat)}&apiKey={api_key}"

    try:
        response = requests.get(url, timeout=6)
        if response.status_code == 200:
            articles = response.json().get('articles', [])
            if not articles:
                return f"I couldn't find any recent {cat} headlines right now, sir."

            headlines = [
                article['title'].split(' - ')[0]
                for article in articles[:3]
                if article.get('title')
            ]
            if not headlines:
                return f"I couldn't find any readable {cat} headlines right now, sir."

            spoken_news = f"Here are the top headlines in {cat}, sir. "
            for i, headline in enumerate(headlines, 1):
                spoken_news += f"Number {i}: {headline}. "
            return spoken_news.strip()
        elif response.status_code == 429:
            return "The news API rate limit has been reached temporarily, sir."
        else:
            return "There was an issue retrieving the headlines, sir."

    except Exception as e:
        print(f"News API Error: {e}")
        return "I couldn't connect to the news service, sir."
