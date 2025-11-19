"""
이미 업로드된 Gemini 파일 URI로 직접 분석하는 스크립트
"""

import os
import time
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

# Configure
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# 이미 업로드된 파일 URI
file_uri = "https://generativelanguage.googleapis.com/v1beta/files/166weqrfitb8"

print("[*] Starting analysis of uploaded video...")
print(f"[*] File URI: {file_uri}")

# Prompt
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

# Analyze
print("\n[+] Analyzing with Gemini 2.5 Flash...")
start_time = time.time()

try:
    model = genai.GenerativeModel("gemini-2.5-flash")

    # Get file reference
    uploaded_file = genai.get_file(name="files/166weqrfitb8")

    response = model.generate_content([uploaded_file, prompt])

    analysis_time = time.time() - start_time

    print(f"[OK] Analysis complete ({analysis_time:.2f}s)")
    print("\n" + "=" * 60)
    print("[*] ANALYSIS RESULTS")
    print("=" * 60)
    print(response.text)
    print("=" * 60)

    # Cost estimate
    estimated_tokens = 300 * 258  # Assume 300 seconds video
    estimated_cost = (estimated_tokens / 1_000_000) * 0.10

    print(f"\n[*] Cost Estimate: ~${estimated_cost:.4f}")
    print(f"[*] Analysis Time: {analysis_time:.2f}s")

except Exception as e:
    print(f"[ERROR] Analysis failed: {e}")
    import traceback
    traceback.print_exc()
