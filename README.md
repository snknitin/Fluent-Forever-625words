# Fluent Forever 625 Words - Async Batch Translation

Automatically translate the Fluent Forever 625 vocabulary words into Japanese, Mandarin Chinese, Russian, and Esperanto using Claude API with async batch processing.

## Features

- ✅ **Async Processing**: Translate multiple batches concurrently for faster completion
- ✅ **Progress Tracking**: Automatic save/resume if interrupted
- ✅ **Error Handling**: Automatic retries with exponential backoff
- ✅ **Rate Limiting**: Respects API rate limits with configurable concurrency
- ✅ **Structured Output**: Clean CSV format ready for Notion import
- ✅ **Cost Efficient**: Batch processing reduces API calls

## Requirements

```bash
pip install aiohttp
```

Python 3.7+ required for async/await support.

## Setup

### 1. Get Your API Key

Sign up for Anthropic Claude API access at: https://console.anthropic.com/

### 2. Configure the Script

**Option A: Set Environment Variable (Recommended)**
```bash
export ANTHROPIC_API_KEY='your-api-key-here'
```

**Option B: Edit the Script**
Open `batch_translate.py` and update:
```python
API_KEY = "your-api-key-here"  # Replace with your actual key
```

### 3. Prepare Input File

Ensure `fluent_forever_625_words.csv` is in the same directory with this format:
```csv
English Word,Category
dog,Animal
cat,Animal
...
```

## Usage

### Basic Usage

```bash
python batch_translate.py
```

### Configuration Options

Edit the `Config` class in `batch_translate.py`:

```python
class Config:
    # Batch Configuration
    BATCH_SIZE = 20                  # Words per API call (10-30 recommended)
    MAX_CONCURRENT_REQUESTS = 5      # Parallel requests (3-10 recommended)
    
    # File Paths
    INPUT_CSV = "fluent_forever_625_words.csv"
    OUTPUT_CSV = "fluent_forever_625_words_translated.csv"
    
    # API Configuration
    MODEL = "claude-sonnet-4-20250514"  # Claude model to use
    MAX_TOKENS = 4000                    # Max tokens per response
    TEMPERATURE = 0.3                    # 0.0-1.0 (lower = more consistent)
```

### Resuming After Interruption

If the script is interrupted (Ctrl+C, network error, etc.), simply run it again:

```bash
python batch_translate.py
```

Progress is automatically saved to `translation_progress.json` and the script will resume from where it left off.

## Output Format

The script generates `fluent_forever_625_words_translated.csv` with these columns:

| Column | Description |
|--------|-------------|
| English Word | Original English vocabulary |
| Category | Word category (Animal, Verbs, etc.) |
| Japanese Translation | Japanese word |
| Japanese Pronunciation | Romaji pronunciation |
| Japanese Writing | Japanese script (Hiragana/Katakana/Kanji) |
| Mandarin Translation | Simplified Chinese characters |
| Mandarin Pronunciation | Pinyin with tone marks |
| Mandarin Writing | Simplified Chinese |
| Russian Translation | Russian word (Cyrillic) |
| Russian Pronunciation | Latin transliteration |
| Russian Writing | Cyrillic script |
| Esperanto Translation | Esperanto word |
| Esperanto Pronunciation | Esperanto spelling |
| Esperanto Writing | Standard orthography |

## Cost Estimation

Using Claude Sonnet 4:
- **Input**: ~300 tokens per batch (20 words)
- **Output**: ~2000 tokens per batch
- **Total batches**: ~31 batches for 611 words

**Estimated cost**: $1.50 - $3.00 USD (varies by pricing tier)

To reduce costs:
- Increase `BATCH_SIZE` to 30-40 (fewer API calls)
- Use Claude Haiku instead of Sonnet (cheaper, slightly lower quality)

## Example Output

```csv
English Word,Category,Japanese Translation,Japanese Pronunciation,Japanese Writing,...
dog,Animal,犬,inu,いぬ (犬),...
cat,Animal,猫,neko,ねこ (猫),...
eat,Verbs,食べる,taberu,たべる (食べる),...
```

## Troubleshooting

### API Key Error
```
❌ Error: Please set your Anthropic API key
```
**Solution**: Set your API key using environment variable or edit the Config class.

### Rate Limit Error
```
⚠ [Batch X] Rate limited. Waiting Xs...
```
**Solution**: Script automatically waits and retries. Reduce `MAX_CONCURRENT_REQUESTS` if this happens frequently.

### JSON Parse Error
```
✗ [Batch X] JSON parse error
```
**Solution**: Script automatically retries. If persistent, reduce `BATCH_SIZE` or check API status.

### File Not Found
```
❌ Error: Input file 'fluent_forever_625_words.csv' not found
```
**Solution**: Ensure the CSV file is in the same directory as the script.

## Advanced Usage

### Custom Batch Processing

```python
# Translate only specific categories
words = load_input_csv(Config.INPUT_CSV)
filtered_words = [w for w in words if w['category'] in ['Animal', 'Food']]
translations = await translate_all_batches(filtered_words, {})
```

### Different Model

```python
# Use faster/cheaper Haiku model
Config.MODEL = "claude-haiku-4-20250514"
```

### Process Specific Range

```python
# Translate only words 100-200
words = load_input_csv(Config.INPUT_CSV)[100:200]
```

## Script Architecture

```
batch_translate.py
├── Config                    # Configuration settings
├── load_input_csv()         # Read CSV file
├── create_batches()         # Split words into batches
├── translate_batch()        # Async translation with semaphore
├── call_anthropic_api()     # API call with retries
├── save_progress()          # Save intermediate results
└── write_output_csv()       # Write final CSV
```

## Performance

**Typical Performance** (with default settings):
- **Speed**: ~50-100 words per minute
- **Duration**: ~6-12 minutes for 611 words
- **Concurrency**: 5 parallel requests
- **Success Rate**: >99% with automatic retries

## Best Practices

1. **Start Small**: Test with BATCH_SIZE=10 and MAX_CONCURRENT_REQUESTS=3
2. **Monitor Progress**: Watch console output for errors
3. **Check Quality**: Review first few translations before processing all
4. **Save Credentials**: Use environment variables, never commit API keys
5. **Backup Data**: Keep a copy of the input CSV

## Importing to Notion

1. Open your Notion workspace
2. Create a new database or open existing one
3. Click "..." → "Import" → "CSV"
4. Select `fluent_forever_625_words_translated.csv`
5. Map columns to appropriate property types
6. Enjoy your multilingual vocabulary database!

## License

This script is provided as-is for educational and personal use.

## Support

For issues or questions:
1. Check the Troubleshooting section
2. Review Anthropic API documentation: https://docs.anthropic.com
3. Ensure you have the latest version of the script

---

**Happy Language Learning! 🌍📚**
