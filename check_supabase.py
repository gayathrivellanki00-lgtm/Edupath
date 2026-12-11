
import os
import socket
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv(".env", override=True)

url = os.getenv("SUPABASE_URL", "").strip().strip('"').strip("'")

print("URL configured:", bool(url))

parsed = urlparse(url)
host = parsed.hostname

print("Valid HTTPS URL:", parsed.scheme == "https" and bool(host))
print("Supabase hostname:", host)

if host:
    try:
        ip = socket.gethostbyname(host)
        print("DNS resolution successful:", ip)
    except socket.gaierror as e:
        print("DNS resolution failed:", e)
else:
    print("Invalid Supabase URL")
