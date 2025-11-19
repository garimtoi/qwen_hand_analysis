"""
파일이 ACTIVE 상태가 될 때까지 기다렸다가 분석하는 스크립트
"""

import os
import time
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Configure
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

file_name = "files/166weqrfitb8"

print("[*] Waiting for file to become ACTIVE...")
print(f"[*] File: {file_name}")

# Wait for file to be ready
max_wait = 300  # 5 minutes max
start_time = time.time()
check_interval = 10  # Check every 10 seconds

while True:
    try:
        file = genai.get_file(name=file_name)
        elapsed = int(time.time() - start_time)

        print(f"[{elapsed}s] State: {file.state.name} ({file.state})")

        if file.state.name == "ACTIVE":
            print(f"\n[OK] File is ACTIVE after {elapsed} seconds!")
            break

        if elapsed > max_wait:
            print(f"\n[WARNING] Max wait time ({max_wait}s) exceeded")
            print("File might need more time to process. Try again later.")
            exit(1)

        time.sleep(check_interval)

    except Exception as e:
        print(f"[ERROR] {e}")
        exit(1)

# Now analyze
print("\n[+] Starting analysis...")

prompt = """Analyze this poker game video and provide detailed information:

1. **Playing Cards Detection**:
   - Identify ALL visible playing cards (community cards and player hole cards)
   - For each card, specify: suit (Spade Heart Diamond Club) and rank (A, K, Q, J, 10-2)
   - Provide timestamps when each card is revealed

2. **Game Structure**:
   - Identify the flop (first 3 community cards) timestamp
   - Identify the turn (4th community card) timestamp
   - Identify the river (5th community card) timestamp
   - Note any player hole cards that are shown

3. **Table Layout**:
   - Describe the camera angle (top-down, player POV, etc.)
   - Note video quality and card visibility

4. **Confidence Assessment**:
   - Rate your confidence in card detection (High/Medium/Low)
   - Note any cards that are unclear or partially visible

Format your response as:
- **Flop (timestamp)**: Card1, Card2, Card3
- **Turn (timestamp)**: Card4
- **River (timestamp)**: Card5
- **Player Holes (if visible)**: Cards with timestamps
- **Confidence**: Your assessment
"""

try:
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content([file, prompt])

    print("[OK] Analysis complete!")
    print("\n" + "=" * 60)
    print("[*] ANALYSIS RESULTS")
    print("=" * 60)
    print(response.text)
    print("=" * 60)

except Exception as e:
    print(f"[ERROR] Analysis failed: {e}")
    import traceback
    traceback.print_exc()
