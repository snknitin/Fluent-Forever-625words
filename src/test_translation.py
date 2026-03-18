"""
Simple test script to verify translation setup
Tests translation of 5 sample words before running full batch
"""

import asyncio
import json
import aiohttp
from aiohttp import ClientSession


# Configuration
API_KEY = "your-api-key-here"  # Replace with your API key
API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-4-20250514"


# Test data
TEST_WORDS = [
    {"english": "dog", "category": "Animal"},
    {"english": "cat", "category": "Animal"},
    {"english": "beautiful", "category": "Adjectives"},
    {"english": "eat", "category": "Verbs"},
    {"english": "red", "category": "Color"}
]


SYSTEM_PROMPT = """You are a professional multilingual translator. Translate vocabulary words into Japanese, Mandarin Chinese, Russian, and Esperanto.

Return ONLY valid JSON with no additional text or markdown formatting."""


def create_prompt(words):
    """Create translation request prompt"""
    return f"""Translate these words. Return ONLY valid JSON (no markdown):

{{
  "translations": [
    {{
      "english": "word",
      "category": "Category",
      "japanese": {{"translation": "...", "pronunciation": "...", "writing": "..."}},
      "mandarin": {{"translation": "...", "pronunciation": "...", "writing": "..."}},
      "russian": {{"translation": "...", "pronunciation": "...", "writing": "..."}},
      "esperanto": {{"translation": "...", "pronunciation": "...", "writing": "..."}}
    }}
  ]
}}

Words to translate:
{json.dumps({"words": words}, indent=2)}"""


async def test_translation():
    """Test translation API"""
    
    print("🧪 Testing Translation API\n")
    print(f"Model: {MODEL}")
    print(f"Test words: {len(TEST_WORDS)}\n")
    
    headers = {
        "Content-Type": "application/json",
        "x-api-key": API_KEY,
        "anthropic-version": "2023-06-01"
    }
    
    payload = {
        "model": MODEL,
        "max_tokens": 4000,
        "temperature": 0.3,
        "system": SYSTEM_PROMPT,
        "messages": [
            {
                "role": "user",
                "content": create_prompt(TEST_WORDS)
            }
        ]
    }
    
    try:
        async with aiohttp.ClientSession() as session:
            print("→ Sending API request...")
            
            async with session.post(
                API_URL,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    
                    # Extract text
                    content = result.get("content", [])
                    if content:
                        text = content[0].get("text", "")
                        
                        # Clean markdown if present
                        text = text.strip()
                        if text.startswith("```json"):
                            text = text[7:]
                        if text.startswith("```"):
                            text = text[3:]
                        if text.endswith("```"):
                            text = text[:-3]
                        text = text.strip()
                        
                        # Parse JSON
                        translations = json.loads(text)
                        
                        print("✅ API request successful!\n")
                        print("=" * 70)
                        print("Sample Translations:")
                        print("=" * 70)
                        
                        for t in translations.get("translations", [])[:3]:
                            print(f"\n📝 {t['english'].upper()} ({t['category']})")
                            print(f"   🇯🇵 Japanese:  {t['japanese']['translation']} ({t['japanese']['pronunciation']})")
                            print(f"   🇨🇳 Mandarin:  {t['mandarin']['translation']} ({t['mandarin']['pronunciation']})")
                            print(f"   🇷🇺 Russian:   {t['russian']['translation']} ({t['russian']['pronunciation']})")
                            print(f"   🌍 Esperanto: {t['esperanto']['translation']}")
                        
                        print("\n" + "=" * 70)
                        print("✅ Test completed successfully!")
                        print("   You can now run the full batch_translate.py script")
                        print("=" * 70 + "\n")
                        
                        return True
                
                else:
                    error_text = await response.text()
                    print(f"❌ API Error {response.status}:")
                    print(f"   {error_text}\n")
                    return False
    
    except json.JSONDecodeError as e:
        print(f"❌ JSON Parse Error: {e}")
        print("   The API response was not valid JSON\n")
        return False
    
    except Exception as e:
        print(f"❌ Error: {e}\n")
        return False


async def main():
    """Main test function"""
    
    print("\n" + "=" * 70)
    print("  Translation API Test")
    print("=" * 70 + "\n")
    
    # Check API key
    if API_KEY == "your-api-key-here":
        print("❌ Error: Please set your Anthropic API key")
        print("   Edit test_translation.py and set API_KEY\n")
        return
    
    # Run test
    success = await test_translation()
    
    if not success:
        print("\n💡 Troubleshooting:")
        print("   1. Verify your API key is correct")
        print("   2. Check your API account has credits")
        print("   3. Ensure you have internet connection")
        print("   4. Visit: https://console.anthropic.com/\n")


if __name__ == "__main__":
    import os
    
    # Allow API key from environment
    if os.getenv("ANTHROPIC_API_KEY"):
        API_KEY = os.getenv("ANTHROPIC_API_KEY")
    
    asyncio.run(main())
