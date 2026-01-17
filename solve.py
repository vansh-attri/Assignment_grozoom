#!/usr/bin/env python3
"""
Automated Registration Script for Secured Portal

This script bypasses a multi-step security system to register an account.
It reverse-engineers the portal's JavaScript to understand the required
encryption keys, challenge solutions, and API flow.
"""

import requests
import json
import base64
import hashlib
import time
import random
import string
import sys
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad

# Portal URL
BASE_URL = "http://51.195.24.179:8000"

# Encryption keys (extracted from obfuscated JavaScript)
ENCRYPTION_KEY = b"CandidateTestKey"   # 16-byte key for AES-128
ENCRYPTION_IV = b"CandidateTest_IV"    # 16-byte initialization vector

# Secret string for credential verification (decoded from JS, converted to hex)
SECRET_STRING = "(9999dfhfdfdhdfsjhdfshjddhfdh5656)".encode().hex()


class RegistrationBot:
    def __init__(self):
        # Create a session to maintain cookies across requests
        self.session = requests.Session()
        
        # Set headers to mimic a real Chrome browser
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Content-Type': 'application/json',
            'Origin': BASE_URL,
            'Referer': f'{BASE_URL}/',
        })

    def encrypt_data(self, data):
        """
        Encrypt data using AES-128-CBC (same as the portal's JavaScript).
        Returns the encrypted data as a base64 string.
        """
        json_string = json.dumps(data, separators=(',', ':'))
        cipher = AES.new(ENCRYPTION_KEY, AES.MODE_CBC, ENCRYPTION_IV)
        padded_data = pad(json_string.encode('utf-8'), AES.block_size)
        encrypted = cipher.encrypt(padded_data)
        return base64.b64encode(encrypted).decode('utf-8')

    def solve_math_challenge(self, c1, c2, c3):
        """Solve: (c1 * c2 + c3) mod 1000. Values are base64 encoded."""
        val1 = int(base64.b64decode(c1).decode())
        val2 = int(base64.b64decode(c2).decode())
        val3 = int(base64.b64decode(c3).decode())
        return (val1 * val2 + val3) % 1000

    def solve_sequence_challenge(self, sequence):
        """Solve: add the last two numbers in the sequence."""
        numbers = [int(base64.b64decode(v).decode()) for v in sequence]
        return numbers[-1] + numbers[-2]

    def solve_hash_chain(self, seed, iterations):
        """Apply SHA256 hash repeatedly (iterations times)."""
        result = seed
        for _ in range(iterations):
            result = hashlib.sha256(result.encode()).hexdigest()
        return result

    def create_credential_proof(self, email, password):
        """Create proof: MD5(email_hash:password_hash:secret)"""
        email_hash = hashlib.md5(email.encode()).hexdigest()
        password_hash = hashlib.md5(password.encode()).hexdigest()
        combined = f"{email_hash}:{password_hash}:{SECRET_STRING}"
        proof = hashlib.md5(combined.encode()).hexdigest()
        return {'email_hash': email_hash, 'password_hash': password_hash, 'proof': proof}

    def generate_fake_fingerprint(self):
        """Generate a random browser fingerprint."""
        return hashlib.md5(f"canvas_{random.random()}".encode()).hexdigest()[:24]

    def generate_fake_mouse_movements(self):
        """Generate fake mouse data to appear human."""
        movements = []
        x, y = random.randint(100, 300), random.randint(100, 300)
        t = int(time.time() * 1000)
        for _ in range(random.randint(15, 25)):
            x += random.randint(-20, 20)
            y += random.randint(-20, 20)
            t += random.randint(50, 150)
            movements.append({'x': max(0, x), 'y': max(0, y), 't': t})
        return movements

    def register(self, username, email, password):
        """Main registration flow - 5 security steps."""
        print(f"\n{'='*60}")
        print("Starting automated registration...")
        print(f"{'='*60}\n")

        # STEP 1: Initialize Session
        print("[Step 1/5] Getting session...")
        response = self.session.get(f"{BASE_URL}/api/v1/init")
        if response.status_code != 200:
            print(f"   FAILED: {response.text}")
            return False
        
        init_data = response.json()
        session_id = init_data['session_id']
        request_token = init_data['request_token']
        math_answer = self.solve_math_challenge(init_data['c1'], init_data['c2'], init_data['c3'])
        print(f"   Session: {session_id[:16]}...")
        print(f"   Math answer: {math_answer}")

        # STEP 2: Device Verification
        print("\n[Step 2/5] Device check...")
        response = self.session.post(f"{BASE_URL}/api/v1/device_check", json={
            'webgl_vendor': 'Google Inc. (Intel)',
            'webgl_renderer': 'ANGLE (Intel, Intel(R) UHD Graphics 630)',
            'request_token': request_token,
            'math_proof': math_answer,
            'canvas_fingerprint': self.generate_fake_fingerprint()
        })
        if response.status_code != 200:
            print(f"   FAILED: {response.text}")
            return False
        verification_token = response.json()['v_token']
        print(f"   Verification token: {verification_token}")

        # STEP 3: Security Verification
        print("\n[Step 3/5] Security check...")
        sequence_answer = self.solve_sequence_challenge(init_data['seq'])
        encrypted_data = self.encrypt_data({
            'timestamp': int(time.time() * 1000),
            'user_hash': hashlib.md5(username.encode()).hexdigest(),
            'nonce': ''.join(random.choices(string.ascii_lowercase + string.digits, k=7)),
            'session': session_id
        })
        response = self.session.post(f"{BASE_URL}/api/v1/security_verify", json={
            'payload': encrypted_data,
            'seq_proof': sequence_answer,
            'v_token': verification_token
        })
        if response.status_code != 200:
            print(f"   FAILED: {response.text}")
            return False
        print(f"   Sequence answer: {sequence_answer}")
        print(f"   Security passed!")

        # STEP 4: Location Verification
        print("\n[Step 4/5] Location check...")
        hash_answer = self.solve_hash_chain(init_data['hc_s'], init_data['hc_i'])
        response = self.session.post(f"{BASE_URL}/api/v1/geo_validate", json={
            'country': 'IN',
            'timezone': 'Asia/Kolkata',
            'currency': 'INR',
            'hash_proof': hash_answer
        })
        if response.status_code != 200:
            print(f"   FAILED: {response.text}")
            return False
        final_token = response.json()['final_token']
        print(f"   Hash chain solved!")
        print(f"   Final token: {final_token}")

        # STEP 5: Complete Registration
        print("\n[Step 5/5] Submitting registration...")
        credentials = self.create_credential_proof(email, password)
        response = self.session.post(f"{BASE_URL}/api/v1/complete_registration", json={
            'username': username,
            'email': email,
            'password': password,
            'email_hash': credentials['email_hash'],
            'password_hash': credentials['password_hash'],
            'credential_proof': credentials['proof'],
            'final_token': final_token,
            'mouse_data': self.generate_fake_mouse_movements()
        })
        
        print(f"\n{'='*60}")
        print(f"Result: {response.status_code}")
        print(f"{response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print("\n*** SUCCESS! ***")
            if 'flag' in result:
                print(f"*** FLAG: {result['flag']} ***")
            return True
        return False


def main():
    # Generate unique credentials using timestamp
    timestamp = int(time.time())
    username = f"testuser_{timestamp}"
    email = f"test_{timestamp}@example.com"
    password = f"SecurePass_{timestamp}!"
    
    print(f"Username: {username}")
    print(f"Email: {email}")
    print(f"Password: {password}")
    
    bot = RegistrationBot()
    success = bot.register(username, email, password)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
