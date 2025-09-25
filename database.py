# database.py
import sqlite3
import pandas as pd
from sqlalchemy import create_engine, MetaData, Table, Column, Integer, String, Float, Text
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class CompanyData(Base):
    __tablename__ = 'company_data'
    
    id = Column(Integer, primary_key=True)
    company_name = Column(String(100), nullable=False)
    year = Column(Integer, nullable=False)
    total_employees = Column(Integer)
    stock_price = Column(Float)
    rating = Column(Float)
    revenue = Column(Float)  # Additional column 1
    profit = Column(Float)   # Additional column 2
    market_cap = Column(Float)  # Additional column 3
    debt_ratio = Column(Float)  # Additional column 4
    R_D_investment = Column(Float)  # Additional column 5

def init_database():
    """Initialize SQLite database with sample data"""
    engine = create_engine('sqlite:///company_data.db')
    # Base.metadata.drop_all(engine)  # Add this line to clear existing data
    Base.metadata.create_all(engine)

    # Check if data already exists
    conn = engine.connect()

    conn.close()
    return engine

def get_database_schema():
    """Get database schema for Gemini prompts"""
    schema = """
    Database Schema: company_data
    Columns:
    - id (Integer, Primary Key)
    - company_name (String)
    - year (Integer)
    - total_employees (Integer)
    - stock_price (Float)
    - rating (Float)
    - revenue (Float)
    - profit (Float)
    - market_cap (Float)
    - debt_ratio (Float)
    - R_D_investment (Float)
    
    Example queries:
    - "Show all data for TechCorp" → SELECT * FROM company_data WHERE company_name = 'TechCorp'
    - "Find average rating by company" → SELECT company_name, AVG(rating) FROM company_data GROUP BY company_name
    - "Show companies with revenue above 400 million" → SELECT * FROM company_data WHERE revenue > 400000000
    """
    return schema


def get_news_data():
    """Get the correct database schema for the actual table being used"""
    schema = """
    Database Schema: et_news
    Columns:
    - id (INTEGER PRIMARY KEY AUTOINCREMENT)
    - title (TEXT NOT NULL)
    - summary (TEXT)
    - content (TEXT NOT NULL)
    - url (TEXT UNIQUE NOT NULL)
    - published_date (TEXT)
    - category (TEXT)
    - sentiment_score (REAL)
    - mentioned_companies (TEXT)
    - section (TEXT)
    - scraped_at (DATETIME DEFAULT CURRENT_TIMESTAMP)
    
    Example queries:
    - "Find articles mentioning Reliance" → SELECT * FROM et_news WHERE mentioned_companies LIKE '%Reliance%'
    - "Show recent technology articles" → SELECT * FROM et_news WHERE category = 'Technology' ORDER BY published_date DESC
    - "Find average sentiment by category" → SELECT category, AVG(sentiment_score) FROM et_news GROUP BY category
    - "Show articles with high positive sentiment" → SELECT * FROM et_news WHERE sentiment_score > 0.7 ORDER BY sentiment_score DESC
    """
    return schema

