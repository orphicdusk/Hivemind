import streamlit_authenticator as stauth
import inspect

print("--- Hasher Inspection ---")
try:
    print(f"Init Signature: {inspect.signature(stauth.Hasher.__init__)}")
except Exception as e:
    print(f"Could not get Hasher init signature: {e}")

print(f"Dir Hasher: {dir(stauth.Hasher)}")

print("\n--- Authenticate Inspection ---")
try:
    print(f"Init Signature: {inspect.signature(stauth.Authenticate.__init__)}")
except Exception as e:
    print(f"Could not get Authenticate init signature: {e}")
