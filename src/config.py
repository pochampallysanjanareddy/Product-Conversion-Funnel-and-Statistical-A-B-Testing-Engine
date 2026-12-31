"""Configuration and statistical parameters for Product Analytics."""
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

@dataclass
class AnalyticsConfig:
    """Central configuration for datasets, statistical hypothesis testing, and database connections."""
    project_root: Path = Path(__file__).resolve().parent.parent
    data_dir: Path = project_root / "data"
    data_file: Path = project_root / "data" / "clickstream_logs.csv"
    sql_dir: Path = project_root / "sql"
    db_file: Path = project_root / "data" / "analytics.duckdb"

    # Statistical Testing Parameters
    alpha: float = float(os.getenv("ALPHA_SIGNIFICANCE", 0.05))
    target_power: float = float(os.getenv("TARGET_STATISTICAL_POWER", 0.80))
    min_sample_size: int = int(os.getenv("MIN_SAMPLE_SIZE_PER_VARIANT", 10000))

    # Funnel Definition
    funnel_stages: tuple = (
        "view_item",
        "add_to_cart",
        "begin_checkout",
        "add_payment_info",
        "purchase_complete"
    )

    def __post_init__(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
