import streamlit_authenticator as stauth

print("Attempt 1: Hasher(['admin']).generate()")
try:
    h = stauth.Hasher(['admin']).generate()
    print(f"SUCCESS: {h}")
except Exception as e:
    print(f"FAILED: {e}")

print("\nAttempt 2: Hasher(passwords=['admin']).generate()")
try:
    h = stauth.Hasher(passwords=['admin']).generate()
    print(f"SUCCESS: {h}")
except Exception as e:
    print(f"FAILED: {e}")

print("\nAttempt 3: stauth.Hasher().hash('admin')")
try:
    h = stauth.Hasher().hash('admin')
    print(f"SUCCESS: {h}")
except Exception as e:
    print(f"FAILED: {e}")

print("\nAttempt 4: Use new utility function if exists")
if hasattr(stauth, 'utilities'):
     pass 
