"""Analytical SQL Execution Pipeline with DuckDB / SQLite In-Memory Engine."""
import duckdb
import pandas as pd
import time
from pathlib import Path
from typing import Optional, Dict, Any
from src.config import AnalyticsConfig

class SQLAnalyticsPipeline:
    """Manages database connection, SQL query execution, and analytical view definitions."""

    def __init__(self, config: Optional[AnalyticsConfig] = None):
        self.config = config or AnalyticsConfig()
        self.con = duckdb.connect(database=":memory:")
        self.is_initialized = False

    def initialize_database(self, df_events: pd.DataFrame):
        """Loads clickstream DataFrame into database and registers analytical schema."""
        self.con.register("clickstream_events", df_events)
        # Create indexed in-memory table
        self.con.execute("""
            CREATE OR REPLACE TABLE events AS 
            SELECT * FROM clickstream_events;
        """)
        self.is_initialized = True

    def execute_query(self, query_str: str) -> Dict[str, Any]:
        """Executes a SQL query string and records latency."""
        start = time.time()
        result_df = self.con.execute(query_str).df()
        latency_ms = (time.time() - start) * 1000.0

        return {
            "data": result_df,
            "latency_ms": round(latency_ms, 2),
            "row_count": len(result_df)
        }

    def execute_sql_file(self, filename: str) -> Dict[str, Any]:
        """Reads and executes a SQL script file from the sql/ directory."""
        file_path = self.config.sql_dir / filename
        if not file_path.exists():
            raise FileNotFoundError(f"SQL file not found: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            query_str = f.read()

        return self.execute_query(query_str)
