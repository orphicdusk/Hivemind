import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

async def reset():
    uri = os.getenv("MONGO_URI")
    client = AsyncIOMotorClient(uri)
    db = client.hivemind_db

    # Clear only logs, keep products
    await db.logs.delete_many({})
    print("🧹 Wiped old logs. Dashboard is clean.")

if __name__ == "__main__":
    asyncio.run(reset())