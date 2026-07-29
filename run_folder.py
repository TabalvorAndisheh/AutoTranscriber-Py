#!/usr/bin/env python3
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Avoid running main() on import; import classes directly
try:
    from main import AutoTranscriber
except Exception as e:
    print(f"Failed to import AutoTranscriber: {e}")
    sys.exit(1)

PROJECT_ROOT = Path(__file__).parent
TARGET_FOLDER = Path(r"F:\test")

if not TARGET_FOLDER.exists() or not TARGET_FOLDER.is_dir():
    print(f"Target folder not found: {TARGET_FOLDER}")
    sys.exit(1)

# Collect files (non-recursive)
files = [str(p) for p in TARGET_FOLDER.iterdir() if p.is_file()]
if not files:
    print(f"No files found in {TARGET_FOLDER}")
    sys.exit(0)

print(f"Processing {len(files)} file(s) from {TARGET_FOLDER}")

try:
    app = AutoTranscriber()
    app.process_batch(files)
    print("Done processing folder.")
except Exception as e:
    print(f"Error during processing: {e}")
    sys.exit(1)
