import streamlit_authenticator as stauth
import yaml
from yaml.loader import SafeLoader
import importlib.metadata

try:
    version = importlib.metadata.version("streamlit-authenticator")
    print(f"Streamlit Authenticator Version: {version}")
except Exception as e:
    print(f"Could not get version: {e}")

print(f"Dir(stauth): {dir(stauth)}")

# Generate a valid hash for 'admin'
passwords_to_hash = ['admin']
try:
    hashed_passwords = stauth.Hasher(passwords_to_hash).generate()
    print(f"Generated Hash for 'admin': {hashed_passwords[0]}")
except Exception as e:
    print(f"Error generating hash: {e}")

# Try to load config
try:
    with open('config.yaml') as file:
        config = yaml.load(file, Loader=SafeLoader)
        print("Config loaded successfully.")
        
        current_hash = config['credentials']['usernames']['admin']['password']
        print(f"Current Hash in Config: {current_hash}")
        
except Exception as e:
    print(f"Error loading config: {e}")
