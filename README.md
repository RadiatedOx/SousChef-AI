# 🍳 SousChef AI — Hands-Free Voice Kitchen Assistant

**SousChef AI** is a lightweight, CPU-optimized desktop AI assistant built for hands-free cooking. It converts spoken dish requests or YouTube cooking videos (supporting English, Hindi, and Gujarati captions) into structured, step-by-step spoken instructions with live background timers and mid-recipe Q&A.

## ✨ Key Features
- **Hybrid Speech Recognition:** Pairs Indian-English (`en-IN`) and Gujarati (`gu-IN`) speech recognition for regional dish names with a quantized local `faster-whisper` (`int8`) model for low-latency voice commands (`next`, `back`, `repeat`, `stop timer`).
- **YouTube Video-to-Recipe Engine:** Extracts video transcripts via `youtube-transcript-api` and uses Gemini structured JSON outputs to organize ingredients and single-sentence steps chronologically.
- **Agentic Intent Routing & Timers:** Runs concurrent background countdown timers with audio alerts and answers mid-recipe ingredient substitution questions without losing your current step.
- **Glanceable Kitchen Dashboard:** Built with `CustomTkinter` featuring high-contrast, large-font cards and touch-friendly controls.

## 🏗️ Architecture
- `app.py`: Manages the `CustomTkinter` UI, step navigation state, and background voice listener thread.
- `brain.py`: Handles LLM inference with automatic model fallbacks, JSON schema extraction, YouTube caption fetching, and intent classification.
- `voice.py`: Manages ambient noise calibration, hybrid cloud/local transcription, and thread-safe `sapi5` text-to-speech output.
- `timers.py`: Implements thread-safe countdown timers with `winsound` audio alerts.

## 🚀 Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd SousChef-AI
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Configure your API key:**
   Rename `.env.example` to `.env` and add your free [Google AI Studio](https://google.com) key:
   ```text
   GEMINI_API_KEY=your_actual_api_key_here
   ```

4. **Run the application:**
   ```bash
   python app.py
   ```

## 🎙️ Supported Voice Commands

| Command | Action |
| :--- | :--- |
| *"Make Undhiyu"* / *"Paneer Tikka"* | Loads ingredients & steps for the dish |
| *"Next"* / *"Done"* | Moves to the next ingredient or cooking step |
| *"Back"* / *"Go back"* | Returns to the previous card |
| *"Repeat"* / *"Again"* | Re-reads the current instruction aloud |
| *"Set a 5 minute timer for dal"* | Starts a named background countdown timer |
| *"Stop timer"* / *"Cancel timer"* | Cancels active timers |
| *"What can I use instead of curd?"* | Answers cooking questions mid-recipe |
