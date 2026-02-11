import streamlit_authenticator as stauth

try:
    # Based on previous deduction: Hasher init takes no args, hash() method takes password
    hasher = stauth.Hasher()
    hashed_pw = hasher.hash('admin')
    
    with open("valid_hash.txt", "w") as f:
        f.write(hashed_pw)
        
    print(f"SUCCESS: {hashed_pw}")
    
except Exception as e:
    print(f"FAILED: {e}")
