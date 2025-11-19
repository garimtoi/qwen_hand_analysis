"""
Gemini 2.5 Flash Poker Video Analysis Test Script

This script tests Gemini's capability to analyze poker game videos
and extract card information with timestamps.

Requirements:
    pip install google-generativeai python-dotenv

Usage:
    python scripts/test_gemini_poker.py path/to/poker_video.mp4
"""

import os
import sys
import time
from pathlib import Path
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

def test_gemini_video_analysis(video_path: str):
    """
    Test Gemini API's video understanding capability for poker analysis.

    Args:
        video_path: Path to poker game video file (MP4, AVI, MOV)
    """
    # Validate video file
    video_file = Path(video_path)
    if not video_file.exists():
        print(f"[ERROR] Video file not found: {video_path}")
        sys.exit(1)

    # Get API key
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] GEMINI_API_KEY not found in environment variables")
        print("        Please set it in .env file or export GEMINI_API_KEY=your_key")
        sys.exit(1)

    print("[*] Poker Video Analysis Test")
    print("=" * 60)
    print(f"Video: {video_file.name}")
    print(f"Size: {video_file.stat().st_size / (1024*1024):.2f} MB")
    print("=" * 60)

    # Initialize Gemini client
    genai.configure(api_key=api_key)

    # Upload video
    print("\n[+] Uploading video to Gemini...")
    start_upload = time.time()

    try:
        uploaded_file = genai.upload_file(path=str(video_file))
        upload_time = time.time() - start_upload
        print(f"[OK] Upload complete ({upload_time:.2f}s)")
        print(f"     File URI: {uploaded_file.uri}")
    except Exception as e:
        print(f"[ERROR] Upload failed: {e}")
        sys.exit(1)

    # Craft poker-specific prompt
    prompt = """Analyze this poker game video and provide detailed information:

1. **Playing Cards Detection**:
   - Identify ALL visible playing cards (community cards and player hole cards)
   - For each card, specify: suit (♠ ♥ ♦ ♣) and rank (A, K, Q, J, 10-2)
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

    # Analyze video
    print("\n[+] Analyzing video with Gemini 2.5 Flash...")
    start_analysis = time.time()

    try:
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content([uploaded_file, prompt])
        analysis_time = time.time() - start_analysis

        print(f"[OK] Analysis complete ({analysis_time:.2f}s)")
        print("\n" + "=" * 60)
        print("[*] ANALYSIS RESULTS")
        print("=" * 60)
        print(response.text)
        print("=" * 60)

        # Calculate cost estimate
        # Approximate: 258 tokens/second video
        video_duration_seconds = 300  # Assume 5 minutes for demo
        estimated_tokens = video_duration_seconds * 258
        cost_per_million = 0.10
        estimated_cost = (estimated_tokens / 1_000_000) * cost_per_million

        print(f"\n[*] Cost Estimate:")
        print(f"    Tokens: ~{estimated_tokens:,}")
        print(f"    Cost: ~${estimated_cost:.4f}")

        print(f"\n[*] Performance:")
        print(f"    Upload: {upload_time:.2f}s")
        print(f"    Analysis: {analysis_time:.2f}s")
        print(f"    Total: {upload_time + analysis_time:.2f}s")

    except Exception as e:
        print(f"[ERROR] Analysis failed: {e}")
        sys.exit(1)

    # Cleanup (optional)
    print("\n[+] Cleaning up...")
    try:
        genai.delete_file(name=uploaded_file.name)
        print("[OK] Uploaded file deleted from Gemini servers")
    except:
        print("[WARNING] Could not delete file (may auto-delete after 48 hours)")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/test_gemini_poker.py path/to/poker_video.mp4")
        print("\nExample:")
        print("  python scripts/test_gemini_poker.py samples/poker_game_01.mp4")
        sys.exit(1)

    video_path = sys.argv[1]
    test_gemini_video_analysis(video_path)
