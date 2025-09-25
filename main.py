# main.py
import pandas as pd
from database import init_database, get_database_schema
from gemini_handler import GeminiHandler

class CompanyDataQuerySystem:
    def __init__(self):
        self.engine = init_database()
        self.gemini = GeminiHandler()
        self.schema = get_database_schema()
    
    def execute_sql(self, sql_query):
        """Execute SQL query and return results"""
        try:
            df = pd.read_sql_query(sql_query, self.engine)
            return df
        except Exception as e:
            return f"Error executing SQL: {str(e)}"
    
    def text_to_sql_query(self, natural_language_query):
        """Convert text to SQL and execute"""
        print(f"Natural Language Query: {natural_language_query}")
        
        # Convert to SQL
        sql_query = self.gemini.text_to_sql(natural_language_query, self.schema)
        print(f"Generated SQL: {sql_query}")
        
        if sql_query.startswith("Error"):
            return sql_query
        
        # Execute SQL
        results = self.execute_sql(sql_query)
        
        if isinstance(results, str) and results.startswith("Error"):
            return results
        
        # Convert results to text explanation
        explanation = self.gemini.sql_to_text(sql_query, results.to_string())
        
        return {
            'sql_query': sql_query,
            'results': results,
            'explanation': explanation
        }
    
    def direct_sql_query(self, sql_query):
        """Execute direct SQL query and provide explanation"""
        print(f"Direct SQL Query: {sql_query}")
        
        # Execute SQL
        results = self.execute_sql(sql_query)
        
        if isinstance(results, str) and results.startswith("Error"):
            return results
        
        # Convert results to text explanation
        explanation = self.gemini.sql_to_text(sql_query, results.to_string())
        
        return {
            'sql_query': sql_query,
            'results': results,
            'explanation': explanation
        }

def main():
    system = CompanyDataQuerySystem()
    
    print("=== Company Data Query System ===")
    print("Available companies: TechCorp, InnovateInc, FutureTech")
    print("Years: 2020, 2021")
    print("\n1. Text to SQL Query")
    print("2. Direct SQL Query")
    print("3. Exit")
    
    while True:
        choice = input("\nChoose option (1/2/3): ").strip()
        
        if choice == '1':
            query = input(" ").strip()
            if query.lower() in ['exit', 'quit']:
                break
            
            result = system.text_to_sql_query(query)
            
            if isinstance(result, dict):
                print("\n" + "="*50)
                print("RESULTS:")
                print("="*50)
                print(f"SQL Query: {result['sql_query']}")
                print(f"\nData:\n{result['results']}")
                print(f"\nExplanation:\n{result['explanation']}")
            else:
                print(f"Error: {result}")
        
        elif choice == '2':
            query = input("Enter your SQL query: ").strip()
            if query.lower() in ['exit', 'quit']:
                break
            
            result = system.direct_sql_query(query)
            
            if isinstance(result, dict):
                print("\n" + "="*50)
                print("RESULTS:")
                print("="*50)
                print(f"SQL Query: {result['sql_query']}")
                print(f"\nData:\n{result['results']}")
                print(f"\nExplanation:\n{result['explanation']}")
            else:
                print(f"Error: {result}")
        else:
            print("Invalid choice. Please enter 1, 2, or 3.")

if __name__ == "__main__":
    main()