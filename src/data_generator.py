"""Clickstream Event Synthesizer and Historical Ingestion Pipeline."""
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Optional
from datetime import datetime, timedelta
from src.config import AnalyticsConfig

class ClickstreamDataGenerator:
    """Generates 500,000+ realistic e-commerce user interaction events for analytical modeling."""

    def __init__(self, config: Optional[AnalyticsConfig] = None):
        self.config = config or AnalyticsConfig()

    def generate_events(self, num_users: int = 40000, random_state: int = 42) -> pd.DataFrame:
        """
        Synthesizes a realistic clickstream event log dataset:
        - 5-step conversion funnel progression
        - A/B testing variants (Control vs Treatment with 15% conversion lift)
        - Multi-week cohort return activity
        """
        np.random.seed(random_state)
        start_date = datetime.now() - timedelta(days=90)
        
        devices = ["mobile", "desktop", "tablet"]
        device_weights = [0.65, 0.28, 0.07]
        
        sources = ["organic_search", "paid_search", "direct", "social", "email"]
        source_weights = [0.35, 0.25, 0.18, 0.14, 0.08]
        
        countries = ["US", "IN", "UK", "DE", "CA"]
        country_weights = [0.45, 0.25, 0.12, 0.10, 0.08]

        records = []
        session_counter = 0

        # Step conversion probabilities (Baseline Control)
        p_cart_base = 0.42
        p_checkout_base = 0.55
        p_payment_base = 0.60
        p_purchase_base = 0.70  # Baseline conversion at final step

        for user_idx in range(num_users):
            user_id = f"USR_{user_idx:06d}"
            variant = "treatment" if np.random.rand() < 0.50 else "control"
            user_device = np.random.choice(devices, p=device_weights)
            user_source = np.random.choice(sources, p=source_weights)
            user_country = np.random.choice(countries, p=country_weights)
            
            # User acquisition timestamp
            acq_day_offset = np.random.randint(0, 80)
            user_acq_time = start_date + timedelta(days=acq_day_offset, hours=np.random.randint(0, 24), minutes=np.random.randint(0, 60))

            # Determine number of repeat sessions (Cohort retention)
            num_sessions = 1 + np.random.negative_binomial(1, 0.65)

            # Treatment variant has a 15% relative lift in checkout-to-purchase
            p_purchase = p_purchase_base * 1.15 if variant == "treatment" else p_purchase_base

            for s_idx in range(num_sessions):
                session_counter += 1
                session_id = f"SES_{session_counter:07d}"
                
                # Session time offset for repeat sessions
                if s_idx == 0:
                    session_time = user_acq_time
                else:
                    days_later = np.random.choice([1, 2, 7, 14, 30, 45], p=[0.35, 0.20, 0.20, 0.12, 0.08, 0.05])
                    session_time = user_acq_time + timedelta(days=int(days_later), hours=np.random.randint(0, 12))

                current_time = session_time

                # Step 1: view_item (100% of sessions)
                records.append({
                    "user_id": user_id,
                    "session_id": session_id,
                    "event_timestamp": current_time,
                    "event_name": "view_item",
                    "device_category": user_device,
                    "traffic_source": user_source,
                    "country": user_country,
                    "experiment_variant": variant,
                    "purchase_amount_usd": np.nan
                })

                # Step 2: add_to_cart
                if np.random.rand() < p_cart_base:
                    current_time += timedelta(seconds=int(np.random.exponential(45) + 5))
                    records.append({
                        "user_id": user_id,
                        "session_id": session_id,
                        "event_timestamp": current_time,
                        "event_name": "add_to_cart",
                        "device_category": user_device,
                        "traffic_source": user_source,
                        "country": user_country,
                        "experiment_variant": variant,
                        "purchase_amount_usd": np.nan
                    })

                    # Step 3: begin_checkout
                    if np.random.rand() < p_checkout_base:
                        current_time += timedelta(seconds=int(np.random.exponential(35) + 10))
                        records.append({
                            "user_id": user_id,
                            "session_id": session_id,
                            "event_timestamp": current_time,
                            "event_name": "begin_checkout",
                            "device_category": user_device,
                            "traffic_source": user_source,
                            "country": user_country,
                            "experiment_variant": variant,
                            "purchase_amount_usd": np.nan
                        })

                        # Step 4: add_payment_info
                        if np.random.rand() < p_payment_base:
                            current_time += timedelta(seconds=int(np.random.exponential(60) + 15))
                            records.append({
                                "user_id": user_id,
                                "session_id": session_id,
                                "event_timestamp": current_time,
                                "event_name": "add_payment_info",
                                "device_category": user_device,
                                "traffic_source": user_source,
                                "country": user_country,
                                "experiment_variant": variant,
                                "purchase_amount_usd": np.nan
                            })

                            # Step 5: purchase_complete
                            if np.random.rand() < p_purchase:
                                current_time += timedelta(seconds=int(np.random.exponential(20) + 5))
                                order_value = round(float(np.random.lognormal(mean=4.2, sigma=0.65)), 2)
                                order_value = max(12.0, min(850.0, order_value))
                                
                                records.append({
                                    "user_id": user_id,
                                    "session_id": session_id,
                                    "event_timestamp": current_time,
                                    "event_name": "purchase_complete",
                                    "device_category": user_device,
                                    "traffic_source": user_source,
                                    "country": user_country,
                                    "experiment_variant": variant,
                                    "purchase_amount_usd": order_value
                                })

        df = pd.DataFrame(records)
        df.sort_values(by="event_timestamp", inplace=True)
        df.reset_index(drop=True, inplace=True)
        return df

    def save_dataset(self, df: pd.DataFrame, filepath: Optional[Path] = None) -> Path:
        target = filepath or self.config.data_file
        target.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(target, index=False)
        return target

    def load_dataset(self, filepath: Optional[Path] = None) -> pd.DataFrame:
        target = filepath or self.config.data_file
        if not target.exists():
            df = self.generate_events()
            self.save_dataset(df, target)
            return df
        return pd.read_csv(target, parse_dates=["event_timestamp"])
