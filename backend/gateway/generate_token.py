import jwt
import time

SECRET_KEY = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7"
ALGORITHM = "HS256"

payload = {
    "sub": "user_id_123",
    "role": "customer",
    "exp": int(time.time()) + 3600
}

token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
print(f"\n--- YOUR TEST JWT TOKEN ---")
print(f"Bearer {token}\n")
