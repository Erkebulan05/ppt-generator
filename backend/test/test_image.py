import requests
import os
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("UNSPLASH_ACCESS_KEY")
print(f"Key found: {'YES' if key else 'NO'}")
print(f"Key value: {key}")

if key:
    url = f"https://api.unsplash.com/photos/random?query=artificial+intelligence&client_id={key}"
    try:
        res = requests.get(url, timeout=5)
        print(f"Status: {res.status_code}")
        data = res.json()
        if "errors" in data:
            print(f"Error: {data['errors']}")
        elif "urls" in data:
            print(f"Image URL: {data['urls']['regular'][:60]}...")
        else:
            print(f"Response: {data}")
    except Exception as e:
        print(f"Exception: {e}")