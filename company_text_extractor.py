# company_text_extractor.py
import sqlite3
import pandas as pd
from database import init_database

class CompanyTextExtractor:
    def __init__(self, db_path: str = "cleaned_et_news.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
    
    def get_company_news(self, company_name: str, limit: int = 10):
        """Extract all news text for a specific company"""
        query = """
        SELECT title, summary, content, published_date, sentiment_score, mentioned_companies
        FROM news_articles 
        WHERE company_name = ? 
        ORDER BY published_date DESC 
        LIMIT ?
        """
        
        df = pd.read_sql_query(query, self.conn, params=(company_name, limit))
        return df
    
    def get_company_data(self, company_name: str):
        """Get financial data for a specific company"""
        query = """
        SELECT * FROM company_data 
        WHERE company_name = ? 
        ORDER BY year DESC
        """
        
        df = pd.read_sql_query(query, self.conn, params=(company_name,))
        return df
    
    def get_all_company_text(self, company_name: str):
        """Get comprehensive text data for a company"""
        news_data = self.get_company_news(company_name)
        financial_data = self.get_company_data(company_name)
        
        # Combine all text content
        all_text = ""
        
        # Add news content
        for _, row in news_data.iterrows():
            all_text += f"Title: {row['title']}\n"
            all_text += f"Summary: {row['summary']}\n"
            all_text += f"Content: {row['content']}\n"
            all_text += f"Published: {row['published_date']}\n"
            all_text += f"Sentiment: {row['sentiment_score']}\n"
            all_text += f"Mentioned Companies: {row['mentioned_companies']}\n"
            all_text += "-" * 50 + "\n"
        
        # Add financial data
        if not financial_data.empty:
            all_text += "\nFINANCIAL DATA:\n"
            all_text += financial_data.to_string(index=False) + "\n"
        
        return all_text
    
    def search_company_text(self, company_name: str, keyword: str):
        """Search for specific keywords in company text"""
        query = """
        SELECT title, summary, content, published_date
        FROM news_articles 
        WHERE company_name = ? AND (content LIKE ? OR title LIKE ?)
        ORDER BY published_date DESC
        """
        
        search_term = f"%{keyword}%"
        df = pd.read_sql_query(query, self.conn, params=(company_name, search_term, search_term))
        return df
    
    def close(self):
        """Close database connection"""
        self.conn.close()

# Usage example
def extract_company_text(company_name: str):
    """Main function to extract text for a specific company"""
    extractor = CompanyTextExtractor()
    
    try:
        # Get all text for the company
        company_text = extractor.get_all_company_text(company_name)
        
        print(f"=== EXTRACTED TEXT FOR {company_name.upper()} ===")
        print(company_text)
        
        # Save to file
        filename = f"{company_name.lower()}_text.txt"
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(company_text)
        
        print(f"Text saved to: {filename}")
        
        return company_text
        
    finally:
        extractor.close()

# Interactive version
def interactive_extractor():
    """Interactive version for user input"""
    extractor = CompanyTextExtractor()
    
    print("=== COMPANY TEXT EXTRACTOR ===")
    print("Available companies in database:")
    
    # Show available companies
    companies_query = "SELECT DISTINCT company_name FROM news_articles UNION SELECT DISTINCT company_name FROM company_data"
    companies = pd.read_sql_query(companies_query, extractor.conn)
    
    if not companies.empty:
        for idx, row in companies.iterrows():
            print(f"  {idx+1}. {row['company_name']}")
    
    while True:
        company_name = input("\nEnter company name (or 'quit' to exit): ").strip()
        
        if company_name.lower() in ['quit', 'exit']:
            break
        
        if company_name:
            try:
                text = extractor.get_all_company_text(company_name)
                if text.strip():
                    print(f"\n=== TEXT FOR {company_name.upper()} ===")
                    print(text[:2000] + "..." if len(text) > 2000 else text)
                    
                    # Save to file
                    filename = f"{company_name.lower()}_text.txt"
                    with open(filename, 'w', encoding='utf-8') as f:
                        f.write(text)
                    print(f"\nFull text saved to: {filename}")
                else:
                    print(f"No data found for company: {company_name}")
                    
            except Exception as e:
                print(f"Error extracting data: {e}")
    
    extractor.close()

if __name__ == "__main__":
   
    interactive_extractor()