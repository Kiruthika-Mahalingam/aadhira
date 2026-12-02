import feedparser
from bs4 import BeautifulSoup
from fastapi import APIRouter
from utils.logger import logger

router = APIRouter()

RSS_FEEDS = [
    ("Breaking Legal News", "https://news.google.com/rss/search?q=Indian+Legal+News&hl=en-IN&gl=IN&ceid=IN:en"),
    ("Supreme Court", "https://news.google.com/rss/search?q=Supreme+Court+India&hl=en-IN&gl=IN&ceid=IN:en"),
    ("High Court", "https://news.google.com/rss/search?q=High+Court+India&hl=en-IN&gl=IN&ceid=IN:en"),
    ("Parliament", "https://news.google.com/rss/search?q=Indian+Parliament+Law&hl=en-IN&gl=IN&ceid=IN:en"),
    ("Constitution", "https://news.google.com/rss/search?q=Constitution+of+India&hl=en-IN&gl=IN&ceid=IN:en"),
    ("Bharatiya Nyaya Sanhita", "https://news.google.com/rss/search?q=Bharatiya+Nyaya+Sanhita&hl=en-IN&gl=IN&ceid=IN:en"),
]


def clean_html(text: str):
    return BeautifulSoup(text, "html.parser").get_text()


@router.get("/news")
def get_news():
    articles = []
    seen = set()

    for category, url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)

            for item in feed.entries[:6]:
                if item.link in seen:
                    continue

                seen.add(item.link)
                summary_text = clean_html(item.get("summary", ""))
                pub_date = item.get("published", "")

                articles.append(
                    {
                        "title": item.title,
                        "summary": summary_text,
                        "description": summary_text,
                        "category": category,
                        "source": category,
                        "published": pub_date,
                        "publishedAt": pub_date,
                        "url": item.link,
                    }
                )
        except Exception as exc:
            logger.warning(f"Failed to parse RSS feed '{category}': {exc}")
            continue

    articles.sort(key=lambda x: x["published"], reverse=True)

    return {
        "success": True,
        "count": len(articles),
        "news": articles,
    }