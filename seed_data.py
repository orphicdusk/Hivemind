import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
import random
from datetime import datetime, timedelta
import numpy as np

load_dotenv()

CATEGORIES = {
    "Electronics": ["Quantum Laptop", "Neural Headset", "Holo-Projector", "Smart Watch", "Drone"],
    "Clothing": ["Nano-Fiber Jacket", "LED Sneakers", "Thermal Tee", "Smart Jeans", "Hat"],
    "Home": ["Levitating Lamp", "Ergo Chair", "Smart Desk", "Self-Cleaning Mug", "Robot Vac"]
}

async def seed_world():
    uri = os.getenv("MONGO_URI")
    client = AsyncIOMotorClient(uri)
    db = client.hivemind_db
    
    # 1. Clear Everything
    await db.products.delete_many({})
    await db.sales_history.delete_many({})
    await db.logs.delete_many({})
    print("🧹 Cleared DB (Products, History, Logs).")

    products = []
    history_records = []
    
    # Generate 50 Products
    for i in range(1, 51):
        cat = random.choice(list(CATEGORIES.keys()))
        name = f"{random.choice(CATEGORIES[cat])} {random.choice(['Pro', 'X', 'Lite'])}"
        sku = f"SKU-{i:03d}"
        
        # Base Velocity (e.g., sells 10 units/day on average)
        base_demand = random.randint(5, 20)
        
        # 2. Generate 60 Days of History (The "Time Machine")
        # We add "Seasonality": Weekend sales are 1.5x higher
        current_stock = random.randint(10, 100)
        
        for day_ago in range(60, 0, -1):
            date = datetime.now() - timedelta(days=day_ago)
            
            # Seasonality Logic: If Saturday(5) or Sunday(6), boost demand
            is_weekend = date.weekday() >= 5
            daily_noise = np.random.normal(1.0, 0.2) # Random flux
            seasonality = 1.5 if is_weekend else 1.0
            
            qty_sold = int(base_demand * seasonality * daily_noise)
            qty_sold = max(0, qty_sold) # Can't sell negative
            
            history_records.append({
                "sku": sku,
                "ds": date, # 'ds' is required by Prophet
                "y": qty_sold # 'y' is required by Prophet
            })
            
        # Create Product
        products.append({
            "sku": sku,
            "name": name,
            "category": cat,
            "price": round(random.uniform(20.0, 999.0), 2),
            "stock": current_stock,
            "supplier_lead_time": random.randint(1, 3)
        })

    # 3. Bulk Insert
    await db.products.insert_many(products)
    await db.sales_history.insert_many(history_records)
    
    print(f"🌱 Planted {len(products)} products.")
    print(f"📚 Generated {len(history_records)} historical sales records for Prophet.")

if __name__ == "__main__":
    asyncio.run(seed_world())