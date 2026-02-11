import pandas as pd
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

# We use the dataset hosted by the popular 'pandas_exercises' repo (Very stable)
DATA_URL = "https://raw.githubusercontent.com/guipsamora/pandas_exercises/master/07_Visualization/Online_Retail/Online_Retail.csv"

async def load_real_world_data():
    print("⏳ Downloading Real-World Retail Data... (This is ~45MB, might take 30s)")
    
    # 1. Load Data
    try:
        # This specific dataset requires ISO-8859-1 encoding
        df = pd.read_csv(DATA_URL, encoding="ISO-8859-1")
    except Exception as e:
        print(f"❌ Primary Link Failed: {e}")
        print("🔄 Trying Backup Source...")
        try:
            # Backup: Databricks hosted version
            BACKUP_URL = "https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/master/data/retail-data/all/online-retail-dataset.csv"
            df = pd.read_csv(BACKUP_URL)
        except Exception as e2:
             print(f"❌ All downloads failed. Please check internet. Error: {e2}")
             return

    print(f"✅ Downloaded {len(df)} rows. Cleaning...")

    # 2. Clean Data (The Real World is messy)
    # Remove rows with missing InvoiceDate or Quantity
    df = df.dropna(subset=['InvoiceDate', 'Quantity', 'UnitPrice'])
    
    # Convert Date
    # Try different formats because CSVs vary
    try:
        df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'])
    except:
        df['InvoiceDate'] = pd.to_datetime(df['InvoiceDate'], format='%m/%d/%Y %H:%M')

    # Remove Returns (Negative Quantity) and Bad Data
    df = df[df['Quantity'] > 0] 
    df = df[df['UnitPrice'] > 0] 
    
    # 3. Filter for Demo Speed
    # We take the Top 50 Items by Volume so the demo doesn't lag
    top_products = df.groupby('StockCode')['Quantity'].sum().nlargest(50).index
    df_top = df[df['StockCode'].isin(top_products)].copy()
    
    print(f"🔬 Filtered to Top 50 Best-Selling Items (from {len(df)} transactions).")

    # 4. Connect to DB
    uri = os.getenv("MONGO_URI")
    client = AsyncIOMotorClient(uri)
    db = client.hivemind_db
    
    # Clear old data
    await db.products.delete_many({})
    await db.sales_history.delete_many({})
    await db.logs.delete_many({})
    await db.forecast_plots.delete_many({})
    await db.pending_orders.delete_many({})

    products_to_insert = []
    history_to_insert = []

    # 5. Transform Data for Agents
    unique_codes = df_top['StockCode'].unique()
    
    print("⚙️  Processing Item Histories...")
    for code in unique_codes:
        item_df = df_top[df_top['StockCode'] == code]
        
        # Metadata
        name = item_df['Description'].mode()[0]
        price = float(item_df['UnitPrice'].mean())
        
        # Daily Sales History (Aggregated)
        daily_sales = item_df.groupby(item_df['InvoiceDate'].dt.date)['Quantity'].sum().reset_index()
        daily_sales.columns = ['ds', 'y']
        daily_sales['ds'] = pd.to_datetime(daily_sales['ds'])
        
        # Add to history list
        records = daily_sales.to_dict('records')
        for r in records:
            r['sku'] = str(code)
            r['ds'] = datetime.combine(r['ds'], datetime.min.time())
            history_to_insert.extend([r])
            
        # Initial Stock (Simulated based on velocity)
        avg_daily = daily_sales['y'].mean()
        current_stock = int(avg_daily * 7) # 1 week of stock
        
        products_to_insert.append({
            "sku": str(code),
            "name": str(name).title(),
            "category": "Real Retail",
            "price": round(price, 2),
            "stock": current_stock,
            "daily_demand": round(avg_daily, 2),
            "supplier_lead_time": 2
        })

    # 6. Bulk Insert
    if products_to_insert:
        await db.products.insert_many(products_to_insert)
        print(f"📦 Planted {len(products_to_insert)} Real Products.")
        
    if history_to_insert:
        # Chunk the insert to avoid Timeout
        chunk_size = 5000
        for i in range(0, len(history_to_insert), chunk_size):
            await db.sales_history.insert_many(history_to_insert[i:i + chunk_size])
        print(f"📚 Loaded {len(history_to_insert)} historical sales days.")

    print("🚀 Real-World Data Load Complete!")

if __name__ == "__main__":
    asyncio.run(load_real_world_data())