# probe.py
import os
from dotenv import load_dotenv
from websockets.sync.client import connect

load_dotenv()
cid = os.environ["DISCORD_CLIENT_ID"]

origins = [
    None,
    "https://discord.com",
    "https://ptb.discord.com",
    "https://canary.discord.com",
    "https://streamkit.discord.com",
    "http://localhost",
    "http://127.0.0.1",
]

def begin_probe():
    for origin in origins:
        try:
            with connect(
                f"ws://127.0.0.1:6463/?v=1&client_id={cid}&encoding=json",
                origin=origin,
                open_timeout=5,
            ) as ws:
                print(origin, "-> OK:", str(ws.recv(timeout=5))[:80])
        except Exception as e:
            print(origin, "-> failed:", e)

if __name__ == "__main__":
    begin_probe()