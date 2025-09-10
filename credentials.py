import requests
from datetime import datetime
import pwinput
import jwt

base_url = "https://prod.api.swiftprojects.io"

def get_token():
    # Prompt for username and password until valid token is obtained
    token = None
    while not token:
        print("Please enter your login credentials. (swiftprojects.io management account)")
        USERNAME = input("Enter your email: ")
        PASSWORD = pwinput.pwinput(prompt="Enter your password: ", mask="*")
        url = f"{base_url}/api/auth/token"
        headers = {
            'Content-Type': 'application/json'
        }
        payload = {
            "grantType": "password",
            "include": ["profile", "firebaseToken"],
            "username": USERNAME,
            "password": PASSWORD,
            "scope": "openid"
        }
        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            token = response.json().get("idToken")
        except requests.exceptions.RequestException as e:
            print(f"❌ {datetime.now():%Y-%m-%d %H:%M:%S} | Error obtaining token: {e}")
            print("Please try again.")
    print(f"✅ {datetime.now():%Y-%m-%d %H:%M:%S} | Token obtained successfully.")
    return token

def get_user_id(token):
    decoded = jwt.decode(token.encode(), options={"verify_signature": False})
    return decoded.get("sub").replace("|", ":")
