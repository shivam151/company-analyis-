import streamlit as st
import pandas as pd
import subprocess
import sys
from datetime import datetime
import sqlite3
from database import get_database_schema
from gemini_handler import GeminiHandler
from news_company_insights_agent import NewsCompanyInsightsAgent

st.set_page_config(
    page_title="Company News Insights",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

class StreamlitCompanyApp:
    def __init__(self):
        self.engine = None
        self.agent = None
        self.initialized = True  
        
    def get_available_companies(self):
        """Get list of available companies"""
        try:
            # Connect directly to SQLite database
            conn = sqlite3.connect('company_data.db')
            query = "SELECT DISTINCT company_name FROM company_data ORDER BY company_name"
            df = pd.read_sql_query(query, conn)
            conn.close()
            return df['company_name'].tolist()
        except Exception as e:
            st.error(f"Error fetching companies: {e}")
            return []
    
    def run_news_scraper(self):
        """Run the news scraper"""
        try:
            with st.spinner("Running news scraper... This may take a few minutes."):
                result = subprocess.run([sys.executable, "refined_news_scraper.py"], 
                                      capture_output=True, text=True, timeout=300)
                
                if result.returncode == 0:
                    st.success("News scraping completed successfully!")
                    st.code(result.stdout)
                    
                    # Reload the agent with new data
                    self.agent = NewsCompanyInsightsAgent("cleaned_et_news.json")
                    return True
                else:
                    st.error(f"Scraping failed: {result.stderr}")
                    return False
                    
        except subprocess.TimeoutExpired:
            st.error("News scraping timed out. Please try again.")
            return False
        except Exception as e:
            st.error(f"Error running scraper: {e}")
            return False
    
    def display_company_analysis(self, company_name):
        """Display analysis for a specific company"""
        try:
            # Initialize agent if not already done
            if self.agent is None:
                self.agent = NewsCompanyInsightsAgent("cleaned_et_news.json")
            
            with st.spinner(f"Analyzing {company_name}..."):
                analysis = self.agent.generate_cross_analysis(company_name)
            
            st.subheader(f"Analysis for {company_name}")
            st.write(analysis)
            
            # Show sentiment trend
            with st.expander("Sentiment Trend Analysis"):
                sentiment_trend = self.agent.get_company_news_sentiment_trend(company_name)
                st.write(sentiment_trend)
                
        except Exception as e:
            st.error(f"Error analyzing company: {e}")
    
    def display_topic_analysis(self, topic):
        """Display analysis for a specific topic"""
        try:
            # Initialize agent if not already done
            if self.agent is None:
                self.agent = NewsCompanyInsightsAgent("cleaned_et_news.json")
            
            with st.spinner(f"Analyzing topic: {topic}"):
                analysis = self.agent.generate_topic_analysis(topic)
            
            st.subheader(f"Topic Analysis: {topic}")
            st.write(analysis)
            
        except Exception as e:
            st.error(f"Error analyzing topic: {e}")
    
    def display_custom_query(self, sql_query):
        """Execute and display custom SQL query"""
        try:
            # Initialize agent if not already done
            if self.agent is None:
                self.agent = NewsCompanyInsightsAgent("cleaned_et_news.json")
            
            result = self.agent.execute_custom_sql_insight(sql_query)
            
            if isinstance(result, dict):
                st.subheader("Query Results")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**SQL Query:**")
                    st.code(result['sql_query'])
                    
                    st.write("**Explanation:**")
                    st.info(result['explanation'])
                
                with col2:
                    st.write("**Data:**")
                    st.dataframe(result['results'])
                    
                    if result['news_correlation']:
                        st.write("**Related News:**")
                        for news in result['news_correlation']:
                            st.write(f"- **{news['company']}**: {news['news_title']} "
                                   f"(Sentiment: {news['sentiment']:.2f})")
            else:
                st.error(result)
                
        except Exception as e:
            st.error(f"Query execution failed: {e}")
    
    def run_natural_language_query(self, query):
        """Run natural language query"""
        try:
            from main import CompanyDataQuerySystem
            system = CompanyDataQuerySystem()
            
            with st.spinner("Processing your query..."):
                result = system.text_to_sql_query(query)
            
            if isinstance(result, dict):
                st.subheader("Query Results")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**Generated SQL:**")
                    st.code(result['sql_query'])
                    
                    st.write("**Explanation:**")
                    st.info(result['explanation'])
                    
                with col2:
                    st.write("**Data:**")
                    st.dataframe(result['results'])
            else:
                st.error(result)
                
        except Exception as e:
            st.error(f"Query failed: {e}")

def main():
    st.title("📊 Company News Insights Dashboard")
    st.markdown("Analyze company performance with integrated news and financial data")
    
    app = StreamlitCompanyApp()
    
    st.sidebar.title("Navigation")
    
    companies = app.get_available_companies()
    
    st.sidebar.markdown("---")
    st.sidebar.subheader("🏢 Available Companies")
    
    if companies:
        st.sidebar.info(f"**Companies in DB:** {len(companies)}")
        
        for company in companies:
            st.sidebar.write(f"• {company}")
            
        selected_nav_company = st.sidebar.selectbox(
            "Select a company for quick analysis:", 
            companies,
            key="nav_company"
        )
        
        if st.sidebar.button("Quick Analyze", key="quick_analyze"):
            st.session_state.selected_company = selected_nav_company
            st.success(f"Selected {selected_nav_company} for analysis. Go to 'Company Analysis' tab!")
    else:
        st.sidebar.warning("No companies found in database.")
    
    st.sidebar.markdown("---")
    st.sidebar.subheader("📰 News Data Management")
    
    if st.sidebar.button("🔄 Refresh News Data"):
        app.run_news_scraper()
    
    st.sidebar.markdown("---")
    st.sidebar.subheader("📊 Database Info")
    if companies:
        st.sidebar.info(f"**Last Updated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    
    tab1, tab3, tab4 = st.tabs([
        "🏢 Company Analysis", 
        "💬 Natural Language Query",
        "⚙️ Custom SQL Query"
    ])
    
    with tab1:
        st.header("Company Analysis")
        if companies:
            default_company = st.session_state.get('selected_company', companies[0] if companies else "")
            
            selected_company = st.selectbox(
                "Select Company", 
                companies,
                index=companies.index(default_company) if default_company in companies else 0
            )
            
            if selected_company and st.button("Analyze Company"):
                app.display_company_analysis(selected_company)
                
            if 'selected_company' in st.session_state:
                del st.session_state.selected_company
        else:
            st.info("No companies found in the database.")
    
    with tab3:
        st.header("Natural Language Query")
        st.markdown("Ask questions about company data in plain English")
        
        query = st.text_area("Enter your question:", 
                           placeholder="e.g., Show me companies with revenue above 1 trillion sorted by profit margin")
        
        if query and st.button("Execute Query"):
            app.run_natural_language_query(query)
        
        st.markdown("### Example Queries:")
        st.code("""
        - "Show top 5 companies by revenue in 2024"
        - "Which companies have the highest profit margins?"
        - "Compare employee count changes between 2023 and 2024"
        - "Show companies with stock price above 1000"
        """)
    
    with tab4:
        st.header("Custom SQL Query")
        st.markdown("Execute custom SQL queries on the company database")
        
        schema = get_database_schema()
        
        with st.expander("Database Schema"):
            st.code(schema)
        
        sql_query = st.text_area("Enter SQL Query:", height=100,
                               placeholder="SELECT * FROM company_data WHERE year = 2024")
        
        if sql_query and st.button("Execute SQL"):
            app.display_custom_query(sql_query)
        
        st.markdown("### Example SQL Queries:")
        st.code("""
        -- Get all data for TCS
        SELECT * FROM company_data WHERE company_name = 'TCS';
        
        -- Compare revenue growth
        SELECT company_name, year, revenue 
        FROM company_data 
        ORDER BY company_name, year;
        
        -- Top companies by market cap
        SELECT company_name, MAX(market_cap) as max_market_cap
        FROM company_data 
        GROUP BY company_name 
        ORDER BY max_market_cap DESC;
        """)
    

if __name__ == "__main__":
    main()