# refined_news_scraper.py
import requests
from bs4 import BeautifulSoup
import pandas as pd
import sqlite3  
from datetime import datetime
import re
import time
import logging
from typing import List, Dict, Optional
import json

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsArticle:
    def __init__(self, title: str, summary: str, url: str, published_date: str, 
                 category: str, sentiment_score: float, mentioned_companies: List[str], 
                 clean_content: str):
        self.title = title
        self.summary = summary
        self.url = url
        self.published_date = published_date
        self.category = category
        self.sentiment_score = sentiment_score
        self.mentioned_companies = mentioned_companies
        self.clean_content = clean_content

class RefinedETNewsScraper:
    """Refined Economic Times News Scraper with better extraction"""
    
    def __init__(self):
        self.base_url = "https://economictimes.indiatimes.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        })
        
        # Company name patterns for better extraction
        self.company_patterns = [
            'Reliance', 'TCS', 'Infosys', 'HDFC',  'LTIMindtree', 'Wipro', 'HCL', 'Adani', 'Tata', 'IBM', 
        ]
    
    def clean_text(self, text: str) -> str:
        """Remove unwanted characters and clean text"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Remove unwanted characters but keep essential punctuation
        text = re.sub(r'[^\w\s\.\,\!\?\-\:\;\(\)\%\$\&]', '', text)
        
        # Remove multiple consecutive spaces
        text = re.sub(r'\s+', ' ', text)
        
        return text.strip()
    
    def extract_article_details(self, url: str) -> Optional[Dict]:
        """Extract detailed article information"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "header", "footer"]):
                script.decompose()
            
            # Extract title
            title = self.extract_title(soup)
            if not title:
                return None
            
            # Extract content
            content = self.extract_content(soup)
            if not content or len(content) < 50: 
                return None
            
            # Extract summary (first paragraph or meta description)
            summary = self.extract_summary(soup, content)
            
            # Extract publication date
            published_date = self.extract_publish_date(soup, url)
            
            # Extract category from URL or content
            category = self.extract_category(url, content)
            
            # Clean content
            clean_content = self.clean_text(content)
            clean_summary = self.clean_text(summary)
            
            # Extract mentioned companies
            mentioned_companies = self.extract_company_mentions(clean_content)
            
            # Simple sentiment analysis
            sentiment_score = self.analyze_sentiment(clean_content)
            
            return {
                'title': title,
                'summary': clean_summary,
                'content': clean_content,
                'url': url,
                'published_date': published_date,
                'category': category,
                'sentiment_score': sentiment_score,
                'mentioned_companies': mentioned_companies
            }
            
        except Exception as e:
            logger.error(f"Error extracting article {url}: {e}")
            return None
    
    def extract_title(self, soup) -> str:
        """Extract article title"""
        title_selectors = [
            'h1.news_title',
            'h1.title',
            '.story-heading h1',
            'h1.heading1',
            'h1',
            'title'
        ]
        
        for selector in title_selectors:
            element = soup.select_one(selector)
            if element and element.get_text().strip():
                return element.get_text().strip()
        
        return ""
    
    def extract_content(self, soup) -> str:
        """Extract main article content"""
        content_selectors = [
            '.story-content',
            '.story_with_summary',
            '.article-content',
            '.Normal',
            '.storyDetails',
            'div[data-module="ArticleContent"]',
            '.artText',
            '.article',
            'article'
        ]
        
        for selector in content_selectors:
            element = soup.select_one(selector)
            if element:
                # Get all paragraphs
                paragraphs = element.find_all('p')
                content = ' '.join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                if content and len(content) > 100:
                    return content
        
        # Fallback: try to get meaningful text from body
        body = soup.find('body')
        if body:
            paragraphs = body.find_all('p')
            content = ' '.join([p.get_text().strip() for p in paragraphs if len(p.get_text().strip()) > 50])
            return content
        
        return ""
    
    def extract_summary(self, soup, content: str) -> str:
        """Extract article summary"""
        summary_selectors = [
            'meta[name="description"]',
            'meta[property="og:description"]',
            '.summary',
            '.synopsis'
        ]
        
        for selector in summary_selectors:
            element = soup.select_one(selector)
            if element:
                if element.get('content'):
                    return element.get('content')
                elif element.get_text().strip():
                    return element.get_text().strip()
        
        # Use first 200 characters of content as summary
        return content[:200] + '...' if len(content) > 200 else content
    
    def extract_publish_date(self, soup, url: str) -> str:
        """Extract publication date"""
        date_selectors = [
            'time[datetime]',
            '.publish-date',
            '.date',
            '.published',
            'meta[property="article:published_time"]',
            'meta[name="publish-date"]'
        ]
        
        for selector in date_selectors:
            element = soup.select_one(selector)
            if element:
                if element.get('datetime'):
                    return element.get('datetime')
                elif element.get('content'):
                    return element.get('content')
                elif element.get_text().strip():
                    return element.get_text().strip()
        
        # Fallback: use current date
        return datetime.now().isoformat()
    
    def extract_category(self, url: str, content: str) -> str:
        """Extract category from URL or content"""
        # Extract from URL
        if '/markets/' in url:
            return 'markets'
        elif '/industry/' in url:
            return 'industry'
        elif '/company/' in url:
            return 'company'
        elif '/economy/' in url:
            return 'economy'
        elif '/tech/' in url:
            return 'technology'
        
        # Try to infer from content
        content_lower = content.lower()
        if any(word in content_lower for word in ['stock', 'share', 'market', 'sensex', 'nifty']):
            return 'markets'
        elif any(word in content_lower for word in ['company', 'corporate', 'business']):
            return 'company'
        elif any(word in content_lower for word in ['industry', 'sector', 'manufacturing']):
            return 'industry'
        
        return 'general'
    
    def extract_company_mentions(self, text: str) -> List[str]:
        """Extract company mentions from text"""
        mentioned_companies = set()
        
        for company in self.company_patterns:
            # Case insensitive search with word boundaries
            pattern = r'\b' + re.escape(company) + r'\b'
            if re.search(pattern, text, re.IGNORECASE):
                mentioned_companies.add(company)
        
        return list(mentioned_companies)
    
    def analyze_sentiment(self, text: str) -> float:
        """Basic sentiment analysis using keyword matching"""
        positive_words = [
            'profit', 'growth', 'gain', 'rise', 'increase', 'positive', 'strong',
            'success', 'win', 'boom', 'surge', 'outperform', 'beat', 'exceed'
        ]
        
        negative_words = [
            'loss', 'decline', 'fall', 'drop', 'negative', 'weak', 'fail',
            'crisis', 'slump', 'plunge', 'underperform', 'miss', 'cut'
        ]
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)
        total_words = len(text_lower.split())
        
        if total_words == 0:
            return 0.0
        
        # Simple sentiment score between -1 and 1
        sentiment = (positive_count - negative_count) / max(positive_count + negative_count, 1)
        return max(min(sentiment, 1.0), -1.0)
    
    def scrape_section(self, section_url: str, max_articles: int = 25) -> List[Dict]:
        """Scrape articles from a specific section"""
        articles = []
        try:
            logger.info(f"Scraping section: {section_url}")
            response = self.session.get(section_url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find article links
            article_links = []
            
            # Try multiple selectors for article links
            link_selectors = [
                'a[href*="/article/"]',
                'a[href*="/news/"]',
                '.storylink',
                '.title a',
                'h3 a',
                'h2 a'
            ]
            
            for selector in link_selectors:
                links = soup.select(selector)
                for link in links:
                    href = link.get('href')
                    if href and ('/article/' in href or '/news/' in href):
                        full_url = href if href.startswith('http') else self.base_url + href
                        if full_url not in [a['url'] for a in articles]:
                            article_links.append(full_url)
            
            # Remove duplicates and limit
            article_links = list(set(article_links))[:max_articles]
            
            logger.info(f"Found {len(article_links)} potential articles")
            
            for i, url in enumerate(article_links):
                try:
                    logger.info(f"Processing article {i+1}/{len(article_links)}")
                    article_data = self.extract_article_details(url)
                    
                    if article_data and article_data['content']:
                        articles.append(article_data)
                        logger.info(f"✓ Successfully extracted: {article_data['title'][:50]}...")
                    else:
                        logger.warning(f"✗ Failed to extract meaningful content")
                    
                    time.sleep(1)  # Be respectful
                    
                except Exception as e:
                    logger.error(f"Error processing article: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error scraping section {section_url}: {e}")
            
        return articles
    
    def scrape_all_sections(self) -> Dict[str, List[Dict]]:
        """Scrape all target sections"""
        sections = {
            "markets": "https://economictimes.indiatimes.com/markets",
            "industry": "https://economictimes.indiatimes.com/industry",
            "company": "https://economictimes.indiatimes.com/news/company"
        }
        
        all_articles = {}
        
        for section_name, section_url in sections.items():
            logger.info(f"=== Scraping {section_name.upper()} section ===")
            articles = self.scrape_section(section_url, max_articles=25)
            all_articles[section_name] = articles
            logger.info(f"Scraped {len(articles)} articles from {section_name}")
            time.sleep(2)  # Delay between sections
        
        return all_articles

class DataExporter:
    """Export scraped data to various formats"""
    
    @staticmethod
    def export_to_sqlite(articles_data: Dict[str, List[Dict]], db_file: str = "company_data.db"):
        """Export to SQLite database"""
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # Create table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS news_articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            summary TEXT,
            content TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            published_date TEXT,
            category TEXT,
            sentiment_score REAL,
            mentioned_companies TEXT,
            section TEXT,
            scraped_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Insert data
        for section, articles in articles_data.items():
            for article in articles:
                mentioned_companies_str = ','.join(article['mentioned_companies'])
                
                cursor.execute('''
                INSERT OR IGNORE INTO news_articles 
                (title, summary, content, url, published_date, category, sentiment_score, mentioned_companies, section)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    article['title'][:500],  # Limit title length
                    article['summary'][:1000] if article['summary'] else '',
                    article['content'][:10000],  # Limit content length
                    article['url'],
                    article['published_date'],
                    article['category'],
                    article['sentiment_score'],
                    mentioned_companies_str,
                    section
                ))
        
        conn.commit()
        conn.close()
        logger.info(f"Data exported to SQLite database: {db_file}")

def main():
    """Main execution function"""
    logger.info("Starting Economic Times News Scraper")
    
    # Initialize scraper
    scraper = RefinedETNewsScraper()
    
    # Scrape all sections
    articles_data = scraper.scrape_all_sections()
    
    # Calculate statistics
    total_articles = sum(len(articles) for articles in articles_data.values())
    logger.info(f"Total articles scraped: {total_articles}")
    
    if total_articles > 0:
        exporter = DataExporter()
        exporter.export_to_sqlite(articles_data, "cleaned_et_news.db")
        # Print summary
        print("\n" + "="*60)
        print("ECONOMIC TIMES NEWS SCRAPING SUMMARY")
        print("="*60)
        
        for section, articles in articles_data.items():
            print(f"\n{section.upper()} SECTION: {len(articles)} articles")
            
            for i, article in enumerate(articles[:3], 1): 
                print(f"  {i}. {article['title'][:70]}...")
                print(f"     Companies: {', '.join(article['mentioned_companies']) or 'None'}")
                print(f"     Sentiment: {article['sentiment_score']:.2f}")
        
        print(f"\nTotal articles processed: {total_articles}")
        print("Data exported to: cleaned_et_news.json, cleaned_et_news.csv, cleaned_et_news.db")
        print("="*60)
    else:
        print("No articles were scraped. Please check the website structure or internet connection.")

if __name__ == "__main__":
    main()