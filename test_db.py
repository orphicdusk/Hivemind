import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def ping_server():
    uri = os.getenv("MONGO_URI")
    if not uri:
        print("❌ Error: MONGO_URI not found in .env file")
        return

    # Create a new client and connect to the server
    client = AsyncIOMotorClient(uri)
    
    # Send a ping to confirm a successful connection
    try:
        await client.admin.command('ping')
        print("✅ Pinged your deployment. You successfully connected to MongoDB!")
        
        # Create a test document to prove write access
        db = client.hivemind_db
        result = await db.test_collection.insert_one({"status": "active", "message": "System check"})
        print(f"✅ Write Test Successful. Inserted ID: {result.inserted_id}")
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(ping_server())