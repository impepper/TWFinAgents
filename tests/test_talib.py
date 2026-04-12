import json
import subprocess
import numpy as np

def generate_mock_data(periods=100):
    # 生成模擬的上漲趨勢數據
    base = 100
    history = []
    for i in range(periods):
        price = base + i * 0.5 + np.random.normal(0, 1)
        history.append({
            "open": price - 0.5,
            "high": price + 1,
            "low": price - 1,
            "close": price,
            "volume": 1000
        })
    return history

def test_talib_integration():
    mock_input = {
        "sid": "TEST_STOCK",
        "history": generate_mock_data()
    }
    
    process = subprocess.Popen(
        ['python', 'agents/technical_analyst/scripts/analyze.py'],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    stdout, stderr = process.communicate(input=json.dumps(mock_input))
    
    if stderr:
        print(f"Error: {stderr}")
    else:
        try:
            result = json.loads(stdout)
            print("--- Analysis Result ---")
            print(json.dumps(result, indent=2, ensure_ascii=False))
            print("-----------------------")
            if "RSI" in result.get("summary", ""):
                print("SUCCESS: TA-Lib indicators detected in output summary.")
        except Exception as e:
            print(f"Failed to parse output: {e}\nOutput was: {stdout}")

if __name__ == "__main__":
    test_talib_integration()
