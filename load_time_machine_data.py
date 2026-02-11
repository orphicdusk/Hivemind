import pandas as pd
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from datetime import datetime, timedelta
import io
import requests

load_dotenv()

# We try multiple mirrors to ensure the download works
DATA_URLS = [
    "https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/master/data/retail-data/all/online-retail-dataset.csv",
    "https://raw.githubusercontent.com/guipsamora/pandas_exercises/master/07_Visualization/Online_Retail/Online_Retail.csv"
]

async def load_real_world_data():
    print("⏳ Initializing Time Machine... Downloading Real Retail Data...")
    
    df = None
    for url in DATA_URLS:
        try:
            print(f"🔄 Trying mirror: {url}...")
            response = requests.get(url)
            if response.status_code == 200:
                df = pd.read_csv(io.StringIO(response.content.decode('ISO-8859-1')))
                print("✅ Download Successful.")
                break
        except Exception as e:
            print(f"❌ Mirror failed: {e}")
            
    if df is None:
        print("❌ All mirrors failed. Please check your internet connection.")
        return

    # 1. Clean Data (Real data is messy!)
    print("🧹 Cleaning raw data...")
    df = df.dropna(subset=['InvoiceDate', 'Quantity', 'UnitPrice'])
    df = df[df['Quantity'] > 0] # Remove returns
    df = df[df['UnitPrice'] > 0]
    
    # 2. Fix Date Format
    print("🕰️ Parsing dates...")
    try:
        df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'], format='%m/%d/%Y %H:%M')
    except:
        df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])

    # --- THE TIME MACHINE CORE ---
    # Shift dates so the dataset ends TODAY
    max_date_in_data = df['InvoiceDate'].max()
    now = datetime.now()
    
    # Calculate the exact gap (e.g., ~5,000 days)
    time_gap = now - max_date_in_data
    
    print(f"⚡ Engaging Time Drive: Shifting all data forward by {time_gap.days} days...")
    df['InvoiceDate'] = df['InvoiceDate'] + time_gap
    # -----------------------------

    # 3. Filter for Performance
    # We take the Top 100 most popular items to keep the dashboard snappy
    top_products = df.groupby('StockCode')['Quantity'].sum().nlargest(80).index
    df_top = df[df['StockCode'].isin(top_products)].copy()
    
    print(f"🔬 Filtered to Top 80 Best-Selling Real Items.")

    # 4. Connect to DB
    uri = os.getenv("MONGO_URI")
    client = AsyncIOMotorClient(uri)
    db = client.hivemind_db
    
    # WIPE EVERYTHING (Factory Reset)
    await db.products.delete_many({})
    await db.sales_history.delete_many({})
    await db.logs.delete_many({})
    await db.forecast_plots.delete_many({})
    await db.pending_orders.delete_many({})

    products_to_insert = []
    history_to_insert = []

    # 5. Transform for Agents
    unique_codes = df_top['StockCode'].unique()
    
    print("⚙️  Reconstructing Product Histories...")
    for code in unique_codes:
        item_df = df_top[df_top['StockCode'] == code]
        
        # Get Real Metadata
        name = item_df['Description'].mode()[0]
        price = float(item_df['UnitPrice'].mean())
        
        # Aggregate to Daily Sales
        daily_sales = item_df.groupby(item_df['InvoiceDate'].dt.date)['Quantity'].sum().reset_index()
        daily_sales.columns = ['ds', 'y']
        daily_sales['ds'] = pd.to_datetime(daily_sales['ds'])
        
        # Add to history buffer
        records = daily_sales.to_dict('records')
        for r in records:
            r['sku'] = str(code)
            r['ds'] = datetime.combine(r['ds'], datetime.min.time()) # Mongo needs datetime
            history_to_insert.extend([r])
            
        # Calculate Logic
        avg_daily = daily_sales['y'].mean()
        # Initial Stock: Randomly between 3 days and 14 days of supply
        # This creates "Crises" for the agents to solve immediately
        import random
        days_of_stock = random.randint(3, 14) 
        current_stock = int(avg_daily * days_of_stock)
        
        products_to_insert.append({
            "sku": str(code),
            "name": str(name).strip().title(),
            "category": "Real Retail",
            "price": round(price, 2),
            "stock": current_stock,
            "daily_demand": round(avg_daily, 2),
            "supplier_lead_time": 2
        })

    # 6. Bulk Load
    if products_to_insert:
        await db.products.insert_many(products_to_insert)
    
    if history_to_insert:
        # Batch insert to avoid timeouts
        chunk_size = 5000
        for i in range(0, len(history_to_insert), chunk_size):
            await db.sales_history.insert_many(history_to_insert[i:i + chunk_size])

    print(f"🚀 Success! Loaded {len(products_to_insert)} products with history ending {datetime.now().strftime('%Y-%m-%d')}.")

if __name__ == "__main__":
    asyncio.run(load_real_world_data())