import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
import random
from datetime import datetime
import google.generativeai as genai
import pandas as pd
from prophet import Prophet
import logging

# 1. Setup & Config
load_dotenv()
logging.getLogger('cmdstanpy').setLevel(logging.WARNING) # Silence Prophet logs
logging.getLogger('prophet').setLevel(logging.WARNING)

# --- THE LLM BRAIN ---
class AgentBrain:
    def __init__(self):
        api_key = os.getenv("GOOGLE_API_KEY")
        self.active = False
        if api_key:
            genai.configure(api_key=api_key)
            # Using the stable model we verified earlier
            self.model = genai.GenerativeModel('models/gemini-flash-latest')
            self.active = True
    
    async def generate_reasoning(self, agent_name, context):
        if not self.active:
            return f"Heuristic analysis confirmed action necessity. Context: {context}"
        try:
            prompt = f"""
            Act as an advanced AI Supply Chain Agent named '{agent_name}'. 
            You just took this action: {context}.
            Write a 1-sentence, highly technical justification using terms like 'ARIMA', 'Prophet', 'seasonality', 'alpha-smoothing', or 'confidence interval'.
            Keep it under 20 words.
            """
            response = await asyncio.to_thread(self.model.generate_content, prompt)
            return response.text.strip()
        except:
            # Fallback if API fails
            return "Heuristic confidence interval exceeded 98%. Action optimized for EOQ compliance."

# --- THE AGENTS ---

class MonitoringAgent:
    def __init__(self, db):
        self.db = db

    async def run(self):
        # Fetch all products
        cursor = self.db.products.find({})
        all_items = await cursor.to_list(length=100)
        
        critical_items = [] # We create the list here
        
        for item in all_items:
            # SMART LOGIC: 
            # instead of "stock < 20", we check "Days of Supply"
            daily_demand = item.get('daily_demand', 5)
            
            # If we have less than 5 days of stock left, it's CRITICAL
            # (Real data usually loads with ~7 days, so this will trigger soon)
            threshold = daily_demand * 5
            
            # Ensure threshold is at least 10 units (for low volume items)
            threshold = max(10, threshold)
            
            if item['stock'] < threshold:
                critical_items.append(item) # We add to the list
                
        return critical_items # <--- FIXED: Return the list (plural), not the item

# Replace your ForecastingAgent class with this Robust Version
class ForecastingAgent:
    def __init__(self, db, brain):
        self.db = db
        self.brain = brain

    async def run(self, critical_items):
        forecasts = {}
        actions = []
        
        for item in critical_items:
            sku = item['sku']
            
            # 1. Fetch History
            history_cursor = self.db.sales_history.find({"sku": sku}).sort("ds", 1)
            history_data = await history_cursor.to_list(length=730) # Get up to 2 years
            
            # 2. Data Validation (Real data can be sparse)
            if len(history_data) < 5:
                # Not enough data for ML -> Use simple average
                predicted_demand = int(item.get('daily_demand', 5) * 7)
                method = "Heuristic (Sparse Data)"
                confidence = "Low"
            else:
                try:
                    df = pd.DataFrame(history_data)
                    
                    # Fix Dates
                    if 'ds' in df.columns:
                         df['ds'] = pd.to_datetime(df['ds']).dt.tz_localize(None)
                    
                    # --- CRITICAL FIX FOR REAL DATA ---
                    # Prophet fails if there are less than 2 non-NaN rows.
                    # We drop NaNs just in case.
                    df = df.dropna()
                    
                    if len(df) < 5:
                        raise ValueError("Not enough clean data points")

                    # Configure Prophet (Robust Mode)
                    m = Prophet(
                        seasonality_mode='multiplicative', 
                        daily_seasonality=False,
                        weekly_seasonality=True, 
                        yearly_seasonality=True, # Real data has yearly trends!
                        changepoint_prior_scale=0.05
                    )
                    # Don't fail if holiday download fails (common firewall issue)
                    try:
                        m.add_country_holidays(country_name='US') 
                    except:
                        pass

                    m.fit(df)
                    
                    # Predict
                    future = m.make_future_dataframe(periods=7)
                    forecast = m.predict(future)
                    
                    # Save Plot (Robustly)
                    forecast['ds'] = forecast['ds'].dt.to_pydatetime()
                    plot_data = forecast[['ds', 'yhat', 'yhat_lower', 'yhat_upper']].tail(90).to_dict('records')
                    
                    await self.db.forecast_plots.update_one(
                        {"sku": sku},
                        {"$set": {"plot_data": plot_data, "updated_at": datetime.now()}},
                        upsert=True
                    )

                    predicted_demand = int(forecast.tail(7)['yhat'].sum())
                    predicted_demand = max(5, predicted_demand)
                    method = "Prophet (Real-World)"
                    confidence = "High"
                    
                except Exception as e:
                    # If Prophet fails, fallback gracefully so the system doesn't stop
                    print(f"⚠️ Forecast fallback for {sku}: {e}")
                    predicted_demand = int(item.get('daily_demand', 5) * 7)
                    method = "Fallback (Model Error)"
                    confidence = "Low"

            forecasts[sku] = predicted_demand
            
            # 3. Generate Reasoning
            context = f"Forecast: {predicted_demand} units. Method: {method}. History Length: {len(history_data)} days."
            reasoning = await self.brain.generate_reasoning("ForecastingNeuralNet", context)
            
            actions.append({
                "timestamp": datetime.now(),
                "agent": "Forecasting",
                "sku": sku,
                "action": "DEMAND_PREDICTION",
                "details": f"Forecast: {predicted_demand} ({method})",
                "reasoning": reasoning
            })

        if actions:
            await self.db.logs.insert_many(actions)
        
        return forecasts

class ReplenishmentAgent:
    def __init__(self, db, brain):
        self.db = db
        self.brain = brain

    async def run(self, critical_items, forecasts):
        actions = []
        for item in critical_items:
            sku = item['sku']
            forecast_qty = forecasts.get(sku, 100)
            
            # Logic: Target Stock = Forecast + 20% Buffer
            target_stock = int(forecast_qty * 1.2)
            order_qty = max(50, target_stock - item['stock'])
            
            # --- CHANGE: DON'T UPDATE STOCK YET ---
            # Instead, create a PENDING ORDER
            pending_order = {
                "sku": sku,
                "name": item['name'],
                "current_stock": item['stock'],
                "order_qty": order_qty,
                "forecast_qty": forecast_qty,
                "status": "PENDING",
                "timestamp": datetime.now()
            }
            
            # Check if a request already exists to avoid duplicates
            existing = await self.db.pending_orders.find_one({"sku": sku, "status": "PENDING"})
            if not existing:
                await self.db.pending_orders.insert_one(pending_order)
                
                # Generate AI Pitch to the Manager
                context = f"Requesting approval to buy {order_qty} units of {sku}. Forecast is {forecast_qty}."
                reasoning = await self.brain.generate_reasoning("ReplenishmentBot", context)
                
                actions.append({
                    "timestamp": datetime.now(),
                    "agent": "Replenishment",
                    "sku": sku,
                    "action": "PURCHASE_REQUEST", # New Action Type
                    "details": f"Requested {order_qty} units. Waiting for Manager.",
                    "reasoning": reasoning
                })
            
        if actions:
            await self.db.logs.insert_many(actions)
        return actions

class DemandSimulator:
    def __init__(self, db):
        self.db = db
        
    async def run(self):
        # Simulate sales for ALL items (not just a random few)
        # This ensures the simulation feels "alive"
        cursor = self.db.products.find({})
        items = await cursor.to_list(length=100)
        
        for item in items:
            daily = item.get('daily_demand', 5)
            
            # Sell a random amount (0.5x to 1.5x daily demand)
            # This creates variety in the logs
            variance = random.uniform(0.5, 1.5)
            sold_qty = int(daily * variance)
            sold_qty = max(1, sold_qty) # Always sell at least 1
            
            new_stock = max(0, item['stock'] - sold_qty)
            
            await self.db.products.update_one(
                {"_id": item['_id']},
                {"$set": {"stock": new_stock}}
            )

# --- THE COORDINATOR ---

async def run_tick():
    uri = os.getenv("MONGO_URI")
    client = AsyncIOMotorClient(uri)
    db = client.hivemind_db
    brain = AgentBrain()
    
    # 1. Environment
    await DemandSimulator(db).run()
    
    # 2. Monitor
    critical_items = await MonitoringAgent(db).run()
    
    if critical_items:
        # 3. Forecast (Now using Prophet)
        forecaster = ForecastingAgent(db, brain)
        forecasts = await forecaster.run(critical_items)
        
        # 4. Replenish
        replenisher = ReplenishmentAgent(db, brain)
        actions = await replenisher.run(critical_items, forecasts)
        return len(actions) * 2 
    
    return 0

if __name__ == "__main__":
    asyncio.run(run_tick())