import pandas as pd
import json
from datetime import datetime
from database import init_database, get_company_data
from gemini_handler import GeminiHandler
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class QueryCompanyInsightsAgent:
    def __init__(self, company_name=None):
        """
        Initialize the agent with both news data and company database
        
        Args:
            company_name: Specific company to analyze (optional)
        """
        self.engine = init_database()
        self.gemini = GeminiHandler()
        self.schema = get_company_data()
        self.company_name = company_name
    
    def search_company_mentions(self, company_name=None):
        """
        Search for news articles that mention the specified company
        
        Args:
            company_name: Company name to search for (uses self.company_name if None)
            
        Returns:
            pandas.DataFrame: DataFrame containing matching news articles
        """
        if company_name is None:
            company_name = self.company_name
            
        if company_name is None:
            raise ValueError("No company name provided")
        
        # Connect to database
        conn = self.engine.connect()
        
        # Search for company mentions in the mentioned_companies field
        query = """
        SELECT * FROM et_news 
        WHERE mentioned_companies LIKE ? 
        ORDER BY published_date DESC
        """
        
        # Use % for wildcard search
        search_pattern = f'%{company_name}%'
        
        try:
            # Execute query
            result = conn.execute(query, (search_pattern,))
            rows = result.fetchall()
            
            # Convert to DataFrame
            if rows:
                df = pd.DataFrame(rows, columns=result.keys())
                print(f"Found {len(df)} articles mentioning '{company_name}'")
                return df
            else:
                print(f"No articles found mentioning '{company_name}'")
                return pd.DataFrame()
                
        except Exception as e:
            print(f"Error searching for company mentions: {e}")
            return pd.DataFrame()
        finally:
            conn.close()
    
    def get_company_insights(self, company_name=None):
        """
        Get comprehensive insights about a company from news articles
        
        Args:
            company_name: Company name to analyze
            
        Returns:
            dict: Dictionary containing insights and statistics
        """
        if company_name is None:
            company_name = self.company_name
            
        # Get articles mentioning the company
        articles_df = self.search_company_mentions(company_name)
        
        if articles_df.empty:
            return {"error": f"No articles found for company: {company_name}"}
        
        # Calculate insights
        insights = {
            "company_name": company_name,
            "total_mentions": len(articles_df),
            "date_range": {
                "earliest": articles_df['published_date'].min(),
                "latest": articles_df['published_date'].max()
            },
            "categories": articles_df['category'].value_counts().to_dict(),
            "average_sentiment": articles_df['sentiment_score'].mean() if 'sentiment_score' in articles_df.columns else None,
            "sections": articles_df['section'].value_counts().to_dict(),
            "recent_articles": articles_df[['title', 'published_date', 'category', 'sentiment_score']].head(10).to_dict('records')
        }
        
        return insights
    
    def display_company_results(self, company_name=None):
        """
        Display formatted results for a company search
        
        Args:
            company_name: Company name to display results for
        """
        if company_name is None:
            company_name = self.company_name
            
        insights = self.get_company_insights(company_name)
        
        if "error" in insights:
            print(insights["error"])
            return
        
        print(f"\n{'='*60}")
        print(f"INSIGHTS FOR: {insights['company_name']}")
        print(f"{'='*60}")
        print(f"Total Mentions: {insights['total_mentions']}")
        print(f"Date Range: {insights['date_range']['earliest']} to {insights['date_range']['latest']}")
        
        if insights['average_sentiment'] is not None:
            print(f"Average Sentiment Score: {insights['average_sentiment']:.2f}")
        
        print(f"\nCategories:")
        for category, count in insights['categories'].items():
            print(f"  - {category}: {count}")
        
        print(f"\nSections:")
        for section, count in insights['sections'].items():
            print(f"  - {section}: {count}")
        
        print(f"\nRecent Articles:")
        for i, article in enumerate(insights['recent_articles'], 1):
            print(f"{i}. {article['title']}")
            print(f"   Date: {article['published_date']} | Category: {article['category']} | Sentiment: {article.get('sentiment_score', 'N/A')}")
            print()

def main():
    company_name = "Reliance"  
    
    QueryCompanyInsightsAgent(company_name=company_name)
    
 

if __name__ == "__main__":
    main()