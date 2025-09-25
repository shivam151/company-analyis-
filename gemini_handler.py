import google.generativeai as genai
import os
from dotenv import load_dotenv
from database import get_database_schema

load_dotenv()

class GeminiHandler:
    def __init__(self):
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("Please set GEMINI_API_KEY in your .env file")
        
        genai.configure(api_key=api_key)
        # self.model = genai.GenerativeModel('gemini-2.0-flash')
        self.model = genai.GenerativeModel(
            'gemini-2.0-flash',
            generation_config={"temperature": 0.2}
        )
        self.schema = get_database_schema() 
    
    def text_to_sql(self, natural_language_query, schema_info=None):
        """Convert natural language to SQL query"""
        schema = schema_info if schema_info else self.schema
        prompt = f"""
        Convert the following natural language query to SQL. Use the database schema provided.
        
        Database Schema:
        {schema}

        Natural Language Query: "{natural_language_query}"

        Return only the SQL query without any explanation. Use proper SQL syntax.
        """
        
        try:
            response = self.model.generate_content(prompt)
            sql_query = response.text.strip()
            # Clean up the response
            if sql_query.startswith('```sql'):
                sql_query = sql_query[6:]
            if sql_query.endswith('```'):
                sql_query = sql_query[:-3]
            return sql_query.strip()
        except Exception as e:
            return f"Error generating SQL: {str(e)}"
    
    def sql_to_text(self, sql_query, query_results, schema_info=None):
        """Convert SQL query and results to natural language explanation"""
        schema = schema_info if schema_info else self.schema
        prompt = f"""
        Given the following database schema:

        {schema}

        In one clear business sentence, explain what the following SQL query and its results show.

        SQL Query: {sql_query}

        Query Results: {query_results}

        Only return the explanation sentence.
        """
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            return f"Error generating explanation: {str(e)}"