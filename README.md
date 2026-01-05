# HF Search - Hugging Face Hub File Finder

A powerful CLI tool to search for files on Hugging Face Hub with fuzzy name matching and file size filtering, featuring beautiful progress bars and live updates.

## Features

- 🔍 **Fuzzy Search** - Match partial names in model names and filenames
- 📏 **Size Filtering** - Filter files by minimum and maximum size in GB
- 📄 **File Type Filtering** - Filter by file extension (e.g., `.gguf`, `.safetensors`)
- 📊 **Live Progress** - Real-time progress bars showing what's being scanned
- ✨ **Instant Feedback** - See results as they're found during the scan
- 🎨 **Beautiful Output** - Color-coded, formatted results with panels and tables
- 🔗 **Direct URLs** - Get download links for each matched file

## Installation

```bash
# Install dependencies using uv (recommended)
uv sync

# Or using pip
pip install -r requirements.txt
```

## Usage

### Basic Search

```bash
# Search for any Qwen GGUF files
python main.py "qwen" --ext gguf

# Search for Mistral models
python main.py "mistral" --ext gguf
```

### Size-Filtered Search

```bash
# Find 24B model Q4 GGUF files between 15-19GB
python main.py "24B" --ext gguf --min 15 --max 19

# Find large 70B models over 50GB
python main.py "70B" --min 50
```

### Advanced Options

```bash
# Search up to 100 models and sort by size
python main.py "llama" --ext gguf --limit 100 --sort-size

# Find specific quantization
python main.py "Q4_K_M" --ext gguf --min 10 --max 20
```

## Command Line Options

```
positional arguments:
  search                Search term (fuzzy match on model and file names)

options:
  --min                 Minimum file size in GB
  --max                 Maximum file size in GB
  --ext, --extension    File extension filter (e.g., 'gguf', 'safetensors')
  --limit               Maximum number of models to check (default: 50)
  --sort-size           Sort results by file size instead of downloads
```

## What You'll See

The tool provides rich visual feedback:

1. **Search Criteria Panel** - Shows your search parameters
2. **Initial Fetch Status** - Spinner while fetching model list
3. **Progress Bar** - Live progress showing:
   - Which model is currently being scanned
   - Progress percentage and bar
   - Time elapsed
4. **Live Results** - Files appear as they're found with sparkle ✨ emoji
5. **Summary Panel** - Final statistics:
   - Models checked
   - Files scanned
   - Matches found
6. **Detailed Results** - Each match shown in a formatted panel with:
   - Repository name
   - Full file path
   - File size
   - Download count
   - Direct download URL

## Examples

### Example 1: Finding Specific Model Size

```bash
python main.py "qwen2.5 24B Q4" --ext gguf --min 15 --max 19
```

This will search for Qwen 2.5 24B models with Q4 quantization in GGUF format between 15-19GB.

### Example 2: Exploring All Versions

```bash
python main.py "llama-3" --ext gguf --limit 100
```

This will scan up to 100 models matching "llama-3" and show all GGUF files.

### Example 3: Large Models Only

```bash
python main.py "70B" --ext gguf --min 40 --sort-size
```

This will find 70B models in GGUF format over 40GB, sorted by size.

## Tips

- Use specific search terms to narrow results faster
- The `--limit` option controls how many models to scan (more = longer search)
- Results are sorted by download count by default (most popular first)
- Use `--sort-size` to sort by file size instead
- Press `Ctrl+C` to interrupt the search at any time

## Requirements

- Python 3.13+
- Dependencies:
  - `huggingface-hub` - API access to HF Hub
  - `rich` - Beautiful terminal formatting
  - `requests` - HTTP requests

## License

This tool is provided as-is for searching Hugging Face Hub.
