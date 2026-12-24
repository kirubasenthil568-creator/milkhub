import requests
import time
import random

BASE_URL = "http://127.0.0.1:5000"

def test_flow():
    print("Testing End-to-End User Scoping...")
    
    # 1. Register Author A
    email_a = f"author_a_{random.randint(1000, 9999)}@test.com"
    phone_a = f"99999{random.randint(10000, 99999)}"
    res = requests.post(f"{BASE_URL}/author_signup", json={
        "author_name": "Author A",
        "milk_center_name": "Center A",
        "email": email_a,
        "phone": phone_a,
        "password": "pass"
    })
    print("Author A Signup:", res.json())
    author_id_a = res.json().get("author_id") # Note: earlier I changed response to return author_id in truncated session

    # Login Author A (just to verify)
    res = requests.post(f"{BASE_URL}/author_login", json={
        "author_input": email_a,
        "password": "pass"
    })
    print("Author A Login:", res.json())
    author_id_a = res.json()["author"]["author_id"]

    # 2. Register Author B
    email_b = f"author_b_{random.randint(1000, 9999)}@test.com"
    phone_b = f"88888{random.randint(10000, 99999)}"
    res = requests.post(f"{BASE_URL}/author_signup", json={
        "author_name": "Author B",
        "milk_center_name": "Center B",
        "email": email_b,
        "phone": phone_b,
        "password": "pass"
    })
    
    res = requests.post(f"{BASE_URL}/author_login", json={
        "author_input": email_b,
        "password": "pass"
    })
    print("Author B Login:", res.json())
    author_id_b = res.json()["author"]["author_id"]

    # 3. Both add user with ID "1"
    user_phone_a = f"77777{random.randint(10000, 99999)}"
    res = requests.post(f"{BASE_URL}/add_user", json={
        "author_id": author_id_a,
        "user_id": "1",
        "name": "User One A",
        "phone": user_phone_a,
        "password": "123"
    })
    print("Add User 1 (Author A):", res.json())

    user_phone_b = f"66666{random.randint(10000, 99999)}"
    res = requests.post(f"{BASE_URL}/add_user", json={
        "author_id": author_id_b,
        "user_id": "1",
        "name": "User One B",
        "phone": user_phone_b,
        "password": "123"
    })
    print("Add User 1 (Author B):", res.json())

    # 4. Add Milk to User 1 for Author A
    res = requests.post(f"{BASE_URL}/amcu_upload", json={
        "author_id": author_id_a,
        "date": "2024-05-01",
        "user_id": "1",
        "shift": "AM",
        "quantity": 10.5,
        "fat": 4.5,
        "snf": 8.5,
        "per_litre": 50,
        "total_amount": 525,
        "base_rate": 0
    })
    print("Add Milk (Author A, User 1):", res.json())

    # 5. Add Milk to User 1 for Author B
    res = requests.post(f"{BASE_URL}/amcu_upload", json={
        "author_id": author_id_b,
        "date": "2024-05-01",
        "user_id": "1",
        "shift": "PM",
        "quantity": 20,
        "fat": 5.0,
        "snf": 9.0,
        "per_litre": 55,
        "total_amount": 1100,
        "base_rate": 0
    })
    print("Add Milk (Author B, User 1):", res.json())

    # 6. Fetch Milk records scoped to Author A
    res = requests.get(f"{BASE_URL}/get_milk_records/1?author_id={author_id_a}")
    print("Fetch Milk A:", res.json())

    # 7. Fetch Milk records scoped to Author B
    res = requests.get(f"{BASE_URL}/get_milk_records/1?author_id={author_id_b}")
    print("Fetch Milk B:", res.json())

if __name__ == "__main__":
    test_flow()
