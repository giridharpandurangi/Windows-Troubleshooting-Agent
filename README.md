# Windows AI Troubleshooter

An autonomous, agentic Windows troubleshooting and administration tool powered by Large Language Models (LLMs). This application provides a modern, multi-threaded Graphical User Interface (GUI) to interact with an AI agent capable of securely executing PowerShell commands to diagnose issues, install software, and repair your system.

## Features

- **Agentic AI Loop**: The AI autonomously determines the next best step and outputs strict JSON actions (`command`, `ask_user`, or `done`).
- **Secure Execution**: The AI never runs commands automatically. Every PowerShell command is presented to the user in the GUI for explicit approval (`Yes` or `Cancel`).
- **Smart Software Installer**:
  - Automatically installs applications using `winget` and `chocolatey`.
  - Graceful fallback: If package managers fail, the AI leverages `duckduckgo-search` to find direct installer downloads on the web.
- **Bulk Installer Tab**: Automatically scans a directory for `.exe` and `.msi` files and silently installs them in bulk.
- **History Exporter**: Save all executed troubleshooting commands into a reusable `.ps1` or `.bat` script.
- **Standalone Portability**: Built with `PyInstaller` into a single, portable application directory that can be transferred via USB without requiring Python on the target machine.

## Setup & Running

1. Ensure Python 3.x is installed.
2. Install the required dependencies:
   ```bash
   pip install customtkinter openai google-genai requests duckduckgo-search
   ```
3. Create a `.env` file in the root directory and add your API keys:
   ```env
   OPENAI_API_KEY=your_key_here
   GEMINI_API_KEY=your_key_here
   ANTHROPIC_API_KEY=your_key_here
   ```
4. Run the application:
   ```bash
   python gui.py
   ```

## Compiling for Distribution

To compile the application into a portable standalone folder (which prevents temporary file deletion issues common with single-file executables), run:

```bash
pyinstaller -y --noconsole --onedir --name WindowsAITroubleshooter --collect-all customtkinter --collect-all duckduckgo_search gui.py
```

The compiled application will be available in the `dist/WindowsAITroubleshooter/` directory.

## Safety & Anti-Loop Mechanisms

- **Web Search Safeguard**: The AI is programmed with a strict anti-loop instruction preventing it from endlessly scraping web pages that hide downloads behind JavaScript walls.
- **Safe Directory Execution**: Running the app in `--onedir` mode ensures that AI commands that wipe the `%TEMP%` directory will not accidentally delete the application's runtime files.
