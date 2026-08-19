import time
import os

print(f"[*] Notification Worker v1.5.0 initialized in {os.environ.get('ENVIRONMENT', 'production')}")
print("[*] Listening on event queue 'notifications.events'...")

def process_events():
    while True:
        # Simulate worker processing loop
        time.sleep(5)
        # print("[Notification Worker] Processed 10 async notifications.")

if __name__ == "__main__":
    process_events()
