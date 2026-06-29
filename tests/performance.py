import time
import requests
import pytest
import random

API_URL = "http://localhost:8000/api/projects/1/calculate/meyerhof"

def test_performance_500_rows():
    """
    Performance Test:
    Memastikan perhitungan dapat dilakukan dengan respons time < 3 detik
    menggunakan input data Qc dan Fs sebanyak 500 baris data.
    """
    # Generate 500 rows of mock data
    num_rows = 500
    
    # We use depth_interval = 0.2 so pile_depth = 100.0 to pass validation
    depth_interval = 0.2
    pile_depth = 100.0
    
    qc_values = [round(random.uniform(10, 150), 2) for _ in range(num_rows)]
    fs_values = [round(random.uniform(0.1, 5.0), 2) for _ in range(num_rows)]
    
    payload = {
        "point_label": "Perf-Test-500",
        "depth_interval": depth_interval,
        "pile_diameter": 0.4,
        "pile_depth": pile_depth,
        "required_load": 800,
        "safety_factor": 2.5,
        "n_pile": 1,
        "m_pile": 1,
        "s_spacing": 0,
        "qc_values": qc_values,
        "fs_values": fs_values
    }
    
    # Record start time
    start_time = time.time()
    
    # Send POST request
    response = requests.post(
        API_URL, 
        json=payload,
        headers={"Accept": "application/json"}
    )
    
    # Record end time
    end_time = time.time()
    response_time = end_time - start_time
    
    # Assert successful response
    assert response.status_code == 200, f"Request failed with status {response.status_code}: {response.text}"
    
    # Assert response time < 3 seconds
    assert response_time < 3.0, f"Performance test failed! Response time was {response_time:.2f} seconds (expected < 3 seconds)"
    
    print(f"\nPerformance Test Passed! Response time for 500 rows: {response_time:.2f} seconds.")
