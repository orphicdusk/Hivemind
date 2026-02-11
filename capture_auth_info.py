import streamlit_authenticator as stauth
import importlib.metadata

# Capture Version
try:
    version = importlib.metadata.version("streamlit-authenticator")
    with open("version_info.txt", "w") as f:
        f.write(version)
except Exception as e:
    with open("version_info.txt", "w") as f:
        f.write(f"Error: {e}")

# Generate and Capture Hash
try:
    hashed_passwords = stauth.Hasher(['admin']).generate()
    with open("new_hash.txt", "w") as f:
        f.write(hashed_passwords[0])
except Exception as e:
    with open("new_hash.txt", "w") as f:
        f.write(f"Error: {e}")
