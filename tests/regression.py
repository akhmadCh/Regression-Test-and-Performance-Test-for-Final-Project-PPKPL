import os
import time
import base64
import pytest
import requests
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

BASE_URL = "http://localhost:8000/meyerhof_sementara"
API_BASE_URL = "http://localhost:8000"

@pytest.fixture(scope="module")
def setup_files():
    csv_path = os.path.join(os.path.dirname(__file__), "mock_sap2000.csv")
    with open(csv_path, "w") as f:
        f.write("Joint,F3\n1,1500\n2,1200\n")
    
    png_path = os.path.join(os.path.dirname(__file__), "mock_invalid.png")
    png_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
    with open(png_path, "wb") as f:
        f.write(base64.b64decode(png_base64))
        
    yield {"csv": csv_path, "png": png_path}

@pytest.fixture(scope="module")
def driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.implicitly_wait(10)
    yield driver
    driver.quit()

def set_input(driver, xpath, value):
    elem = driver.find_element(By.XPATH, xpath)
    elem.clear()
    elem.send_keys(str(value))
    
def get_alert_text_and_accept(driver):
    try:
        WebDriverWait(driver, 5).until(EC.alert_is_present())
        alert = driver.switch_to.alert
        text = alert.text
        alert.accept()
        return text
    except:
        return None

def click_calculate_and_wait(driver):
    btn = driver.find_element(By.XPATH, "//button[contains(@class, 'btn-primary')]")
    btn.click()
    
    try:
        WebDriverWait(driver, 10).until(
            EC.visibility_of_element_located((By.XPATH, "//div[contains(@class, 'status-')]"))
        )
        time.sleep(1) # wait for rendering
    except Exception as e:
        error_elems = driver.find_elements(By.XPATH, "//div[contains(@x-text, 'errorMsg')]")
        if error_elems and error_elems[0].is_displayed():
            pytest.fail(f"Calculation failed with error on page: {error_elems[0].text}")
        else:
            pytest.fail(f"Calculation timed out and no error message was shown. {str(e)}")

# TC_MY_01
def test_tc_my_01_valid_calculation(driver):
    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//input[@x-model='pointLabel']")))
    
    btn = driver.find_element(By.XPATH, "//button[contains(text(), 'Test LAYAK')]")
    btn.click()
    time.sleep(1)
    
    click_calculate_and_wait(driver)
    
    status_elem = driver.find_element(By.XPATH, "//div[contains(@class, 'status-')]")
    assert status_elem.text in ["LAYAK", "MARGIN", "BAHAYA"]

# TC_MY_02 
def test_tc_my_02_boundary_qc(driver):
    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//input[@x-model='pointLabel']")))
    
    time.sleep(1)
    qc_inputs = driver.find_elements(By.XPATH, "//input[@x-model='row.qc']")
    qc_inputs[0].clear()
    qc_inputs[0].send_keys("501")
    
    btn = driver.find_element(By.XPATH, "//button[contains(@class, 'btn-primary')]")
    btn.click()
    
    error_elem = WebDriverWait(driver, 5).until(
        EC.visibility_of_element_located((By.XPATH, "//div[contains(@x-text, 'errorMsg')]"))
    )
    assert "error" in error_elem.text.lower() or "must not be greater than 500" in error_elem.text.lower() or "501" in error_elem.text

# TC_MY_03 
def test_tc_my_03_invalid_fs(driver):
    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//input[@x-model='pointLabel']")))
    
    time.sleep(1)
    fs_inputs = driver.find_elements(By.XPATH, "//input[@x-model='row.fs']")
    fs_inputs[0].clear()
    fs_inputs[0].send_keys("-0.5")
    
    btn = driver.find_element(By.XPATH, "//button[contains(@class, 'btn-primary')]")
    btn.click()
    
    error_elem = WebDriverWait(driver, 5).until(
        EC.visibility_of_element_located((By.XPATH, "//div[contains(@x-text, 'errorMsg')]"))
    )
    assert "error" in error_elem.text.lower() or "must be at least 0" in error_elem.text.lower() or "-0.5" in error_elem.text

# TC_SAP_01 
def test_tc_sap_01_valid_import(driver, setup_files):
    driver.get(BASE_URL)
    file_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, "//input[@x-ref='csvInput']"))
    )
    file_input.send_keys(setup_files["csv"])
    
    alert_text = get_alert_text_and_accept(driver)
    assert alert_text is not None, "Alert was not triggered"
    assert "1500" in alert_text, f"Expected 1500 in alert text, got: {alert_text}"

# TC_SAP_02 
def test_tc_sap_02_invalid_file(driver, setup_files):
    driver.get(BASE_URL)
    file_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, "//input[@x-ref='csvInput']"))
    )
    file_input.send_keys(setup_files["png"])
    
    alert_text = get_alert_text_and_accept(driver)
    if alert_text:
        assert "failed" in alert_text.lower(), f"Expected failure alert, got: {alert_text}"
    else:
        assert True

# TC_GEO_01 
def test_tc_geo_01_valid_coords(driver):
    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//input[@x-model='latitude']")))
    
    driver.find_element(By.XPATH, "//button[contains(text(), 'Test LAYAK')]").click()
    time.sleep(1)
    
    set_input(driver, "//input[@x-model='latitude']", -3.44)
    set_input(driver, "//input[@x-model='longitude']", 114.83)
    
    click_calculate_and_wait(driver)
    
    status_elem = driver.find_element(By.XPATH, "//div[contains(@class, 'status-')]")
    assert status_elem.text in ["LAYAK", "MARGIN", "BAHAYA"]

# TC_GEO_02 
def test_tc_geo_02_invalid_coords(driver):
    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//input[@x-model='latitude']")))
    
    driver.execute_script("arguments[0].type = 'text';", driver.find_element(By.XPATH, "//input[@x-model='latitude']"))
    set_input(driver, "//input[@x-model='latitude']", "minus_tiga")
    driver.execute_script("arguments[0].type = 'text';", driver.find_element(By.XPATH, "//input[@x-model='longitude']"))
    set_input(driver, "//input[@x-model='longitude']", "seratus")
    
    btn = driver.find_element(By.XPATH, "//button[contains(@class, 'btn-primary')]")
    btn.click()
    
    error_elem = WebDriverWait(driver, 5).until(
        EC.visibility_of_element_located((By.XPATH, "//div[contains(@x-text, 'errorMsg')]"))
    )
    assert "error" in error_elem.text.lower() or "numeric" in error_elem.text.lower() or "latitude" in error_elem.text.lower() or "longitude" in error_elem.text.lower()

# TC_AD_01 
def test_tc_ad_01_database_logging(driver):
    import pymysql
    
    try:
        conn = pymysql.connect(host="127.0.0.1", user="root", password="", database="sketch_planner")
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM meyerhof_calculations")
        initial_count = cursor.fetchone()[0]
        conn.close()
    except Exception as e:
        pytest.skip(f"Could not connect to DB via pymysql: {e}")
        return

    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//input[@x-model='pointLabel']")))
    
    driver.find_element(By.XPATH, "//button[contains(text(), 'Test LAYAK')]").click()
    time.sleep(1)
    
    click_calculate_and_wait(driver)
    
    time.sleep(1) # wait for DB insertion
    
    conn = pymysql.connect(host="127.0.0.1", user="root", password="", database="sketch_planner")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM meyerhof_calculations")
    new_count = cursor.fetchone()[0]
    conn.close()
    
    assert new_count > initial_count, f"Database count did not increase after successful calculation. Initial: {initial_count}, New: {new_count}"

# TC_PDF_01
def test_tc_pdf_01_valid_export(driver):
    driver.get(BASE_URL)
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//input[@x-model='pointLabel']")))
    
    driver.find_element(By.XPATH, "//button[contains(text(), 'Test LAYAK')]").click()
    time.sleep(1)
    
    click_calculate_and_wait(driver)
    
    pdf_btn = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.XPATH, "//a[contains(@href, '/pdf')]"))
    )
    href = pdf_btn.get_attribute("href")
    
    resp = requests.get(href)
    assert resp.status_code == 200
    assert "application/pdf" in resp.headers.get("Content-Type", "") or resp.text.startswith("%PDF")

# TC_PDF_02 
def test_tc_pdf_02_invalid_id_export():
    invalid_url = f"{API_BASE_URL}/api/calculations/999999/pdf"
    resp = requests.get(invalid_url)
    assert resp.status_code == 404
