# import
import os
import pandas as pd
import time
from supabase import create_client
from dotenv import load_dotenv

# initialize supabase client
load_dotenv()
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

def load_to_supabase():
    # load cleaned data csv
    csv_path = "../data/staged/weather_cleaned.csv"
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"{csv_path} not found. Please run the transform step first.")

    df = pd.read_csv(csv_path)

    # convert timestamps to supabase compatible strings
    df["time"] = pd.to_datetime(df["time"]).dt.strftime('%Y-%m-%d %H:%M:%S')
    df["extracted_at"] = pd.to_datetime(df["extracted_at"]).dt.strftime('%Y-%m-%d %H:%M:%S')

    # batching
    batch_size = 20

    for i in range(0, len(df), batch_size):
        batch_df = df.iloc[i : i + batch_size].copy()
        batch_df = batch_df.where(pd.notnull(batch_df), None)

        batch = batch_df.to_dict(orient="records")

        values = []
        for r in batch:
            values.append(
                f"('{r['time']}', "
                f"{r['temperature_C'] if r['temperature_C'] is not None else 'NULL'}, "
                f"{r['humidity_percent'] if r['humidity_percent'] is not None else 'NULL'}, "
                f"{r['wind_speed_kmph'] if r['wind_speed_kmph'] is not None else 'NULL'}, "
                f"'{r['city']}', "
                f"'{r['extracted_at']}')"
            )

        insert_sql = f"""
        INSERT INTO weather_data 
        (time, temperature_C, humidity_percent, wind_speed_kmph, city, extracted_at)
        VALUES {", ".join(values)};
        """

        # execute SQL inside Supabase using RPC
        supabase.rpc("execute_sql", {"query": insert_sql}).execute()
        print(f"Inserted records {i} to {i + len(batch)}")

        time.sleep(0.5)

    print("Data loading to Supabase completed.")

if __name__ == "__main__":
    load_to_supabase()
