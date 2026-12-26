
import os
import json
import threading
import requests

from TikTokLive import TikTokLiveClient
from TikTokLive.events import ConnectEvent
from TikTokLive.client.errors import UserOfflineError

WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK")
USERS = [
    user.strip().lstrip("@")
    for user in os.getenv("TIKTOK_USERS", "").split(",")
    if user.strip()
]

STATE_FILE = "live_state.json"
CHECK_TIMEOUT = 25

if not WEBHOOK_URL:
    raise ValueError("DISCORD_WEBHOOK belum diatur!")

if not USERS:
    raise ValueError("TIKTOK_USERS masih kosong!")


def load_state():
    try:
        with open(STATE_FILE, "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_state(state):
    with open(STATE_FILE, "w") as file:
        json.dump(state, file, indent=4)


def send_notification(username):
    message = (
        f"🔴 **TIKTOK LIVE ALERT — SERAPHIC**\n"
        f"@{username} sekarang sedang LIVE!\n"
        f"https://www.tiktok.com/@{username}/live"
    )

    response = requests.post(
        WEBHOOK_URL,
        json={"content": message},
        timeout=15
    )
    response.raise_for_status()


def check_live(username):
    result = {"status": "unknown"}
    finished = threading.Event()

    client = TikTokLiveClient(unique_id=username)

    @client.on(ConnectEvent)
    async def on_connect(event):
        result["status"] = "live"
        finished.set()

    def run_client():
        try:
            client.run()
        except UserOfflineError:
            result["status"] = "offline"
            finished.set()
        except Exception as error:
            print(f"Error @{username}: {error}")
            finished.set()

    worker = threading.Thread(
        target=run_client,
        daemon=True
    )
    worker.start()

    finished.wait(CHECK_TIMEOUT)

    print(f"@{username}: {result['status']}")
    return result["status"]


def main():
    state = load_state()

    for username in USERS:
        print(f"Memeriksa @{username}...")

        status = check_live(username)

        if status == "unknown":
            print(f"Status @{username} belum dapat dipastikan.")
            continue

        was_live = state.get(username, False)

        if status == "live":
            if not was_live:
                try:
                    send_notification(username)
                    print(f"Notifikasi @{username} berhasil dikirim!")
                    state[username] = True
                except Exception as error:
                    print(f"Gagal mengirim Discord: {error}")
            else:
                print(f"@{username} masih LIVE, tidak mengirim ulang.")

        elif status == "offline":
            state[username] = False
            print(f"@{username} sedang offline.")

    save_state(state)


if __name__ == "__main__":
    main()
