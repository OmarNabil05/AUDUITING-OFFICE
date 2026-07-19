import requests

# Test login
resp = requests.post('http://127.0.0.1:3333/api/auth/login', 
                     json={'username': 'ahmed', 'password': 'admin123'}, timeout=5)
print(f'Login Status: {resp.status_code}')
data = resp.json()
if resp.status_code == 200:
    print(f'User: {data["user"]["full_name"]}')
    print(f'Role: {data["user"]["role_code"]}')
    print(f'Token: {data["access_token"][:40]}...')
    print(f'Permissions (cases): {data["permissions"].get("cases", [])}')
    print(f'Permissions (settings): {data["permissions"].get("settings", [])}')
    
    # Test /me endpoint with token
    token = data["access_token"]
    me_resp = requests.get('http://127.0.0.1:3333/api/auth/me', 
                           headers={'Authorization': f'Bearer {token}'}, timeout=5)
    print(f'\n/me Status: {me_resp.status_code}')
    if me_resp.status_code == 200:
        me = me_resp.json()
        print(f'Me username: {me["user"]["username"]}')
    
    # Test permissions endpoint
    perm_resp = requests.get('http://127.0.0.1:3333/api/auth/permissions/cases', 
                              headers={'Authorization': f'Bearer {token}'}, timeout=5)
    print(f'\n/permissions/cases Status: {perm_resp.status_code}')
    print(perm_resp.json())
else:
    print(f'Error: {data}')
