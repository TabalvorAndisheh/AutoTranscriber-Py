#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AutoTranscriber - تبدیل فایل‌های صوتی و تصویری به SRT
A simple Python script to convert audio/video/image files to SRT subtitles using Google Gemini API
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime
import time
import google.genai as genai
from dotenv import load_dotenv

# Try to import GUI libraries
try:
    from tkinter import Tk, messagebox
    import tkinter.filedialog as filedialog
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    filedialog = None
    messagebox = None

# Try to import optional audio processing libraries
try:
    try:
        from moviepy.editor import VideoFileClip, ImageClip
    except ImportError:
        from moviepy.video.io.VideoFileClip import VideoFileClip
        from moviepy.video.VideoClip import ImageClip
    MOVIEPY_AVAILABLE = True
except ImportError:
    MOVIEPY_AVAILABLE = False

try:
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


class Logger:
    """Handle logging with timestamps"""
    def __init__(self, log_file=None):
        self.log_file = log_file
        if log_file:
            os.makedirs(os.path.dirname(log_file) or ".", exist_ok=True)
    
    def log(self, message, level="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] [{level}] {message}"
        print(log_message)
        if self.log_file:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(log_message + "\n")
    
    def info(self, message):
        self.log(message, "INFO")
    
    def success(self, message):
        self.log(message, "SUCCESS")
    
    def error(self, message):
        self.log(message, "ERROR")
    
    def warning(self, message):
        self.log(message, "WARNING")


class AudioConverter:
    """Convert images and video files to audio"""
    
    @staticmethod
    def is_image(file_path):
        """Check if file is an image"""
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
        return Path(file_path).suffix.lower() in image_extensions
    
    @staticmethod
    def is_video(file_path):
        """Check if file is a video"""
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm', '.m4v'}
        return Path(file_path).suffix.lower() in video_extensions
    
    @staticmethod
    def is_audio(file_path):
        """Check if file is audio"""
        audio_extensions = {'.mp3', '.wav', '.ogg', '.flac', '.m4a', '.aac', '.wma'}
        return Path(file_path).suffix.lower() in audio_extensions
    
    @staticmethod
    def convert_image_to_audio(image_path, output_path, logger):
        """Convert image to audio using MoviePy"""
        try:
            if not PIL_AVAILABLE or not MOVIEPY_AVAILABLE:
                logger.warning("PIL or MoviePy not available for image to audio conversion")
                return None
            
            logger.info(f"Converting image to audio: {image_path}")
            
            # Create a simple audio file from image
            # This creates a silent audio file - images don't have audio content
            # In a real scenario, you might want to use text-to-speech on image metadata
            
            image = Image.open(image_path)
            duration = 5  # Default 5 seconds of silence
            
            clip = ImageClip(image_path).set_duration(duration)
            audio = clip.audio
            
            if audio is None:
                logger.warning(f"Image has no audio track, creating silent audio")
                # Create silent audio
                silent_audio = AudioSegment.silent(duration=duration*1000)
                silent_audio.export(output_path, format="wav")
            else:
                clip.audio.write_audiofile(output_path)
            
            logger.success(f"Image converted to audio: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to convert image to audio: {str(e)}")
            return None
    
    @staticmethod
    def extract_audio_from_video(video_path, output_path, logger):
        """Extract audio from video file"""
        try:
            if not MOVIEPY_AVAILABLE:
                logger.warning("MoviePy not available for video to audio extraction")
                return None
            
            logger.info(f"Extracting audio from video: {video_path}")
            
            video = VideoFileClip(video_path)
            if video.audio is None:
                logger.error("Video has no audio track")
                video.close()
                return None
            
            video.audio.write_audiofile(output_path)
            video.close()
            
            logger.success(f"Audio extracted: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Failed to extract audio from video: {str(e)}")
            return None
    
    @staticmethod
    def _create_temp_audio_path(temp_dir, source_path=None, suffix=".wav"):
        temp_dir_path = Path(temp_dir)
        if source_path:
            base_name = Path(source_path).stem
            return str(temp_dir_path / f"{base_name}{suffix}")
        return os.path.join(temp_dir, f"temp_audio_{datetime.now().timestamp()}{suffix}")
    
    @staticmethod
    def process_file(file_path, temp_dir, logger):
        """
        Process file and return path to audio file
        Returns the audio file path or None if failed
        """
        file_path = str(file_path)

        # If already an audio file, return as-is
        if AudioConverter.is_audio(file_path):
            logger.info(f"File is already audio: {Path(file_path).name}")
            return file_path

        suffix = Path(file_path).suffix.lower()
        default_suffix = ".wav"
        if AudioConverter.is_video(file_path):
            default_suffix = ".mp3"

        temp_audio_path = AudioConverter._create_temp_audio_path(temp_dir, source_path=file_path, suffix=default_suffix)

        # If file has no extension, attempt content-based detection

        # If file has no extension, attempt content-based detection
        if not suffix:
            logger.info("No file extension; attempting to detect file type by content")
            # Try audio detection via pydub
            if PYDUB_AVAILABLE:
                try:
                    audio = AudioSegment.from_file(file_path)
                    audio.export(temp_audio_path, format="wav")
                    logger.success("Detected audio file (no extension)")
                    return temp_audio_path
                except Exception:
                    pass

            # Try image detection via PIL
            if PIL_AVAILABLE:
                try:
                    Image.open(file_path).verify()
                    return AudioConverter.convert_image_to_audio(file_path, temp_audio_path, logger)
                except Exception:
                    pass

            # Try video detection via MoviePy
            if MOVIEPY_AVAILABLE:
                try:
                    clip = VideoFileClip(file_path)
                    if clip.audio is not None:
                        temp_audio_path = AudioConverter._create_temp_audio_path(temp_dir, source_path=file_path, suffix=".mp3")
                        clip.audio.write_audiofile(temp_audio_path)
                        clip.close()
                        logger.success("Detected video file (no extension)")
                        return temp_audio_path
                    clip.close()
                except Exception:
                    pass

        # Fallback to extension-based handling
        if AudioConverter.is_video(file_path):
            temp_audio_path = AudioConverter._create_temp_audio_path(temp_dir, source_path=file_path, suffix=".mp3")
            return AudioConverter.extract_audio_from_video(file_path, temp_audio_path, logger)

        if AudioConverter.is_image(file_path):
            return AudioConverter.convert_image_to_audio(file_path, temp_audio_path, logger)

        logger.error(f"Unsupported file type: {Path(file_path).suffix}")
        return None


class ApiKeyManager:
    """Manage multiple API keys with rotation on rate limit errors"""
    
    def __init__(self, api_keys, logger):
        """
        Initialize with a list of API keys
        api_keys: list of API key strings
        """
        if not api_keys:
            raise ValueError("At least one API key is required")
        
        self.api_keys = api_keys
        self.current_index = 0
        self.logger = logger
        self.failed_keys = set()  # Track keys that have failed
    
    def get_current_key(self):
        """Get the current API key"""
        return self.api_keys[self.current_index]
    
    def get_next_key(self):
        """Switch to the next available API key"""
        available_keys = [i for i, key in enumerate(self.api_keys) if i not in self.failed_keys]
        
        if not available_keys:
            # If all keys failed, reset and start over
            self.logger.warning("All API keys exhausted. Resetting key rotation...")
            self.failed_keys.clear()
            available_keys = list(range(len(self.api_keys)))
        
        # Find the next available key starting from current position
        for i in available_keys:
            if i > self.current_index:
                self.current_index = i
                self.logger.info(f"Switched to API key #{self.current_index + 1} (of {len(self.api_keys)})")
                return self.api_keys[i]
        
        # If no keys found after current, start from beginning
        if available_keys:
            self.current_index = available_keys[0]
            self.logger.info(f"Switched to API key #{self.current_index + 1} (of {len(self.api_keys)})")
            return self.api_keys[self.current_index]
        
        raise RuntimeError("No available API keys")
    
    def mark_key_failed(self):
        """Mark current key as failed"""
        self.failed_keys.add(self.current_index)
        self.logger.warning(f"API key #{self.current_index + 1} marked as failed")
    
    def get_key_status(self):
        """Get status of API key rotation"""
        working_count = len(self.api_keys) - len(self.failed_keys)
        return f"API Key {self.current_index + 1}/{len(self.api_keys)} (working: {working_count})"


class GeminiTranscriber:
    """Handle transcription using Google Gemini API"""
    
    def __init__(self, api_key_manager, logger):
        self.api_key_manager = api_key_manager
        self.logger = logger
        self.client = genai.Client(api_key=api_key_manager.get_current_key())
    
    def transcribe_audio_to_srt(self, audio_file_path):
        """
        Transcribe audio file to SRT format using Gemini
        """
        try:
            self.logger.info(f"Starting transcription: {Path(audio_file_path).name}")
            
            # Upload file to Gemini
            self.logger.info("Uploading file to Gemini API...")
            import mimetypes
            mime_type, _ = mimetypes.guess_type(audio_file_path)
            if not mime_type:
                ext = Path(audio_file_path).suffix.lower()
                mime_map = {
                    '.mp3': 'audio/mpeg',
                    '.wav': 'audio/wav',
                    '.flac': 'audio/flac',
                    '.m4a': 'audio/mp4',
                    '.ogg': 'audio/ogg',
                    '.aac': 'audio/aac',
                    '.wma': 'audio/x-ms-wma',
                }
                mime_type = mime_map.get(ext)
            if not mime_type:
                raise ValueError(
                    f"Unknown mime type: Could not determine the mimetype for your file '{audio_file_path}'. "
                    "Please set the `mime_type` argument."
                )
            self.logger.info(f"Detected mime type: {mime_type}")
            
            # Create prompt for SRT generation
            prompt = """این صدا را با دقت و کلمه به کلمه رونویسی کن و همزمان فایل SRT تولید کن.

می خوام بالای هر عبارت زمان شروعش رو بزنی
مثل فایلهای اس ار تی
نمونه پایین ببین:
1
00:00:00,151 --> 00:00:01,831
عبارت اول فایل پیاده شده

2
00:00:02,111 --> 00:00:03,221
عبارت دوم فایل پیاده شده

همه رو اینجوری برام تایم بزن

لطفاً هم متن خام و هم فایل SRT با زمان‌بندی دقیق تولید کن.

لطفاً فقط خروجی SRT را بدون توضیحات یا فرمت مارک‌داون ارائه بده."""
            
            from google.genai import types
            max_attempts = 3
            attempt = 0
            file_response = None
            uploaded_file = None

            while attempt < max_attempts:
                attempt += 1

                # Always upload with the current API key before generating
                try:
                    with open(audio_file_path, 'rb') as audio_file:
                        uploaded_file = self.client.files.upload(file=audio_file, config={'mime_type': mime_type})
                    self.logger.success("File uploaded successfully")
                except Exception as e:
                    error_text = str(e)
                    self.logger.error(f"Failed to upload file to Gemini API: {error_text}")
                    if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text or "Quota exceeded" in error_text or "rate limit" in error_text.lower():
                        try:
                            next_key = self.api_key_manager.get_next_key()
                            self.client = genai.Client(api_key=next_key)
                            retry_delay = 5
                            self.logger.warning(f"Switched to next API key after upload failure. Retrying in {retry_delay}s...")
                            time.sleep(retry_delay)
                            attempt -= 1
                            continue
                        except RuntimeError as e:
                            self.logger.error(f"No more API keys available: {e}")
                            raise
                    raise

                self.logger.info("Sending to Gemini for transcription...")
                parts = [
                    types.Part.from_text(text=prompt),
                    types.Part.from_uri(file_uri=uploaded_file.uri, mime_type=uploaded_file.mime_type),
                ]

                try:
                    file_response = self.client.models.generate_content(
                        model='gemini-3.6-flash', # gemini-3.1-pro-preview / gemini-3.5-flash
                        contents=parts
                    )
                    break
                except Exception as e:
                    error_text = str(e)

                    # Handle 429 (Rate Limit) errors - switch to next API key
                    if "429" in error_text or "RESOURCE_EXHAUSTED" in error_text or "Quota exceeded" in error_text or "rate limit" in error_text.lower():
                        self.logger.warning(f"Rate limit detected: {error_text[:100]}")
                        try:
                            next_key = self.api_key_manager.get_next_key()
                            self.client = genai.Client(api_key=next_key)
                            retry_delay = 5
                            self.logger.warning(f"Switched to next API key. Retrying in {retry_delay}s...")
                            time.sleep(retry_delay)
                            attempt -= 1  # Don't count this as an attempt
                            continue
                        except RuntimeError as e:
                            self.logger.error(f"No more API keys available: {e}")
                            raise

                    # Handle server errors
                    if "503" in error_text or "UNAVAILABLE" in error_text or "Server disconnected" in error_text:
                        if attempt >= max_attempts:
                            raise
                        retry_delay = 10
                        self.logger.warning(
                            f"Transient server error on attempt {attempt}. Retrying in {retry_delay}s..."
                        )
                        time.sleep(retry_delay)
                        continue

                    # For other errors, re-raise immediately
                    raise

            if file_response is None:
                raise RuntimeError("Failed to receive response from Gemini API")

            # Extract text from response
            srt_content = getattr(file_response, 'text', None)
            if srt_content is None:
                srt_content = ''
                try:
                    for candidate in getattr(file_response, 'candidates', []) or []:
                        srt_content += getattr(candidate, 'content', '')
                except Exception:
                    pass
            srt_content = (srt_content or '').strip()
            
            if not srt_content:
                self.logger.error("Gemini returned empty response")
                return None
            
            self.logger.success("Transcription completed")
            return srt_content
            
        except Exception as e:
            self.logger.error(f"Transcription failed: {str(e)}")
            return None


class AutoTranscriber:
    """Main application class"""
    
    def __init__(self):
        # Determine project base path and load environment variables from .env
        self.base_dir = Path(__file__).parent
        load_dotenv(dotenv_path=self.base_dir / ".env", override=True)
        
        # Setup directories
        self.output_dir = self.base_dir / "output"
        self.output_dir.mkdir(exist_ok=True)
        
        self.temp_dir = self.base_dir / "temp"
        self.temp_dir.mkdir(exist_ok=True)
        
        self.log_dir = self.base_dir / "logs"
        self.log_dir.mkdir(exist_ok=True)
        
        # Setup logger
        log_file = self.log_dir / f"transcriber_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        self.logger = Logger(str(log_file))
        
        # Load API keys and initialize API manager / transcriber
        api_keys = self.load_api_keys()
        if not api_keys:
            self.logger.error("GEMINI_API_KEYS or GEMINI_API_KEY not found in .env file")
            raise ValueError("Please set GEMINI_API_KEYS (multiple keys separated by |) or GEMINI_API_KEY in .env file")
        
        self.api_key_manager = ApiKeyManager(api_keys, self.logger)
        self.logger.info(f"Loaded {len(api_keys)} API key(s) from .env")
        
        self.transcriber = GeminiTranscriber(self.api_key_manager, self.logger)
        self.logger.info("=" * 50)
        self.logger.info("AutoTranscriber initialized successfully")
        self.logger.info(f"Current: {self.api_key_manager.get_key_status()}")
        self.logger.info("=" * 50)
    
    def load_api_keys(self):
        """Read API keys from .env and return a list of valid keys."""
        api_keys_str = os.getenv('GEMINI_API_KEYS')
        if api_keys_str:
            api_keys = [key.strip() for key in api_keys_str.replace('\n', '|').split('|') if key.strip()]
        else:
            single_key = os.getenv('GEMINI_API_KEY')
            api_keys = [single_key.strip()] if single_key and single_key.strip() else []
        return api_keys
    
    def reload_api_keys(self):
        """Reload API keys from .env during runtime if the file has changed."""
        load_dotenv(dotenv_path=self.base_dir / ".env", override=True)
        api_keys = self.load_api_keys()
        if api_keys and api_keys != self.api_key_manager.api_keys:
            self.logger.info(f"Reloaded {len(api_keys)} API key(s) from .env")
            self.api_key_manager = ApiKeyManager(api_keys, self.logger)
            self.transcriber = GeminiTranscriber(self.api_key_manager, self.logger)
        elif not api_keys:
            self.logger.warning("No API keys found during reload; continuing with existing keys")
        return api_keys
    
    def collect_files_from_path(self, path_value):
        """Collect supported files from a path or folder path."""
        path_obj = Path(path_value)
        if path_obj.is_file():
            return [str(path_obj)]
        if path_obj.is_dir():
            supported_files = []
            for p in sorted(path_obj.iterdir()):
                if p.is_file() and (
                    AudioConverter.is_audio(p)
                    or AudioConverter.is_video(p)
                    or AudioConverter.is_image(p)
                ):
                    supported_files.append(str(p))
            if not supported_files:
                self.logger.warning(f"No supported media files found in directory: {path_obj}")
            return supported_files
        self.logger.error(f"Path not found: {path_value}")
        return []

    def select_files(self):
        """Open file dialog to select audio/video/image files"""
        files = []
        
        # Try GUI first if available
        if TKINTER_AVAILABLE:
            try:
                root = Tk()
                root.withdraw()  # Hide the main window
                
                try:
                    # Try tkfilebrowser first
                    import tkinter.filedialog as filedialog
                    file_types = [
                        ("All Supported", "*.mp3 *.wav *.ogg *.flac *.m4a *.aac *.wma *.mp4 *.avi *.mov *.mkv *.flv *.wmv *.webm *.m4v *.jpg *.jpeg *.png *.gif *.bmp *.webp"),
                        ("Audio Files", "*.mp3 *.wav *.ogg *.flac *.m4a *.aac *.wma"),
                        ("Video Files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv *.webm *.m4v"),
                        ("Image Files", "*.jpg *.jpeg *.png *.gif *.bmp *.webp"),
                        ("All Files", "*.*"),
                    ]
                    
                    files = filedialog.askopenfilenames(
                        title="Select audio, video, or image files for transcription",
                        filetypes=file_types
                    )
                except Exception as e:
                    self.logger.warning(f"GUI file dialog failed: {e}. Using console input.")
                    files = []
                finally:
                    root.destroy()
            except Exception as e:
                self.logger.warning(f"Tkinter not available: {e}")
                files = []
        
        # Fallback to console input if GUI fails
        if not files:
            self.logger.info("\n=== Console File Selection ===")
            self.logger.info("Enter file or folder paths (one per line, empty line to finish):")
            files = []
            while True:
                file_path = input("Path: ").strip()
                if not file_path:
                    break
                if os.path.exists(file_path):
                    files.extend(self.collect_files_from_path(file_path))
                else:
                    self.logger.error(f"Path not found: {file_path}")
        
        return files
    
    def save_srt_file(self, output_name, srt_content):
        """Save SRT content to file"""
        srt_file_path = self.output_dir / f"{output_name}.srt"
        
        try:
            with open(srt_file_path, "w", encoding="utf-8") as f:
                f.write(srt_content)
            
            self.logger.success(f"SRT file saved: {srt_file_path}")
            return str(srt_file_path)
        except Exception as e:
            self.logger.error(f"Failed to save SRT file: {str(e)}")
            return None
    
    def extract_raw_text_from_srt(self, srt_content):
        """
        Extract raw text from SRT content by removing numbering and timecodes.
        Returns the cleaned text.
        """
        lines = srt_content.strip().split('\n')
        raw_text_lines = []
        
        for line in lines:
            line = line.strip()
            # Skip empty lines
            if not line:
                continue
            # Skip lines that are just numbers (SRT entry numbers)
            if line.isdigit():
                continue
            # Skip lines that contain timecodes (format: HH:MM:SS,MMM --> HH:MM:SS,MMM)
            if '-->' in line:
                continue
            # Add the text line
            raw_text_lines.append(line)
        
        return '\n'.join(raw_text_lines)
    
    def save_raw_text_file(self, output_name, srt_content):
        """Save extracted raw text from SRT to a .txt file"""
        raw_text = self.extract_raw_text_from_srt(srt_content)
        txt_file_path = self.output_dir / f"{output_name}.txt"
        
        try:
            with open(txt_file_path, "w", encoding="utf-8") as f:
                f.write(raw_text)
            
            self.logger.success(f"Raw text file saved: {txt_file_path}")
            return str(txt_file_path)
        except Exception as e:
            self.logger.error(f"Failed to save raw text file: {str(e)}")
            return None
    
    def process_batch(self, file_paths):
        """Process a batch of files"""
        if not file_paths:
            self.logger.warning("No files selected")
            return
        
        self.logger.info("=" * 50)
        self.logger.info(f"Starting batch processing: {len(file_paths)} files")
        self.logger.info(f"API Keys Available: {self.api_key_manager.get_key_status()}")
        self.logger.info("=" * 50)
        
        successful = 0
        failed = 0
        failed_files = []  # Track files that failed initially
        
        # First pass: process all files
        for idx, file_path in enumerate(file_paths, 1):
            file_path = str(file_path)
            file_name = Path(file_path).stem
            
            self.logger.info(f"\n[{idx}/{len(file_paths)}] Processing: {Path(file_path).name}")
            
            # Try processing with retry logic
            if self._process_single_file(file_path):
                successful += 1
            else:
                failed += 1
                failed_files.append(file_path)
            
            # Wait between files to reduce API overload
            if idx < len(file_paths):
                self.logger.info("Waiting 60 seconds before sending the next file to Gemini...")
                time.sleep(60)
        
        # If there are failed files, retry them after waiting 120 seconds
        if failed_files:
            self.logger.info("\n" + "=" * 50)
            self.logger.info(f"Waiting 120 seconds before retrying {len(failed_files)} failed file(s)...")
            self.logger.info("=" * 50)
            time.sleep(120)
            
            retry_successful = 0
            for idx, file_path in enumerate(failed_files, 1):
                file_name = Path(file_path).stem
                self.logger.info(f"\n[RETRY {idx}/{len(failed_files)}] Processing: {Path(file_path).name}")
                
                if self._process_single_file(file_path):
                    successful += 1
                    failed -= 1
                    retry_successful += 1
                
                # Wait between retry files as well
                if idx < len(failed_files):
                    self.logger.info("Waiting 60 seconds before sending the next retry file to Gemini...")
                    time.sleep(60)
            
            self.logger.info(f"\nRetry Summary: {retry_successful} file(s) recovered")
        
        # Final summary
        self.logger.info("\n" + "=" * 50)
        self.logger.info("BATCH PROCESSING COMPLETE")
        self.logger.info(f"✓ Successful: {successful}")
        self.logger.info(f"✗ Failed: {failed}")
        self.logger.info(f"📁 Output folder: {self.output_dir}")
        self.logger.info("=" * 50)
    
    def _process_single_file(self, file_path, max_retries=3):
        """
        Process a single file with retry logic.
        Returns True if successful, False otherwise.
        """
        file_path = str(file_path)
        file_name = Path(file_path).stem
        audio_path = None
        
        for attempt in range(1, max_retries + 1):
            try:
                # Convert to audio if needed
                audio_path = AudioConverter.process_file(file_path, str(self.temp_dir), self.logger)
                
                if not audio_path:
                    if attempt == max_retries:
                        self.logger.error(f"Failed to process file after {max_retries} attempts: {Path(file_path).name}")
                    else:
                        self.logger.warning(f"Failed to process file (attempt {attempt}/{max_retries}), will retry...")
                        time.sleep(60)
                    continue
                
                # Transcribe to SRT
                srt_content = self.transcriber.transcribe_audio_to_srt(audio_path)
                
                if not srt_content:
                    if attempt == max_retries:
                        self.logger.error(f"Failed to transcribe after {max_retries} attempts: {Path(file_path).name}")
                    else:
                        self.logger.warning(f"Failed to transcribe (attempt {attempt}/{max_retries}), will retry...")
                        time.sleep(60)
                    continue
                
                # Save SRT file
                srt_file = self.save_srt_file(file_name, srt_content)
                
                if srt_file:
                    # Also save raw text file
                    self.save_raw_text_file(file_name, srt_content)
                    self.logger.success(f"✓ Completed: {file_name}")
                    return True
                else:
                    if attempt == max_retries:
                        self.logger.error(f"Failed to save SRT after {max_retries} attempts: {Path(file_path).name}")
                    else:
                        self.logger.warning(f"Failed to save SRT (attempt {attempt}/{max_retries}), will retry...")
                        time.sleep(60)
                    continue
                    
            except Exception as e:
                if attempt == max_retries:
                    self.logger.error(f"Unexpected error after {max_retries} attempts processing {Path(file_path).name}: {e}")
                else:
                    self.logger.warning(f"Unexpected error on attempt {attempt}/{max_retries}, will retry...")
                    time.sleep(60)
            finally:
                # Clean up temp file if it was created
                if audio_path and audio_path != file_path and os.path.exists(audio_path):
                    try:
                        os.remove(audio_path)
                        self.logger.info(f"Cleaned up temp file: {Path(audio_path).name}")
                    except:
                        pass
        
        # All retries exhausted
        return False
    
    def run(self):
        """Main application loop"""
        while True:
            # Reload API keys before each run in case .env changed since startup
            self.reload_api_keys()

            # Select files
            files = self.select_files()
            
            if not files:
                self.logger.info("No files selected. Exiting.")
                break
            
            # Process batch
            self.process_batch(files)
            
            # Ask if user wants to continue
            response = False
            if TKINTER_AVAILABLE:
                try:
                    root = Tk()
                    root.withdraw()
                    response = messagebox.askyesno(
                        "Continue",
                        f"Processing complete!\n\nProcessed {len(files)} file(s).\nResults saved to output folder.\n\nDo you want to process another batch?"
                    )
                    root.destroy()
                except:
                    response = False
            
            # Fallback to console input if GUI fails
            if not TKINTER_AVAILABLE or not response:
                self.logger.info("\n" + "="*50)
                choice = input("Process another batch? (y/n): ").strip().lower()
                if choice != 'y':
                    self.logger.info("User chose to exit. Closing application.")
                    break
        
        # Cleanup
        try:
            if self.temp_dir.exists():
                shutil.rmtree(self.temp_dir)
                self.logger.info("Cleaned up temporary directory")
        except:
            pass
        
        self.logger.info("AutoTranscriber closed")


def main():
    """Entry point"""
    try:
        app = AutoTranscriber()

        if len(sys.argv) > 1:
            app.reload_api_keys()
            paths = []
            for arg in sys.argv[1:]:
                if os.path.exists(arg):
                    paths.extend(app.collect_files_from_path(arg))
                else:
                    app.logger.error(f"Argument path not found: {arg}")
            if paths:
                app.process_batch(paths)
            else:
                app.logger.error("No valid files or directories were provided as arguments.")
        else:
            app.run()

    except KeyboardInterrupt:
        print("\n\nProgram interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
