# Hotkey Assistant

A powerful system-wide hotkey utility with AI integration for Windows. This tool provides quick access to common system functions, AI-powered features, and productivity tools through customizable keyboard shortcuts.

## ⚠️ Security Notice

**IMPORTANT**: This project contains sensitive configuration files. Before using:

1. **Set up your API key**: Add your Gemini API key to `hotkeys_config.json`
2. **Update file paths**: Change user-specific paths in the configuration
3. **Never commit credentials**: Keep your API keys and personal paths secure

## Features

### 🎵 Audio Control

- **Toggle Mute**: `Ctrl+Alt+M` - Quickly mute/unmute system audio
- **Volume Up/Down**: `Ctrl+Alt+↑/↓` - Adjust system volume

### 🤖 AI-Powered Features

- **Clipboard Summarization**: `Ctrl+Alt+S` - Summarize clipboard content using Google Gemini AI
- **Text Translation**: `Ctrl+Alt+T` - Translate clipboard text to different languages
- **Code Explanation**: `Ctrl+Alt+C` - Explain code snippets from clipboard
- Requires a valid Gemini API key

### 📱 System Utilities

- **Quick Note**: `Ctrl+Alt+N` - Create a timestamped text file with Notepad
- **Screenshot**: `Ctrl+Alt+P` - Open Windows Snipping Tool
- **Workflow Apps**: `Ctrl+Alt+O` - Launch multiple configured applications
- **System Monitor**: `Ctrl+Alt+Shift+M` - Show CPU, RAM, disk, and battery usage
- **Battery Status**: `Ctrl+Alt+B` - Check detailed battery information

### 🧮 Productivity Tools

- **Quick Calculator**: `Ctrl+Alt+Shift+C` - Evaluate mathematical expressions from clipboard
- **URL Shortener**: `Ctrl+Alt+U` - Shorten long URLs in clipboard
- **Pomodoro Timer**: `Ctrl+Alt+Shift+P` - Start 25-minute productivity timer
- **Health Reminders**: Automatic stretch/breathing notifications during Pomodoro sessions
- **Voice Feedback**: TTS announcements for Pomodoro start/stop/completion

## Installation

1. **Clone or download** this repository
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Set up your Gemini API key** (optional, for AI features):
   - Get a free API key from [Google AI Studio](https://makersuite.google.com/app/apikey)
   - Set environment variable: `GEMINI_API_KEY=your_api_key_here`
   - Or add it to the config file

## Configuration

The application uses `hotkeys_config.json` for configuration. **IMPORTANT**: Update the following before first use:

### Required Setup

1. **Add your Gemini API key**:

   ```json
   {
     "api_key": "YOUR_GEMINI_API_KEY_HERE"
   }
   ```

2. **Update file paths**:
   ```json
   {
     "quick_note": {
       "save_path": "C:\\Users\\YourUsername\\Desktop\\notes"
     },
     "apps": {
       "xpenses_path": "C:\\Users\\YourUsername\\AppData\\Roaming\\Microsoft\\Windows\\Start Menu\\Programs\\Brave Apps\\Xpenses - Expense Tracker.lnk"
     }
   }
   ```

### Customization Options

You can customize:

### Hotkeys

Modify the key combinations in the `hotkeys` section:

```json
{
  "hotkeys": {
    "toggle_mute": "ctrl+alt+m",
    "summarize_clipboard": "ctrl+alt+s",
    "translate_text": "ctrl+alt+t"
  }
}
```

### AI Settings

Configure AI behavior:

```json
{
  "ai_settings": {
    "default_language": "Spanish",
    "code_language": "Python",
    "max_tokens": 1000
  }
}
```

### Productivity Settings

Customize productivity tools:

```json
{
  "productivity": {
    "pomodoro_duration": 25,
    "break_duration": 5,
    "long_break_duration": 15,
    "health_reminders": true,
    "reminder_interval": 5
  }
}
```

### TTS Settings

Configure voice feedback:

```json
{
  "tts": {
    "enabled": true,
    "voice_rate": 150,
    "voice_volume": 0.8
  }
}
```

### Workflow Apps

Add applications to launch with `Ctrl+Alt+O`:

```json
{
  "workflow_apps": ["notepad.exe", "calc.exe", "chrome.exe", "code.exe"]
}
```

### Logging

Configure logging level and file:

```json
{
  "logging": {
    "level": "INFO",
    "file": "hotkeys.log"
  }
}
```

## Usage

1. **Run the application**:

   ```bash
   python hotkeys.py
   ```

2. **Use the hotkeys** while the application is running
3. **Press `Esc`** to quit

## Available Hotkeys

| Hotkey             | Function       | Description                     |
| ------------------ | -------------- | ------------------------------- |
| `Ctrl+Alt+M`       | Toggle Mute    | Mute/unmute system audio        |
| `Ctrl+Alt+O`       | Open Workflow  | Launch configured applications  |
| `Ctrl+Alt+S`       | Summarize      | AI-summarize clipboard content  |
| `Ctrl+Alt+N`       | Quick Note     | Create timestamped text file    |
| `Ctrl+Alt+P`       | Screenshot     | Open Snipping Tool              |
| `Ctrl+Alt+↑/↓`     | Volume Control | Increase/decrease system volume |
| `Ctrl+Alt+T`       | Translate      | AI-translate clipboard text     |
| `Ctrl+Alt+C`       | Explain Code   | AI-explain code from clipboard  |
| `Ctrl+Alt+Shift+M` | System Monitor | Show system resource usage      |
| `Ctrl+Alt+Shift+C` | Calculator     | Evaluate clipboard expression   |
| `Ctrl+Alt+U`       | URL Shortener  | Shorten URL in clipboard        |
| `Ctrl+Alt+Shift+P` | Pomodoro       | Start productivity timer        |
| `Ctrl+Alt+B`       | Battery Status | Check battery information       |

## Advanced Features

### AI-Powered Translation

- Copy text to clipboard
- Press `Ctrl+Alt+T`
- Text is translated to the language specified in config
- Translation is copied back to clipboard

### Code Explanation

- Copy code snippet to clipboard
- Press `Ctrl+Alt+C`
- AI explains the code in simple terms
- Explanation is copied to clipboard

### System Monitoring

- Press `Ctrl+Alt+Shift+M` to see:
  - CPU usage percentage
  - RAM usage percentage
  - Disk usage percentage
  - Battery status (if applicable)

### Quick Calculator

- Type a mathematical expression in any text editor
- Copy it to clipboard
- Press `Ctrl+Alt+Shift+C`
- Result is calculated and copied to clipboard

### URL Shortening

- Copy a long URL to clipboard
- Press `Ctrl+Alt+U`
- Shortened URL is copied to clipboard

### Pomodoro Timer

- Press `Ctrl+Alt+Shift+P` to start a 25-minute work session
- Timer runs in background with system tray updates
- **Health Reminders**: Receive stretch/breathing notifications every 5 minutes
- **Voice Feedback**: TTS announcements for start, stop, and completion
- Notification when session completes
- Audio alert plays

## Troubleshooting

### Common Issues

1. **"Volume control not available"**

   - Ensure you have audio devices connected
   - Run as administrator if needed

2. **"AI service not available"**

   - Check your Gemini API key is set correctly
   - Verify internet connection

3. **Hotkeys not working**

   - Ensure no other applications are using the same key combinations
   - Run as administrator for system-wide hotkeys

4. **System monitoring not working**
   - Ensure `psutil` is installed: `pip install psutil`
   - Run as administrator for full system access

### Logs

Check `hotkeys.log` for detailed error messages and debugging information.

## Requirements

- Windows 10/11
- Python 3.7+
- Administrator privileges (recommended for system-wide hotkeys)

## Dependencies

- `keyboard` - Global hotkey detection
- `pyperclip` - Clipboard management
- `google-generativeai` - AI integration
- `psutil` - System monitoring
- `requests` - HTTP requests for URL shortening
- `watchdog` - File system monitoring
- `pyttsx3` - Text-to-Speech functionality

## Future Enhancements

Planned features for future versions:

- **Brightness Control** - Adjust screen brightness
- **Network Speed Test** - Quick internet speed check
- **File Organizer** - Automatically organize files
- **Image Processing** - Resize and compress images
- **PDF Tools** - Merge, split, and compress PDFs
- **Meeting Scheduler** - Quick calendar event creation
- **Grammar Checker** - AI-powered grammar correction
- **Text Formatting** - Format text for different purposes

## Contributing

Feel free to submit issues and enhancement requests!

## License

This project is open source and available under the MIT License.
