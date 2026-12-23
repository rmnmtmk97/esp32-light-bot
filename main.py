import os
import time
import asyncio
import httpx
from fastapi import FastAPI, Header, HTTPException

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
API_SECRET = os.environ.get("API_SECRET", "my_secret_123")
TIMEOUT_SEC = 75  # 75 секунд тиші = світла немає

app = FastAPI()
state = {"last_seen": 0.0, "status": "unknown"}

async def notify_tg(text: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient(timeout=10) as client:
        await client.post(url, json={"chat_id": CHAT_ID, "text": text})

@app.get("/heartbeat")
async def heartbeat(event: str = "heartbeat", x_api_key: str = Header(default="")):
    if x_api_key != API_SECRET:
        raise HTTPException(status_code=401, detail="Unauthorized")

    now = time.time()
    prev = state["status"]
    state["last_seen"] = now
    state["status"] = "online"

    if event == "boot" or prev == "offline":
        await notify_tg("💡 Світло є 💡")

    return {"ok": True}

async def watchdog_loop():
    while True:
        await asyncio.sleep(15)  # перевіряти стан кожні 15 сек
        if state["last_seen"] == 0:
            continue
        if time.time() - state["last_seen"] > TIMEOUT_SEC and state["status"] != "offline":
            state["status"] = "offline"
            await notify_tg("🔌 Світла немає (немає зв'язку з ESP) 🔌")

@app.on_event("startup")
async def on_startup():
    asyncio.create_task(watchdog_loop())
