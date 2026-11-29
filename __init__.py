from xxlimited import Str
import os
import time
import json

import requests
from dotenv import load_dotenv
from pypresence import Presence

load_dotenv(override=True)

CONFIG_PATH = "./bin/config.json"
CONFIG_MODE = "r"

config = None

with open(CONFIG_PATH, CONFIG_MODE) as file:
    config = json.load(file)

STEAM_API_KEY = os.environ["STEAM_API_KEY"]
STEAM_ID = os.environ["STEAM_ID"]
DISCORD_CLIENT_ID = os.environ["DISCORD_CLIENT_ID"]
RUNTIME_DIR = os.environ.get("XDG_RUNTIME_DIR", "/run/user/1000")
STEAM_SUMMARY_URL = config["steam_summaries_url"]
IPC_PIPE_PREFIX = config["pipe_prefix"]
PLAYER_GET_API_PARAM = config["player_get_api_param"]
RPC_STATE = config["discord_rpc_state"]
RPC_GAME_PREFIX = config["discord_rpc_game_pref"]
RPC_LARGE_IMAGE = config["discord_rpc_l_image"]

if not IPC_PIPE_PREFIX.endswith("-"):
    IPC_PIPE_PREFIX = IPC_PIPE_PREFIX + "-"

if not RPC_GAME_PREFIX.endswith(" "):
    RPC_GAME_PREFIX = RPC_GAME_PREFIX + " "


def get_current_game():
    url = STEAM_SUMMARY_URL
    params = {"key": STEAM_API_KEY, "steamids": STEAM_ID}
    r = requests.get(url, params=params, timeout=10)
    r.raise_for_status()
    player = r.json()["response"]["players"][0]
    return player.get(PLAYER_GET_API_PARAM)


IPC_DIRS = [
    RUNTIME_DIR,
    os.path.join(RUNTIME_DIR, "app", "com.discordapp.Discord"),
    os.path.join(RUNTIME_DIR, "snap.discord"),
]

def find_ipc_pipe():
    for d in IPC_DIRS:
        for n in range(10):
            if os.path.exists(os.path.join(d, f"{IPC_PIPE_PREFIX}{n}")):
                return n
    return None


def connect_rpc():
    pipe = find_ipc_pipe()
    if pipe is None:
        print(f"No discord-ipc socket found in {RUNTIME_DIR}. "
              "Is Equibop running, and does the Flatpak override expose the socket?")
        return None
    try:
        rpc = Presence(DISCORD_CLIENT_ID, pipe=pipe)
        rpc.connect()
    except Exception as e:
        print(f"Socket discord-ipc-{pipe} exists but connecting failed: {e}")
        return None
    print(f"Connected via discord-ipc-{pipe}.")
    return rpc


rpc = None
last_game = None

while True:
    if rpc is None:
        rpc = connect_rpc()
        last_game = None

    if rpc is not None:
        try:
            game = get_current_game()
            if game and game != last_game:
                print(f"{RPC_GAME_PREFIX}{game}")
                rpc.update(
                    name=game,
                    details=f"{RPC_GAME_PREFIX}{game}",
                    state=RPC_STATE,
                    start=int(time.time()),
                    large_image=RPC_LARGE_IMAGE,
                    large_text=game,
                )
            elif not game and last_game:
                print("Stopped playing.")
                rpc.clear()
            last_game = game
        except (BrokenPipeError, ConnectionError, OSError) as e:
            print(f"Lost connection to Discord: {e}")
            rpc = None
        except Exception as e:
            print("Error:", e)

    time.sleep(15)