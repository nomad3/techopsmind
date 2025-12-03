"""
Test script to verify search endpoint implementation
Run this after starting the backend with: cd backend && poetry run uvicorn main:app --reload
"""

import requests
import json

def test_search_endpoint():
    """Test the /api/search/servers endpoint"""

    base_url = "http://localhost:8000"

    # Test 1: Basic search
    print("Test 1: Basic search for 'database'")
    response = requests.post(
        f"{base_url}/api/search/servers",
        json={"query": "database"},
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Success: {data['status']}")
        print(f"Total results: {data['total']}")
        if data['results']:
            print(f"First result: {json.dumps(data['results'][0], indent=2)}")
    else:
        print(f"Error: {response.text}")
    print()

    # Test 2: Search with region filter
    print("Test 2: Search for 'application' in London (LD4)")
    response = requests.post(
        f"{base_url}/api/search/servers",
        json={"query": "application", "region": "LD4"},
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Success: {data['status']}")
        print(f"Total results: {data['total']}")
    else:
        print(f"Error: {response.text}")
    print()

    # Test 3: Search with custom limit
    print("Test 3: Search with limit=5")
    response = requests.post(
        f"{base_url}/api/search/servers",
        json={"query": "server", "limit": 5},
        headers={"Content-Type": "application/json"}
    )
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Success: {data['status']}")
        print(f"Total results: {data['total']}")
        print(f"Expected max 5, got: {len(data['results'])}")
    else:
        print(f"Error: {response.text}")

if __name__ == "__main__":
    try:
        test_search_endpoint()
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect to backend at http://localhost:8000")
        print("Make sure the backend is running:")
        print("  cd backend && poetry run uvicorn main:app --reload")
