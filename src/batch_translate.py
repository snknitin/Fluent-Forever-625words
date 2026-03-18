"""
Async Batch Translation Script for Fluent Forever 625 Words
Translates English vocabulary into Japanese, Mandarin, Russian, and Esperanto using LLM API
"""

import asyncio
import json
import csv
from pathlib import Path
from typing import List, Dict, Any
import aiohttp
from aiohttp import ClientSession
import sys


# Configuration
class Config:
    """Configuration for the translation script"""
    
    # API Configuration
    API_URL = "https://api.anthropic.com/v1/messages"
    API_KEY = "your-api-key-here"  # Replace with your API key or use environment variable
    MODEL = "claude-sonnet-4-20250514"
    
    # Batch Configuration
    BATCH_SIZE = 20  # Number of words to translate per API call
    MAX_CONCURRENT_REQUESTS = 5  # Maximum parallel API requests
    
    # File Paths
    INPUT_CSV = "fluent_forever_625_words.csv"
    OUTPUT_CSV = "fluent_forever_625_words_translated.csv"
    PROGRESS_FILE = "translation_progress.json"
    
    # Retry Configuration
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds
    
    # Request Configuration
    MAX_TOKENS = 4000
    TEMPERATURE = 0.3  # Lower temperature for more consistent translations


# System Prompt
SYSTEM_PROMPT = """You are a professional multilingual translator specializing in language learning materials. Your task is to provide accurate translations for vocabulary learning.

Translation Guidelines:

Japanese:
- Translation: Most common/useful translation
- Pronunciation: Romaji (Hepburn romanization)
- Writing: Appropriate Japanese script (Hiragana, Katakana, or Kanji with furigana)

Mandarin Chinese:
- Translation: Simplified Chinese characters
- Pronunciation: Pinyin with tone marks
- Writing: Simplified Chinese characters

Russian:
- Translation: Russian word in Cyrillic
- Pronunciation: Latin transliteration
- Writing: Cyrillic script

Esperanto:
- Translation: Standard Esperanto word
- Pronunciation: Esperanto spelling (phonetic)
- Writing: Standard Esperanto orthography

Return ONLY valid JSON with no additional text, explanations, or markdown formatting."""


def create_user_prompt(words: List[Dict[str, str]]) -> str:
    """Create user prompt for a batch of words"""
    
    input_data = {"words": words}
    
    prompt = f"""Translate the following English words into Japanese, Mandarin Chinese, Russian, and Esperanto. 

Return ONLY valid JSON in this exact format (no markdown, no explanations):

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

Input words:
{json.dumps(input_data, indent=2)}"""
    
    return prompt


async def call_anthropic_api(
    session: ClientSession,
    words: List[Dict[str, str]],
    batch_num: int
) -> Dict[str, Any]:
    """Make async API call to Anthropic Claude"""
    
    headers = {
        "Content-Type": "application/json",
        "x-api-key": Config.API_KEY,
        "anthropic-version": "2023-06-01"
    }
    
    payload = {
        "model": Config.MODEL,
        "max_tokens": Config.MAX_TOKENS,
        "temperature": Config.TEMPERATURE,
        "system": SYSTEM_PROMPT,
        "messages": [
            {
                "role": "user",
                "content": create_user_prompt(words)
            }
        ]
    }
    
    for attempt in range(Config.MAX_RETRIES):
        try:
            print(f"  [Batch {batch_num}] Attempt {attempt + 1}/{Config.MAX_RETRIES}")
            
            async with session.post(
                Config.API_URL,
                headers=headers,
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120)
            ) as response:
                
                if response.status == 200:
                    result = await response.json()
                    
                    # Extract text content
                    content = result.get("content", [])
                    if content and len(content) > 0:
                        text = content[0].get("text", "")
                        
                        # Clean up response - remove markdown code blocks if present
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
                        print(f"  ✓ [Batch {batch_num}] Success: {len(words)} words translated")
                        return translations
                    else:
                        raise ValueError("Empty response from API")
                
                elif response.status == 429:
                    # Rate limited
                    retry_after = int(response.headers.get("retry-after", Config.RETRY_DELAY))
                    print(f"  ⚠ [Batch {batch_num}] Rate limited. Waiting {retry_after}s...")
                    await asyncio.sleep(retry_after)
                    continue
                
                else:
                    error_text = await response.text()
                    raise Exception(f"API error {response.status}: {error_text}")
        
        except json.JSONDecodeError as e:
            print(f"  ✗ [Batch {batch_num}] JSON parse error: {e}")
            if attempt < Config.MAX_RETRIES - 1:
                await asyncio.sleep(Config.RETRY_DELAY * (attempt + 1))
                continue
            raise
        
        except Exception as e:
            print(f"  ✗ [Batch {batch_num}] Error: {e}")
            if attempt < Config.MAX_RETRIES - 1:
                await asyncio.sleep(Config.RETRY_DELAY * (attempt + 1))
                continue
            raise
    
    raise Exception(f"Failed after {Config.MAX_RETRIES} attempts")


def load_input_csv(filepath: str) -> List[Dict[str, str]]:
    """Load words from input CSV"""
    
    words = []
    with open(filepath, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            words.append({
                "english": row["English Word"],
                "category": row["Category"]
            })
    
    print(f"✓ Loaded {len(words)} words from {filepath}")
    return words


def load_progress() -> Dict[str, Any]:
    """Load translation progress from file"""
    
    if Path(Config.PROGRESS_FILE).exists():
        with open(Config.PROGRESS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    return {"completed_batches": [], "translations": []}


def save_progress(progress: Dict[str, Any]):
    """Save translation progress to file"""
    
    with open(Config.PROGRESS_FILE, 'w', encoding='utf-8') as f:
        json.dump(progress, f, indent=2, ensure_ascii=False)


def create_batches(words: List[Dict[str, str]], batch_size: int) -> List[List[Dict[str, str]]]:
    """Split words into batches"""
    
    batches = []
    for i in range(0, len(words), batch_size):
        batches.append(words[i:i + batch_size])
    
    return batches


async def translate_batch(
    session: ClientSession,
    batch: List[Dict[str, str]],
    batch_num: int,
    semaphore: asyncio.Semaphore
) -> Dict[str, Any]:
    """Translate a single batch with concurrency control"""
    
    async with semaphore:
        return await call_anthropic_api(session, batch, batch_num)


async def translate_all_batches(
    words: List[Dict[str, str]],
    progress: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """Translate all words in batches with async processing"""
    
    batches = create_batches(words, Config.BATCH_SIZE)
    completed_batch_nums = set(progress.get("completed_batches", []))
    
    print(f"\n📊 Translation Plan:")
    print(f"  Total words: {len(words)}")
    print(f"  Batch size: {Config.BATCH_SIZE}")
    print(f"  Total batches: {len(batches)}")
    print(f"  Already completed: {len(completed_batch_nums)}")
    print(f"  Remaining: {len(batches) - len(completed_batch_nums)}")
    print(f"  Max concurrent requests: {Config.MAX_CONCURRENT_REQUESTS}\n")
    
    # Create semaphore for concurrency control
    semaphore = asyncio.Semaphore(Config.MAX_CONCURRENT_REQUESTS)
    
    all_translations = progress.get("translations", [])
    
    async with aiohttp.ClientSession() as session:
        tasks = []
        
        for batch_num, batch in enumerate(batches, 1):
            if batch_num in completed_batch_nums:
                print(f"⊙ [Batch {batch_num}/{len(batches)}] Already completed, skipping")
                continue
            
            print(f"→ [Batch {batch_num}/{len(batches)}] Queuing {len(batch)} words...")
            task = translate_batch(session, batch, batch_num, semaphore)
            tasks.append((batch_num, task))
        
        # Process all tasks
        for batch_num, task in tasks:
            try:
                result = await task
                
                # Add to translations
                batch_translations = result.get("translations", [])
                all_translations.extend(batch_translations)
                
                # Update progress
                completed_batch_nums.add(batch_num)
                progress["completed_batches"] = sorted(list(completed_batch_nums))
                progress["translations"] = all_translations
                save_progress(progress)
                
                print(f"  💾 [Batch {batch_num}] Progress saved ({len(all_translations)} total)\n")
            
            except Exception as e:
                print(f"  ✗✗ [Batch {batch_num}] FAILED: {e}\n")
                print(f"     Progress saved. You can resume by running the script again.\n")
                # Don't raise - continue with other batches
    
    return all_translations


def write_output_csv(translations: List[Dict[str, Any]], output_path: str):
    """Write translations to output CSV"""
    
    fieldnames = [
        'English Word',
        'Category',
        'Japanese Translation',
        'Japanese Pronunciation',
        'Japanese Writing',
        'Mandarin Translation',
        'Mandarin Pronunciation',
        'Mandarin Writing',
        'Russian Translation',
        'Russian Pronunciation',
        'Russian Writing',
        'Esperanto Translation',
        'Esperanto Pronunciation',
        'Esperanto Writing'
    ]
    
    with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        
        for t in translations:
            row = {
                'English Word': t.get('english', ''),
                'Category': t.get('category', ''),
                'Japanese Translation': t.get('japanese', {}).get('translation', ''),
                'Japanese Pronunciation': t.get('japanese', {}).get('pronunciation', ''),
                'Japanese Writing': t.get('japanese', {}).get('writing', ''),
                'Mandarin Translation': t.get('mandarin', {}).get('translation', ''),
                'Mandarin Pronunciation': t.get('mandarin', {}).get('pronunciation', ''),
                'Mandarin Writing': t.get('mandarin', {}).get('writing', ''),
                'Russian Translation': t.get('russian', {}).get('translation', ''),
                'Russian Pronunciation': t.get('russian', {}).get('pronunciation', ''),
                'Russian Writing': t.get('russian', {}).get('writing', ''),
                'Esperanto Translation': t.get('esperanto', {}).get('translation', ''),
                'Esperanto Pronunciation': t.get('esperanto', {}).get('pronunciation', ''),
                'Esperanto Writing': t.get('esperanto', {}).get('writing', '')
            }
            writer.writerow(row)
    
    print(f"✓ Output written to {output_path}")


async def main():
    """Main execution function"""
    
    print("=" * 70)
    print("  Fluent Forever 625 Words - Async Batch Translation")
    print("=" * 70)
    
    # Validate API key
    if Config.API_KEY == "your-api-key-here":
        print("\n❌ Error: Please set your Anthropic API key in the Config class")
        print("   You can also set it as an environment variable: ANTHROPIC_API_KEY\n")
        sys.exit(1)
    
    # Load input
    try:
        words = load_input_csv(Config.INPUT_CSV)
    except FileNotFoundError:
        print(f"\n❌ Error: Input file '{Config.INPUT_CSV}' not found")
        print("   Please ensure the CSV file is in the same directory.\n")
        sys.exit(1)
    
    # Load progress
    progress = load_progress()
    
    if progress.get("translations"):
        print(f"✓ Resuming from progress: {len(progress['translations'])} words already translated")
    
    # Translate
    print("\n🚀 Starting translation...\n")
    
    try:
        translations = await translate_all_batches(words, progress)
        
        # Write output
        print(f"\n✅ Translation complete!")
        print(f"   Total words translated: {len(translations)}")
        
        write_output_csv(translations, Config.OUTPUT_CSV)
        
        # Clean up progress file
        if Path(Config.PROGRESS_FILE).exists():
            Path(Config.PROGRESS_FILE).unlink()
            print(f"✓ Progress file removed")
        
        print("\n" + "=" * 70)
        print("  Translation completed successfully!")
        print("=" * 70 + "\n")
    
    except KeyboardInterrupt:
        print("\n\n⚠ Translation interrupted by user")
        print("   Progress has been saved. Run the script again to resume.\n")
        sys.exit(0)
    
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        print("   Progress has been saved. Run the script again to resume.\n")
        sys.exit(1)


if __name__ == "__main__":
    # Allow API key from environment variable
    import os
    if os.getenv("ANTHROPIC_API_KEY"):
        Config.API_KEY = os.getenv("ANTHROPIC_API_KEY")
    
    # Run async main
    asyncio.run(main())
