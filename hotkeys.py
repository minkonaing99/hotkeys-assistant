#!/usr/bin/env python3
"""
Hotkey Assistant - A powerful hotkey utility with AI integration
Provides system-wide hotkeys for common tasks and AI-powered features.
"""

import keyboard
import subprocess
import pyperclip
import google.generativeai as genai
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import threading
import pystray
from PIL import Image
import ctypes
import pyttsx3
import winsound
import tkinter as tk
from tkinter import ttk, messagebox

# Hide console window on Windows
if os.name == 'nt':  # Windows
    ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)

# --------- CONFIGURATION ----------
class Config:
    """Configuration management for the hotkey assistant."""
    
    def __init__(self, config_file: str = "hotkeys_config.json"):
        self.config_file = Path(config_file)
        self.config = self.load_config()
    
    def load_config(self) -> Dict[str, Any]:
        """Load configuration from file or create default."""
        default_config = {
            "api_key": os.getenv("GEMINI_API_KEY", ""),
            "hotkeys": {
                "summarized_clipboard": "ctrl+alt+s",
                "quick_note": "ctrl+alt+n",
                "explain_code": "ctrl+alt+c",
                "grammar_check": "ctrl+alt+g",
                "text_formatting": "ctrl+alt+f",
                "paraphrase_text": "ctrl+alt+p",
                "pomodoro_timer": "ctrl+alt+shift+p",
                "math_calculator": "ctrl+alt+m"
            },
            "ai_settings": {
                "default_language": "English",
                "code_language": "Python",
                "max_tokens": 1000
            },
            "productivity": {
                "pomodoro_duration": 25,
                "break_duration": 5,
                "long_break_duration": 15
            },
            "logging": {
                "level": "INFO",
                "file": "hotkeys.log"
            },
            "quick_note": {
                "save_path": "C:\\Users\\yourusername\\OneDrive\\Desktop\\notes"
            }
        }
        
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    user_config = json.load(f)
                    # Merge with defaults
                    default_config.update(user_config)
                    return default_config
            except Exception as e:
                print(f"⚠️ Error loading config: {e}. Using defaults.")
        
        # Save default config
        self.save_config(default_config)
        return default_config
    
    def save_config(self, config: Dict[str, Any]) -> None:
        """Save configuration to file."""
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"⚠️ Error saving config: {e}")

# --------- LOGGING SETUP ----------
def setup_logging(config: Dict[str, Any]) -> None:
    """Setup logging configuration."""
    log_config = config.get("logging", {})
    log_level = getattr(logging, log_config.get("level", "INFO"))
    log_file = log_config.get("file", "hotkeys.log")
    
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8')
        ]
    )

# --------- TTS SERVICE ----------
class TTSService:
    """Text-to-Speech service for voice feedback."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.engine = None
        self.setup_tts()
    
    def setup_tts(self) -> None:
        """Setup TTS engine with error handling."""
        try:
            self.engine = pyttsx3.init()
            # Configure voice settings
            voices = self.engine.getProperty('voices')
            if voices:
                # Use first available voice
                self.engine.setProperty('voice', voices[0].id)
            
            # Get settings from config
            tts_config = self.config.get("tts", {})
            voice_rate = tts_config.get("voice_rate", 150)
            voice_volume = tts_config.get("voice_volume", 0.8)
            
            self.engine.setProperty('rate', voice_rate)  # Speed of speech
            self.engine.setProperty('volume', voice_volume)  # Volume level
            logging.info("TTS service initialized successfully")
        except Exception as e:
            logging.error(f"Failed to initialize TTS service: {e}")
            self.engine = None
    
    def speak(self, text: str) -> None:
        """Speak text using TTS."""
        # Check if TTS is enabled in config
        if not self.config.get("tts", {}).get("enabled", True):
            logging.debug("TTS disabled in config")
            return
        
        if not self.engine:
            # Fallback to system beep if TTS fails
            try:
                winsound.MessageBeep(winsound.MB_OK)
            except:
                pass
            return
        
        try:
            # Run TTS in a separate thread to avoid blocking
            threading.Thread(target=self._speak_thread, args=(text,), daemon=True).start()
        except Exception as e:
            logging.error(f"TTS speak failed: {e}")
    
    def _speak_thread(self, text: str) -> None:
        """TTS speaking thread."""
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            logging.error(f"TTS thread error: {e}")

# --------- AI SETUP ----------
class AIService:
    """AI service wrapper for better error handling."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = None
        self.setup_ai()
    
    def setup_ai(self) -> None:
        """Setup AI model with error handling."""
        if not self.api_key or self.api_key == "YOUR_GEMINI_API_KEY":
            logging.warning("No valid Gemini API key found. AI features will be disabled.")
            return
        
        try:
            genai.configure(api_key=self.api_key)
            self.model = genai.GenerativeModel("gemini-2.5-flash")
            logging.info("AI service initialized successfully")
        except Exception as e:
            logging.error(f"Failed to initialize AI service: {e}")
    
    def generate_summary(self, text: str) -> Optional[str]:
        """Generate AI summary with error handling."""
        if not self.model:
            return "AI service not available. Please check your API key."
        
        try:
            response = self.model.generate_content(f"Summarize this text briefly:\n{text}")
            return response.text.strip()
        except Exception as e:
            logging.error(f"AI generation failed: {e}")
            return f"Error generating summary: {e}"
    
    def explain_code(self, code: str) -> Optional[str]:
        """Explain code using AI with automatic language detection."""
        if not self.model:
            return "AI service not available. Please check your API key."
        
        try:
            prompt = f"""Analyze and explain this code. First identify the programming language, then provide a clear explanation of what the code does:

{code}

Please provide:
1. The programming language detected
2. A clear explanation of what the code does
3. Any important concepts or patterns used"""
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logging.error(f"Code explanation failed: {e}")
            return f"Error explaining code: {e}"
    
    def grammar_check(self, text: str) -> Optional[str]:
        """Check and fix grammar and spelling using AI."""
        if not self.model:
            return "AI service not available. Please check your API key."
        
        try:
            prompt = f"""Check and fix the grammar and spelling in this text. 
            Return only the corrected text without explanations:
            
            {text}"""
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logging.error(f"Grammar check failed: {e}")
            return f"Error checking grammar: {e}"
    
    def format_text(self, text: str, format_type: str = "bullet_points") -> Optional[str]:
        """Format text using AI."""
        if not self.model:
            return "AI service not available. Please check your API key."
        
        try:
            format_instructions = {
                "bullet_points": "Convert this text into bullet points:",
                "numbered_list": "Convert this text into a numbered list:",
                "paragraph": "Convert this text into a well-formatted paragraph:",
                "email": "Format this text as a professional email:",
                "social_media": "Format this text for social media (concise and engaging):"
            }
            
            instruction = format_instructions.get(format_type, "Format this text:")
            prompt = f"{instruction}\n\n{text}"
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logging.error(f"Text formatting failed: {e}")
            return f"Error formatting text: {e}"
    
    def paraphrase_text(self, text: str) -> Optional[str]:
        """Paraphrase text and provide 3 alternative options."""
        if not self.model:
            return "AI service not available. Please check your API key."
        
        try:
            prompt = f"""Rewrite this sentence in 3 different ways. Each version should maintain the same meaning but use different words and sentence structure. Format your response exactly like this example:
            - Write 1 formal and 2 casual versions.
            - Don't show the original text in the response.
            - Make it simple and easy to understand with the same amount or around the same amount of words.

Original: "I was there on Aug 24th, I only absent for one day in total"

"I was present on August 24th; I was only absent for one day in total."
"I attended on August 24th, and my total absence was just one day."
"I was there on August 24th, and I was only absent for a single day."

Now paraphrase this text:

{text}"""
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            logging.error(f"Text paraphrasing failed: {e}")
            return f"Error paraphrasing text: {e}"

# --------- PRODUCTIVITY TOOLS ----------
class ProductivityTools:
    """Productivity and utility tools."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.pomodoro_active = False
        self.pomodoro_thread = None
        self.pomodoro_start_time = None
        self.pomodoro_duration = 25
        self.remaining_time = 0
        self.health_reminder_active = False
        self.health_reminder_thread = None
        self.completion_callback = None
    
    def start_pomodoro(self, duration: int = 25) -> None:
        """Start a Pomodoro timer."""
        if self.pomodoro_active:
            self._show_notification("⏸️ Pomodoro already active")
            return
        
        self.pomodoro_active = True
        self.pomodoro_duration = duration
        self.pomodoro_start_time = time.time()
        self.remaining_time = duration * 60  # Convert to seconds
        
        self.pomodoro_thread = threading.Thread(target=self._pomodoro_timer, args=(duration,))
        self.pomodoro_thread.daemon = True
        self.pomodoro_thread.start()
        
        # Start health reminders
        self.start_health_reminders()
        
        self._show_notification(f"🍅 Pomodoro started: {duration} minutes")
    
    def _pomodoro_timer(self, duration: int) -> None:
        """Pomodoro timer thread."""
        try:
            while self.pomodoro_active and self.remaining_time > 0:
                time.sleep(1)
                self.remaining_time -= 1
                
                # Update system tray every minute
                if self.remaining_time % 60 == 0:
                    self._update_tray_timer()
            
            self.pomodoro_active = False
            self._show_notification("🔔 Pomodoro session completed!")
            
            # Stop health reminders
            self.stop_health_reminders()
            
            # Call completion callback if set
            if self.completion_callback:
                try:
                    self.completion_callback()
                except Exception as e:
                    logging.error(f"Completion callback error: {e}")
            
        except Exception as e:
            logging.error(f"Pomodoro timer error: {e}")
    
    def start_health_reminders(self) -> None:
        """Start health reminder notifications during Pomodoro."""
        # Check if health reminders are enabled in config
        if not self.config.get("productivity", {}).get("health_reminders", True):
            logging.info("Health reminders disabled in config")
            return
        
        if self.health_reminder_active:
            return
        
        self.health_reminder_active = True
        self.health_reminder_thread = threading.Thread(target=self._health_reminder_loop, daemon=True)
        self.health_reminder_thread.start()
        logging.info("Health reminders started")
    
    def stop_health_reminders(self) -> None:
        """Stop health reminder notifications."""
        self.health_reminder_active = False
        if self.health_reminder_thread:
            self.health_reminder_thread.join(timeout=1)
        logging.info("Health reminders stopped")
    
    def set_completion_callback(self, callback) -> None:
        """Set callback function for Pomodoro completion."""
        self.completion_callback = callback
    
    def _health_reminder_loop(self) -> None:
        """Health reminder notification loop."""
        # Get reminder interval from config
        reminder_interval = self.config.get("productivity", {}).get("reminder_interval", 5) * 60  # Convert to seconds
        last_reminder = time.time()
        
        while self.health_reminder_active and self.pomodoro_active:
            try:
                current_time = time.time()
                
                # Send reminder every 5 minutes
                if current_time - last_reminder >= reminder_interval:
                    self._send_health_reminder()
                    last_reminder = current_time
                
                time.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logging.error(f"Health reminder error: {e}")
                time.sleep(60)  # Wait longer on error
        
        self.health_reminder_active = False
    
    def _send_health_reminder(self) -> None:
        """Send a health reminder notification."""
        reminders = [
            "💪 Time for a quick stretch! Stand up and move around.",
            "🫁 Take a deep breath. Inhale for 4, hold for 4, exhale for 4.",
            "👀 Look away from screen for 20 seconds to rest your eyes.",
            "🚶‍♂️ Walk around for 2 minutes to get your blood flowing.",
            "🧘‍♀️ Do some shoulder rolls and neck stretches.",
            "💧 Remember to stay hydrated! Take a sip of water."
        ]
        
        import random
        reminder = random.choice(reminders)
        self._show_notification(reminder)
        logging.info(f"Health reminder sent: {reminder}")
    
    def get_remaining_time_str(self) -> str:
        """Get remaining time as formatted string."""
        if not self.pomodoro_active:
            return ""
        
        minutes = self.remaining_time // 60
        seconds = self.remaining_time % 60
        return f"{minutes:02d}:{seconds:02d}"
    
    def _update_tray_timer(self) -> None:
        """Update system tray with current timer."""
        # This will be called from the main class
        pass
    
    def _show_notification(self, message: str) -> None:
        """Show notification."""
        logging.info(f"Pomodoro: {message}")

# --------- UTILITY FUNCTIONS ----------
class ClipboardManager:
    """Clipboard management utilities."""
    
    @staticmethod
    def get_clipboard_text() -> str:
        """Get clipboard text safely."""
        try:
            return pyperclip.paste()
        except Exception as e:
            logging.error(f"Failed to get clipboard: {e}")
            return ""
    
    @staticmethod
    def set_clipboard_text(text: str) -> None:
        """Set clipboard text safely."""
        try:
            pyperclip.copy(text)
        except Exception as e:
            logging.error(f"Failed to set clipboard: {e}")

class QuickNoteManager:
    """Quick note management utilities."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
    
    def create_quick_note(self) -> None:
        """Create a quick note in the specified directory."""
        try:
            # Get save path from config
            save_path = self.config.get("quick_note", {}).get("save_path", ".")
            save_dir = Path(save_path)
            
            # Create directory if it doesn't exist
            save_dir.mkdir(parents=True, exist_ok=True)
            
            # Create timestamped filename
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            note_file = save_dir / f"quick_note_{timestamp}.txt"
            
            # Create the file and open it with notepad
            note_file.touch()
            subprocess.Popen(["notepad.exe", str(note_file)], shell=True)
            logging.info(f"📝 Quick note created: {note_file}")
        except Exception as e:
            logging.error(f"Failed to create quick note: {e}")

# --------- MATH CALCULATOR ----------
class MathCalculator:
    """Math calculation utilities."""
    
    @staticmethod
    def calculate_expression(expression: str) -> str:
        """Calculate mathematical expression safely."""
        try:
            # Clean the expression
            expression = expression.strip()
            
            # Check if it's comma-separated numbers (sum calculation)
            if ',' in expression and not any(op in expression for op in ['+', '-', '*', '/', '(', ')']):
                return MathCalculator._calculate_sum(expression)
            else:
                return MathCalculator._calculate_math_expression(expression)
                
        except Exception as e:
            return f"Error: {str(e)}"
    
    @staticmethod
    def _calculate_sum(expression: str) -> str:
        """Calculate sum of comma-separated numbers."""
        try:
            # Split by comma and convert to numbers, handling leading zeros
            numbers = []
            for num_str in expression.split(','):
                num_str = num_str.strip()
                if num_str:
                    # Remove leading zeros but keep single zero
                    if num_str.startswith('0') and len(num_str) > 1:
                        num_str = num_str.lstrip('0') or '0'
                    numbers.append(float(num_str))
            
            if not numbers:
                return "No valid numbers found"
            
            total = sum(numbers)
            return f"Sum of {expression} = {total}"
            
        except ValueError as e:
            return f"Error: Invalid number format - {str(e)}"
    
    @staticmethod
    def _calculate_math_expression(expression: str) -> str:
        """Calculate mathematical expression safely."""
        try:
            # Remove any non-mathematical characters for safety
            safe_chars = "0123456789+-*/(). "
            expression = ''.join(c for c in expression if c in safe_chars)
            
            if not expression.strip():
                return "No valid expression"
            
            # Use a safer evaluation method
            import ast
            import operator
            
            # Define allowed operations
            allowed_operators = {
                ast.Add: operator.add,
                ast.Sub: operator.sub,
                ast.Mult: operator.mul,
                ast.Div: operator.truediv,
                ast.Pow: operator.pow,
                ast.USub: operator.neg,
            }
            
            def eval_expr(expr):
                return _eval(ast.parse(expr, mode='eval').body)
            
            def _eval(node):
                if isinstance(node, ast.Num):
                    return node.n
                elif isinstance(node, ast.BinOp):
                    return allowed_operators[type(node.op)](_eval(node.left), _eval(node.right))
                elif isinstance(node, ast.UnaryOp):
                    return allowed_operators[type(node.op)](_eval(node.operand))
                else:
                    raise TypeError(f"Unsupported operation: {type(node).__name__}")
            
            result = eval_expr(expression)
            return f"{expression} = {result}"
            
        except Exception as e:
            return f"Error: {str(e)}"

# --------- MAIN HOTKEY ASSISTANT ----------
class HotkeyAssistant:
    """Main hotkey assistant class."""
    
    def __init__(self):
        self.config = Config()
        setup_logging(self.config.config)
        self.ai_service = AIService(self.config.config.get("api_key", ""))
        self.tts_service = TTSService(self.config.config)
        self.clipboard_manager = ClipboardManager()
        self.quick_note_manager = QuickNoteManager(self.config.config)
        self.productivity_tools = ProductivityTools(self.config.config)
        self.math_calculator = MathCalculator()
        self.running = False
        self.icon = None
        
        # Set callback for Pomodoro completion
        self.productivity_tools.set_completion_callback(self._on_pomodoro_complete)
    
    def setup_hotkeys(self) -> None:
        """Setup all hotkeys from configuration."""
        hotkeys = self.config.config.get("hotkeys", {})
        
        # Register hotkeys with error handling
        try:
            keyboard.add_hotkey(hotkeys.get("summarized_clipboard", "ctrl+alt+s"), 
                               self._summarize_clipboard)
            logging.info("Registered hotkey: summarized_clipboard")
        except Exception as e:
            logging.error(f"Failed to register summarized_clipboard hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("quick_note", "ctrl+alt+n"), 
                               self.quick_note_manager.create_quick_note)
            logging.info("Registered hotkey: quick_note")
        except Exception as e:
            logging.error(f"Failed to register quick_note hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("explain_code", "ctrl+alt+c"), 
                               self._explain_code)
            logging.info("Registered hotkey: explain_code")
        except Exception as e:
            logging.error(f"Failed to register explain_code hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("grammar_check", "ctrl+alt+g"), 
                               self._grammar_check)
            logging.info("Registered hotkey: grammar_check")
        except Exception as e:
            logging.error(f"Failed to register grammar_check hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("text_formatting", "ctrl+alt+f"), 
                               self._format_text)
            logging.info("Registered hotkey: text_formatting")
        except Exception as e:
            logging.error(f"Failed to register text_formatting hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("paraphrase_text", "ctrl+alt+p"), 
                               self._paraphrase_text)
            logging.info("Registered hotkey: paraphrase_text")
        except Exception as e:
            logging.error(f"Failed to register paraphrase_text hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("pomodoro_timer", "ctrl+alt+shift+p"), 
                               self._start_pomodoro)
            logging.info("Registered hotkey: pomodoro_timer")
        except Exception as e:
            logging.error(f"Failed to register pomodoro_timer hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("math_calculator", "ctrl+alt+m"), 
                               self._calculate_math)
            logging.info("Registered hotkey: math_calculator")
        except Exception as e:
            logging.error(f"Failed to register math_calculator hotkey: {e}")
        
        try:
            keyboard.add_hotkey(hotkeys.get("open_xpenses", "ctrl+shift+alt+x"), 
                               self._open_xpenses)
            logging.info("Registered hotkey: open_xpenses")
        except Exception as e:
            logging.error(f"Failed to register open_xpenses hotkey: {e}")
        
        logging.info("Hotkey registration completed")
    
    def _safe_hotkey_handler(self, handler_func, *args, **kwargs):
        """Safely execute hotkey handlers with error handling."""
        try:
            return handler_func(*args, **kwargs)
        except Exception as e:
            logging.error(f"Hotkey handler error in {handler_func.__name__}: {e}")
            # Try to show notification if possible
            try:
                self._show_notification(f"⚠️ Error executing {handler_func.__name__}")
            except:
                pass
    
    def create_system_tray(self) -> None:
        """Create system tray icon and menu."""
        try:
            # Load the icon image
            icon_path = Path("hotkeys.png")
            if icon_path.exists():
                image = Image.open(icon_path)
            else:
                # Create a default icon if hotkeys.png doesn't exist
                image = Image.new('RGB', (64, 64), color='blue')
            
            # Create initial basic menu (will be updated by timer loop)
            menu = pystray.Menu(
                pystray.MenuItem("Show Hotkeys", self._show_hotkeys),
                pystray.MenuItem("Open Config", self._open_config),
                pystray.MenuItem("View Log", self._view_log),
                pystray.MenuItem("Exit", self._stop_app)
            )
            
            # Create the system tray icon
            self.icon = pystray.Icon("hotkeys", image, "Hotkey Assistant", menu)
            
            # Start timer update thread
            self.timer_update_thread = threading.Thread(target=self._update_timer_loop, daemon=True)
            self.timer_update_thread.start()
            
            # Update menu to show correct initial state
            self._update_tray_menu_with_timer()
            
            logging.info("System tray created successfully")
            
        except Exception as e:
            logging.error(f"Failed to create system tray: {e}")
            self.icon = None
    
    def _update_timer_loop(self) -> None:
        """Update timer display in system tray."""
        while self.running:
            try:
                if self.productivity_tools.pomodoro_active:
                    remaining_time = self.productivity_tools.get_remaining_time_str()
                    if remaining_time:
                        # Update tooltip with timer
                        self.icon.title = f"Hotkey Assistant - Pomodoro: {remaining_time}"
                        
                        # Update menu to show timer
                        self._update_tray_menu_with_timer()
                else:
                    # Reset tooltip when no timer active
                    self.icon.title = "Hotkey Assistant"
                    
                    # Update menu to hide timer
                    self._update_tray_menu_with_timer()
                
                time.sleep(1)  # Update every second
            except Exception as e:
                logging.error(f"Timer update error: {e}")
                time.sleep(5)  # Wait longer on error
    
    def _update_tray_menu_with_timer(self) -> None:
        """Update system tray menu to include timer information."""
        try:
            # Only show timer menu if Pomodoro is active
            if self.productivity_tools.pomodoro_active:
                remaining_time = self.productivity_tools.get_remaining_time_str()
                
                # Create menu with timer
                menu_items = [
                    pystray.MenuItem(f"🍅 Pomodoro: {remaining_time}", lambda: None),
                    pystray.MenuItem("Stop Timer", self._stop_pomodoro),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem("Show Hotkeys", self._show_hotkeys),
                    pystray.MenuItem("Open Config", self._open_config),
                    pystray.MenuItem("View Log", self._view_log),
                    pystray.MenuItem("Exit", self._stop_app)
                ]
            else:
                # Create menu without timer
                menu_items = [
                    pystray.MenuItem("Show Hotkeys", self._show_hotkeys),
                    pystray.MenuItem("Open Config", self._open_config),
                    pystray.MenuItem("View Log", self._view_log),
                    pystray.MenuItem("Exit", self._stop_app)
                ]
            
            # Update the menu
            self.icon.menu = pystray.Menu(*menu_items)
            
        except Exception as e:
            logging.error(f"Failed to update tray menu: {e}")
    
    def _stop_pomodoro(self, icon, item) -> None:
        """Stop the current Pomodoro timer."""
        if self.productivity_tools.pomodoro_active:
            self.productivity_tools.pomodoro_active = False
            self.productivity_tools.remaining_time = 0
            self.productivity_tools.stop_health_reminders()
            self._show_notification("⏹️ Pomodoro stopped")
            self.tts_service.speak("Pomodoro stopped")
            logging.info("Pomodoro timer stopped by user")
    
    def _on_pomodoro_complete(self) -> None:
        """Handle Pomodoro completion with voice feedback."""
        try:
            # Voice announcement
            self.tts_service.speak("Pomodoro finished")
            
            # Update system tray to hide timer menu
            if self.icon:
                self._update_tray_menu_with_timer()
            
            logging.info("Pomodoro completion handled with voice feedback")
        except Exception as e:
            logging.error(f"Pomodoro completion callback error: {e}")
    
    def _show_hotkeys(self, icon, item) -> None:
        """Show available hotkeys in a modern GUI window."""
        hotkeys = self.config.config.get("hotkeys", {})
        
        # Log to file (full list)
        logging.info("Available hotkeys:")
        for action, key in hotkeys.items():
            logging.info(f"   {key}: {action.replace('_', ' ').title()}")
        
        # Show the modern GUI window
        self._show_detailed_hotkeys(hotkeys)
    
    def _show_detailed_hotkeys(self, hotkeys: Dict[str, str]) -> None:
        """Show detailed hotkey information in a modern GUI window."""
        try:
            # Create and show the hotkeys window in a separate thread
            # This prevents blocking the main application
            window_thread = threading.Thread(
                target=self._create_hotkeys_window, 
                args=(hotkeys,), 
                daemon=True
            )
            window_thread.start()
        except Exception as e:
            logging.error(f"Failed to show hotkeys window: {e}")
            # Fallback: create a hotkeys info file
            self._create_hotkeys_file(hotkeys)
    
    def _create_hotkeys_file(self, hotkeys: Dict[str, str]) -> None:
        """Create a text file with hotkey information as fallback."""
        try:
            import tempfile
            import subprocess
            
            # Create temporary file with hotkey info
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
                f.write("=== Hotkey Assistant - Available Hotkeys ===\n\n")
                
                # Group by category
                categories = {
                    "AI Features": ["summarized_clipboard", "explain_code", "grammar_check", "text_formatting", "paraphrase_text"],
                    "Productivity": ["quick_note", "pomodoro_timer", "math_calculator"]
                }
                
                for category, actions in categories.items():
                    f.write(f"\n{category}:\n")
                    f.write("-" * len(category) + "\n")
                    for action in actions:
                        if action in hotkeys:
                            key = hotkeys[action]
                            action_name = action.replace('_', ' ').title()
                            f.write(f"  {key:<20} - {action_name}\n")
                
                f.write(f"\n\nTotal: {len(hotkeys)} hotkeys available\n")
                f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                
                temp_file = f.name
            
            # Open the file with notepad
            subprocess.Popen(["notepad.exe", temp_file], shell=True)
            logging.info(f"Created hotkeys info file: {temp_file}")
            
        except Exception as e:
            logging.error(f"Failed to create hotkeys file: {e}")
    
    def _create_hotkeys_window(self, hotkeys: Dict[str, str]) -> None:
        """Create a modern, professional-looking hotkeys display window."""
        try:
            # Create the main window
            window = tk.Tk()
            window.title("Hotkey Assistant - Available Hotkeys")
            window.geometry("600x500")
            window.resizable(True, True)
            
            # Center the window on screen
            window.update_idletasks()
            x = (window.winfo_screenwidth() // 2) - (600 // 2)
            y = (window.winfo_screenheight() // 2) - (500 // 2)
            window.geometry(f"600x500+{x}+{y}")
            
            # Configure window style - Dark theme
            window.configure(bg='#1e1e1e')
            window.attributes('-topmost', True)  # Keep on top
            
            # Configure ttk styles for dark theme
            style = ttk.Style()
            style.theme_use('clam')  # Use clam theme as base
            
            # Configure dark theme colors
            style.configure('Dark.TFrame', background='#1e1e1e')
            style.configure('Dark.TLabel', background='#1e1e1e', foreground='#ffffff')
            style.configure('Dark.TNotebook', background='#1e1e1e')
            style.configure('Dark.TNotebook.Tab', background='#2d2d2d', foreground='#ffffff')
            style.configure('Dark.TButton', background='#0078d4', foreground='#ffffff')
            
            # Create main frame with dark theme
            main_frame = ttk.Frame(window, padding="20", style='Dark.TFrame')
            main_frame.pack(fill=tk.BOTH, expand=True)
            
            # Title label with dark theme
            title_label = ttk.Label(
                main_frame, 
                text="🎯 Available Hotkeys", 
                font=("Segoe UI", 16, "bold"),
                foreground="#ffffff",
                style='Dark.TLabel'
            )
            title_label.pack(pady=(0, 20))
            
            # Create notebook for tabs with dark theme
            notebook = ttk.Notebook(main_frame, style='Dark.TNotebook')
            notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
            
            # Define categories with icons and descriptions
            categories = {
                "🤖 AI Features": {
                    "hotkeys": ["summarized_clipboard", "explain_code", "grammar_check", "text_formatting", "paraphrase_text"],
                    "description": "AI-powered text processing and analysis"
                },
                "⚡ Productivity": {
                    "hotkeys": ["quick_note", "pomodoro_timer", "math_calculator", "open_xpenses"],
                    "description": "Productivity and time management tools"
                }
            }
            
            # Create tabs for each category
            for category_name, category_data in categories.items():
                # Create tab frame with dark theme
                tab_frame = ttk.Frame(notebook, padding="15", style='Dark.TFrame')
                notebook.add(tab_frame, text=category_name)
                
                # Category description with dark theme
                desc_label = ttk.Label(
                    tab_frame,
                    text=category_data["description"],
                    font=("Segoe UI", 10),
                    foreground="#b0b0b0",
                    style='Dark.TLabel'
                )
                desc_label.pack(pady=(0, 15))
                
                # Create hotkey list
                for action in category_data["hotkeys"]:
                    if action in hotkeys:
                        key = hotkeys[action]
                        action_name = action.replace('_', ' ').title()
                        
                        # Create hotkey frame with dark theme
                        hotkey_frame = ttk.Frame(tab_frame, style='Dark.TFrame')
                        hotkey_frame.pack(fill=tk.X, pady=5)
                        
                        # Hotkey label with dark theme styling
                        key_label = ttk.Label(
                            hotkey_frame,
                            text=key,
                            font=("Consolas", 11, "bold"),
                            foreground="#ff6b6b",
                            background="#2d2d2d",
                            padding=(10, 5),
                            style='Dark.TLabel'
                        )
                        key_label.pack(side=tk.LEFT, padx=(0, 15))
                        
                        # Action description with dark theme
                        action_label = ttk.Label(
                            hotkey_frame,
                            text=action_name,
                            font=("Segoe UI", 11),
                            foreground="#ffffff",
                            style='Dark.TLabel'
                        )
                        action_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
            
            # Summary frame at bottom with dark theme
            summary_frame = ttk.Frame(main_frame, style='Dark.TFrame')
            summary_frame.pack(fill=tk.X, pady=(20, 0))
            
            # Total hotkeys count with dark theme
            total_label = ttk.Label(
                summary_frame,
                text=f"📊 Total: {len(hotkeys)} hotkeys available",
                font=("Segoe UI", 10, "bold"),
                foreground="#4ade80",
                style='Dark.TLabel'
            )
            total_label.pack(side=tk.LEFT)
            
            # Close button with dark theme
            close_button = ttk.Button(
                summary_frame,
                text="Close",
                command=window.destroy,
                style="Dark.TButton"
            )
            close_button.pack(side=tk.RIGHT)
            
            # Configure dark theme button style
            style.configure("Dark.TButton", 
                          background="#0078d4", 
                          foreground="#ffffff",
                          font=("Segoe UI", 10, "bold"))
            
            # Bind escape key to close
            window.bind('<Escape>', lambda e: window.destroy())
            window.bind('<Control-w>', lambda e: window.destroy())
            
            # Add keyboard shortcuts info with dark theme
            shortcuts_label = ttk.Label(
                summary_frame,
                text="💡 Press ESC or Ctrl+W to close",
                font=("Segoe UI", 9),
                foreground="#9ca3af",
                style='Dark.TLabel'
            )
            shortcuts_label.pack(side=tk.LEFT, padx=(20, 0))
            
            # Focus the window
            window.focus_force()
            
            # Start the GUI event loop
            window.mainloop()
            
        except Exception as e:
            logging.error(f"Failed to create hotkeys window: {e}")
            raise
    
    def _open_config(self, icon, item) -> None:
        """Open the configuration file."""
        try:
            subprocess.Popen(["notepad.exe", "hotkeys_config.json"], shell=True)
            logging.info("Opened configuration file")
        except Exception as e:
            logging.error(f"Failed to open config: {e}")
    
    def _view_log(self, icon, item) -> None:
        """Open the log file."""
        try:
            log_file = self.config.config.get("logging", {}).get("file", "hotkeys.log")
            subprocess.Popen(["notepad.exe", log_file], shell=True)
            logging.info("Opened log file")
        except Exception as e:
            logging.error(f"Failed to open log: {e}")
    
    def _stop_app(self, icon, item) -> None:
        """Stop the application."""
        self.running = False
        if self.icon:
            self.icon.stop()
    
    def _summarize_clipboard(self) -> None:
        """Summarize clipboard content using AI."""
        text = self.clipboard_manager.get_clipboard_text()
        if not text.strip():
            self._show_notification("📋 Clipboard is empty")
            return
        
        logging.info(f"Summarizing clipboard content: {text[:60]}...")
        summary = self.ai_service.generate_summary(text)
        
        if summary:
            self.clipboard_manager.set_clipboard_text(summary)
            self._show_notification("✅ Summary copied to clipboard")
            logging.info("Summary generated and copied to clipboard")
    
    def _explain_code(self) -> None:
        """Explain code from clipboard with AI language detection."""
        code = self.clipboard_manager.get_clipboard_text()
        if not code.strip():
            self._show_notification("📋 Clipboard is empty")
            return
        
        # Let AI detect the language and explain the code
        explanation = self.ai_service.explain_code(code)
        
        if explanation:
            self.clipboard_manager.set_clipboard_text(explanation)
            self._show_notification("💻 Code explanation copied")
            logging.info("Code explanation generated")
    
    def _grammar_check(self) -> None:
        """Check grammar and spelling of clipboard content."""
        text = self.clipboard_manager.get_clipboard_text()
        if not text.strip():
            self._show_notification("📋 Clipboard is empty")
            return
        
        corrected_text = self.ai_service.grammar_check(text)
        
        if corrected_text:
            self.clipboard_manager.set_clipboard_text(corrected_text)
            self._show_notification("✅ Grammar corrected")
            logging.info("Grammar check completed")
    
    def _format_text(self) -> None:
        """Format clipboard text."""
        text = self.clipboard_manager.get_clipboard_text()
        if not text.strip():
            self._show_notification("📋 Clipboard is empty")
            return
        
        # For now, use bullet points as default. You can enhance this to show a menu
        formatted_text = self.ai_service.format_text(text, "bullet_points")
        
        if formatted_text:
            self.clipboard_manager.set_clipboard_text(formatted_text)
            self._show_notification("📝 Text formatted as bullet points")
            logging.info("Text formatting completed")
    
    def _paraphrase_text(self) -> None:
        """Paraphrase clipboard text and provide 3 options."""
        text = self.clipboard_manager.get_clipboard_text()
        if not text.strip():
            self._show_notification("📋 Clipboard is empty")
            return
        
        paraphrased_text = self.ai_service.paraphrase_text(text)
        
        if paraphrased_text:
            self.clipboard_manager.set_clipboard_text(paraphrased_text)
            self._show_notification("🔄 Text paraphrased - 3 options copied")
            logging.info("Text paraphrasing completed")
    
    def _start_pomodoro(self) -> None:
        """Start Pomodoro timer."""
        duration = self.config.config.get("productivity", {}).get("pomodoro_duration", 25)
        self.productivity_tools.start_pomodoro(duration)
        
        # Update the system tray immediately
        if self.icon:
            self._update_tray_menu_with_timer()
        
        # Voice announcement
        self.tts_service.speak("Pomodoro started")
    
    def _calculate_math(self) -> None:
        """Calculate mathematical expression from clipboard."""
        expression = self.clipboard_manager.get_clipboard_text()
        if not expression.strip():
            self._show_notification("📋 Clipboard is empty")
            return
        
        result = self.math_calculator.calculate_expression(expression)
        self.clipboard_manager.set_clipboard_text(result)
        self._show_notification(f"✅ Calculation result: {result}")
        logging.info(f"Math calculation completed: {expression} = {result}")
    
    def _open_xpenses(self) -> None:
        """Open Xpenses expense tracker app."""
        try:
            xpenses_path = self.config.config.get("apps", {}).get("xpenses_path", "")
            if not xpenses_path:
                self._show_notification("❌ Xpenses path not configured")
                logging.error("Xpenses path not found in config")
                return
            
            # Open the application
            subprocess.Popen([xpenses_path], shell=True)
            self._show_notification("💰 Opening Xpenses...")
            logging.info(f"Opened Xpenses app: {xpenses_path}")
            
        except Exception as e:
            self._show_notification(f"❌ Failed to open Xpenses: {str(e)}")
            logging.error(f"Failed to open Xpenses: {e}")
    
    def _show_notification(self, message: str) -> None:
        """Show notification in system tray only."""
        logging.info(f"Notification: {message}")
        if self.icon:
            try:
                # Truncate message if too long for Windows notifications
                if len(message) > 60:
                    message = message[:57] + "..."
                self.icon.notify("Hotkey Assistant", message)
            except Exception as e:
                logging.error(f"Failed to show notification: {e}")
                # Fallback: try with shorter message
                try:
                    self.icon.notify("Hotkeys", message[:30] + "..." if len(message) > 30 else message)
                except:
                    pass
    
    def run(self) -> None:
        """Run the hotkey assistant in system tray."""
        self.running = True
        self.setup_hotkeys()
        self.create_system_tray()
        
        logging.info("⚡ Hotkey Assistant Running in System Tray...")
        logging.info("📋 Available hotkeys:")
        hotkeys = self.config.config.get("hotkeys", {})
        for action, key in hotkeys.items():
            logging.info(f"   {key}: {action.replace('_', ' ').title()}")
        logging.info("🖱️ Right-click the system tray icon for options")
        logging.info("🛑 Use 'Exit' from system tray menu to quit")
        logging.info("🔄 Application is now running in background...")
        
        try:
            if self.icon:
                # Run the system tray icon (this blocks until icon is stopped)
                self.icon.run()
            else:
                # Fallback: keep running indefinitely if system tray fails
                while self.running:
                    time.sleep(1)
        except Exception as e:
            logging.error(f"System tray error: {e}")
            # Keep running even if there's an error
            while self.running:
                time.sleep(1)
        finally:
            self.cleanup()
    
    def cleanup(self) -> None:
        """Cleanup resources."""
        self.running = False
        
        # Stop health reminders
        if hasattr(self, 'productivity_tools'):
            self.productivity_tools.stop_health_reminders()
        
        # Stop TTS engine
        if hasattr(self, 'tts_service') and self.tts_service.engine:
            try:
                self.tts_service.engine.stop()
            except:
                pass
        
        # Stop system tray
        if self.icon:
            self.icon.stop()
        
        logging.info("Hotkey assistant stopped")

# --------- MAIN ENTRY POINT ----------
def main():
    """Main entry point."""
    try:
        assistant = HotkeyAssistant()
        assistant.run()
    except Exception as e:
        logging.error(f"Fatal error: {e}")
        # Don't exit, keep trying to run
        time.sleep(5)
        main()  # Restart the application

if __name__ == "__main__":
    main()
