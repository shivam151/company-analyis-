import pandas as pd
import json
from datetime import datetime
from database import init_database, get_database_schema
from gemini_handler import GeminiHandler
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

class NewsCompanyInsightsAgent:
    def __init__(self, news_json_file="cleaned_et_news.json"):
        """
        Initialize the agent with both news data and company database
        """
        self.engine = init_database()
        self.gemini = GeminiHandler()
        self.schema = get_database_schema()
        
        # Load news data
        self.news_data = self.load_news_data(news_json_file)
        self.all_companies = self.get_all_companies_from_db()
        
    def load_news_data(self, filename):
        """Load news data from JSON file"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"News file {filename} not found. Please run the scraper first.")
            return {"markets": [], "industry": [], "company": []}
    
    def get_all_companies_from_db(self):
        """Get list of all companies from database"""
        try:
            query = "SELECT DISTINCT company_name FROM company_data"
            df = pd.read_sql_query(query, self.engine)
            return df['company_name'].tolist()
        except Exception as e:
            print(f"Error fetching companies from DB: {e}")
            return []
    
    def find_company_mentions_in_news(self, company_name):
        """
        Find all news articles that mention a specific company
        """
        mentioned_articles = []
        
        for section, articles in self.news_data.items():
            for article in articles:
                # Check if company is mentioned in title, summary, or content
                content_lower = (article.get('title', '') + ' ' + 
                               article.get('summary', '') + ' ' + 
                               article.get('content', '')).lower()
                
                if company_name.lower() in content_lower:
                    mentioned_articles.append({
                        'section': section,
                        'article': article,
                        'match_type': 'content_mention'
                    })
                # Also check mentioned_companies list
                elif company_name in article.get('mentioned_companies', []):
                    mentioned_articles.append({
                        'section': section,
                        'article': article,
                        'match_type': 'explicit_mention'
                    })
        
        return mentioned_articles
    
    def get_company_financial_data(self, company_name, years=None):
        """
        Get financial data for a company from the database
        """
        if years:
            year_filter = f"AND year IN ({','.join(map(str, years))})"
        else:
            year_filter = ""
        
        query = f"""
        SELECT * FROM company_data 
        WHERE company_name = '{company_name}' 
        {year_filter}
        ORDER BY year DESC
        """
        
        try:
            return pd.read_sql_query(query, self.engine)
        except Exception as e:
            print(f"Error fetching financial data: {e}")
            return pd.DataFrame()
    
    def generate_cross_analysis(self, company_name):
        """
        Generate comprehensive analysis combining news and financial data
        and provide investment insights and show the differnt insides of the data that is 
        """
        # Get news mentions
        news_mentions = self.find_company_mentions_in_news(company_name)
        print(f"Found {len(news_mentions)} news  {news_mentions} articles mentioning {company_name}. ")
        
        # Get financial data
        financial_data = self.get_company_financial_data(company_name)
        print(financial_data,"financial_data")
        
        if news_mentions and not financial_data.empty:
            return self._create_detailed_analysis(company_name, news_mentions, financial_data)
        elif news_mentions:
            return self._create_news_only_analysis(company_name, news_mentions)
        elif not financial_data.empty:
            return self._create_financial_only_analysis(company_name, financial_data)
        else:
            return f"No data found for company: {company_name}"
    
    # def _create_detailed_analysis(self, company_name, news_mentions, financial_data):
    #     """Create detailed analysis with both news and financial data"""
        
    #     # Prepare data for Gemini
    #     news_summary = "\n".join([
    #         f"Article {i+1}: {article['article']['title']} "
    #         f"(Sentiment: {article['article'].get('sentiment_score', 0):.2f})"
    #         for i, article in enumerate(news_mentions[:5])  # Limit to top 5 articles
    #     ])
        
    #     financial_summary = financial_data.to_string()
        
    #     prompt = f"""
    #     Analyze the relationship between recent news coverage and financial performance for {company_name}.
        
    #     RECENT NEWS COVERAGE:
    #     {news_summary}
        
    #     FINANCIAL DATA (Latest to Oldest):
    #     {financial_summary}
        
    #     Please provide a comprehensive analysis that:
    #     1. Summarizes the key news themes about the company
    #     2. Correlates news sentiment with financial trends
    #     3. Identifies potential impacts of recent news on future performance
    #     4. Highlights any concerning or positive patterns
    #     5. Provides investment insights based on the combined data
        
    #     Keep the analysis professional and data-driven.
    #     """
        
    #     try:
    #         response = self.gemini.model.generate_content(prompt)
    #         return response.text
    #     except Exception as e:
    #         return f"Error generating analysis: {e}"
    
    def _create_news_only_analysis(self, company_name, news_mentions):
        """Create analysis when only news data is available"""
        news_summary = "\n".join([
            f"• {article['article']['title']} "
            f"(Section: {article['section']}, "
            f"Sentiment: {article['article'].get('sentiment_score', 0):.2f})"
            for article in news_mentions[:10]
        ])
        
        prompt = f"""
        Analyze the recent news coverage for {company_name}.
        
        RECENT NEWS ARTICLES:
        {news_summary}
        
        Provide insights on:
        1. Overall media sentiment towards the company
        2. Key topics being discussed
        3. Potential implications for the company's reputation
        4. Any emerging trends or concerns
        
        Based on {len(news_mentions)} articles found.
        """
        
        try:
            response = self.gemini.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error generating news analysis: {e}"
    
    def _create_detailed_analysis(self, company_name, news_mentions, financial_data):
        """Create detailed analysis with both news and financial data"""
        news_summary = "\n".join([
            f"Article {i+1}: {article['article']['title']} "
            f"(Sentiment: {article['article'].get('sentiment_score', 0):.2f})"
            for i, article in enumerate(news_mentions[:5])
        ])
        financial_summary = financial_data.to_string()
        prompt = f"""
        Analyze the relationship between recent news coverage and financial performance for {company_name}.

        RECENT NEWS COVERAGE:
        {news_summary}

        FINANCIAL DATA (Latest to Oldest):
        {financial_summary}

        Please provide a comprehensive analysis that:
        1. Summarizes the key news themes about the company
        2. Correlates news sentiment with financial trends
        3. Identifies potential impacts of recent news on future performance
        4. Highlights any concerning or positive patterns
        5. Provides investment insights based on the combined data
        6. **Based on the above, predict the likely direction of the company's performance in the next year (e.g., growth, stability, or decline) and briefly justify your prediction.**

        Keep the analysis professional and data-driven.
        """
        try:
            response = self.gemini.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error generating analysis: {e}"

    def _create_financial_only_analysis(self, company_name, financial_data):
        """Create analysis when only financial data is available"""
        prompt = f"""
        Analyze the financial performance of {company_name} based on historical data.

        FINANCIAL DATA:
        {financial_data.to_string()}

        Provide insights on:
        1. Revenue and profit trends
        2. Employee count changes
        3. Stock price performance
        4. Overall financial health
        5. Investment recommendations
        6. **Based on the trends, predict the company's likely financial direction for the next year (growth, stability, or decline) and explain your reasoning.**

        Focus on key trends and patterns in the data.
        """
        try:
            response = self.gemini.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error generating financial analysis: {e}"
    
    # def _create_financial_only_analysis(self, company_name, financial_data):
    #     """Create analysis when only financial data is available"""
    #     prompt = f"""
    #     Analyze the financial performance of {company_name} based on historical data.
        
    #     FINANCIAL DATA:
    #     {financial_data.to_string()}
        
    #     Provide insights on:
    #     1. Revenue and profit trends
    #     2. Employee count changes
    #     3. Stock price performance
    #     4. Overall financial health
    #     5. Investment recommendations
        
    #     Focus on key trends and patterns in the data.
    #     """
        
    #     try:
    #         response = self.gemini.model.generate_content(prompt)
    #         return response.text
    #     except Exception as e:
    #         return f"Error generating financial analysis: {e}"
    
    def search_news_by_topic(self, topic, section=None):
        """
        Search news articles by topic and correlate with company data
        """
        matching_articles = []
        
        for sec, articles in self.news_data.items():
            if section and sec != section:
                continue
                
            for article in articles:
                content = (article.get('title', '') + ' ' + 
                          article.get('summary', '') + ' ' + 
                          article.get('content', '')).lower()
                
                if topic.lower() in content:
                    # Find companies mentioned in this article
                    mentioned_companies = article.get('mentioned_companies', [])
                    company_analysis = []
                    
                    for company in mentioned_companies[:3]:  # Limit to top 3 companies
                        financial_data = self.get_company_financial_data(company)
                        if not financial_data.empty:
                            latest = financial_data.iloc[0]
                            company_analysis.append(
                                f"{company}: Stock ₹{latest['stock_price']}, "
                                f"Employees: {latest['total_employees']:,}"
                            )
                    
                    matching_articles.append({
                        'title': article.get('title'),
                        'section': sec,
                        'sentiment': article.get('sentiment_score', 0),
                        'companies_mentioned': mentioned_companies,
                        'company_analysis': company_analysis
                    })
        
        return matching_articles
    
    def generate_topic_analysis(self, topic, max_articles=5):
        """
        Generate analysis for a specific topic across all news
        """
        articles = self.search_news_by_topic(topic)
        
        if not articles:
            return f"No articles found related to topic: {topic}"
        
        analysis_text = "\n".join([
            f"Article {i+1}: {art['title']}\n"
            f"Section: {art['section']}, Sentiment: {art['sentiment']:.2f}\n"
            f"Companies: {', '.join(art['companies_mentioned'])}\n"
            f"Financial Context: {'; '.join(art['company_analysis'])}\n"
            for i, art in enumerate(articles[:max_articles])
        ])
        
        prompt = f"""
        Analyze news coverage and company impacts related to the topic: "{topic}"
        
        RELEVANT ARTICLES:
        {analysis_text}
        
        Provide insights on:
        1. How this topic is affecting different companies
        2. Overall market sentiment around this topic
        3. Potential investment implications
        4. Key companies to watch in this space
        
        Base your analysis on the {len(articles)} articles found.
        """
        
        try:
            response = self.gemini.model.generate_content(prompt)
            return response.text
        except Exception as e:
            return f"Error generating topic analysis: {e}"
    
    def get_company_news_sentiment_trend(self, company_name):
        """
        Analyze sentiment trend for a company across different news sections
        """
        mentions = self.find_company_mentions_in_news(company_name)
        
        if not mentions:
            return f"No news mentions found for {company_name}"
        
        sentiment_by_section = {}
        for mention in mentions:
            section = mention['section']
            sentiment = mention['article'].get('sentiment_score', 0)
            
            if section not in sentiment_by_section:
                sentiment_by_section[section] = []
            sentiment_by_section[section].append(sentiment)
        
        # Calculate average sentiment per section
        analysis = []
        for section, sentiments in sentiment_by_section.items():
            avg_sentiment = sum(sentiments) / len(sentiments)
            analysis.append(f"{section}: {avg_sentiment:.2f} (based on {len(sentiments)} articles)")
        
        return f"Sentiment analysis for {company_name}:\n" + "\n".join(analysis)
    
    def execute_custom_sql_insight(self, sql_query):
        """
        Execute custom SQL query and provide natural language explanation
        """
        try:
            # Execute SQL
            results = pd.read_sql_query(sql_query, self.engine)
            
            if results.empty:
                return "Query returned no results."
            
            # Generate explanation
            explanation = self.gemini.sql_to_text(sql_query, results.to_string())
            
            # Correlate with news
            news_correlation = self._correlate_sql_results_with_news(results)
            
            return {
                'sql_query': sql_query,
                'results': results,
                'explanation': explanation,
                'news_correlation': news_correlation
            }
            
        except Exception as e:
            return f"Error executing query: {e}"
    
    def _correlate_sql_results_with_news(self, results_df):
        """
        Correlate SQL query results with relevant news articles
        """
        correlations = []
        
        # Assuming results contain company names
        if 'company_name' in results_df.columns:
            for company in results_df['company_name'].unique():
                mentions = self.find_company_mentions_in_news(company)
                if mentions:
                    recent_mentions = mentions[:2]  # Get 2 most recent mentions
                    for mention in recent_mentions:
                        correlations.append({
                            'company': company,
                            'news_title': mention['article']['title'],
                            'sentiment': mention['article'].get('sentiment_score', 0),
                            'section': mention['section']
                        })
        
        return correlations

def main():
    """
    Main function to demonstrate the agent's capabilities
    """
    agent = NewsCompanyInsightsAgent()
    
    print("=== NEWS-COMPANY INSIGHTS AGENT ===")
    print("Available companies:", agent.all_companies)
    
    while True:
        print("\nOptions:")
        print("1. Company Analysis")
        print("2. Topic Analysis") 
        print("3. Custom SQL Query")
        print("4. Sentiment Trends")
        print("5. Exit")
        
        choice = input("\nChoose option (1-5): ").strip()
        
        if choice == '1':
            company = input("Enter company name: ").strip()
            if company in agent.all_companies:
                analysis = agent.generate_cross_analysis(company)
                print(f"\n=== ANALYSIS FOR {company.upper()} ===")
                print(analysis)
            else:
                print("Company not found in database.")
                
        elif choice == '2':
            topic = input("Enter topic to analyze: ").strip()
            analysis = agent.generate_topic_analysis(topic)
            print(f"\n=== TOPIC ANALYSIS: {topic.upper()} ===")
            print(analysis)
            
        elif choice == '3':
            sql_query = input("Enter SQL query: ").strip()
            result = agent.execute_custom_sql_insight(sql_query)
            if isinstance(result, dict):
                print("\n=== QUERY RESULTS ===")
                print(f"SQL: {result['sql_query']}")
                print(f"\nData:\n{result['results']}")
                print(f"\nExplanation: {result['explanation']}")
                if result['news_correlation']:
                    print(f"\nRelated News:")
                    for news in result['news_correlation']:
                        print(f"- {news['company']}: {news['news_title']}")
            else:
                print(result)
                
        elif choice == '4':
            company = input("Enter company name for sentiment analysis: ").strip()
            trend = agent.get_company_news_sentiment_trend(company)
            print(f"\n=== SENTIMENT TREND ===")
            print(trend)
            
        elif choice == '5':
            print("Exiting...")
            break
            
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
    
    
