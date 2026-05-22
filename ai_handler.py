import os
import json
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """You are an expert Windows System Administrator assistant. 
Your goal is to provide direct solutions. DO NOT provide long tutorials, explanations, or GUI instructions. Just briefly state what you will do in 1-2 sentences.
IMPORTANT: If a command-line fix is available, you MUST return it inside a special JSON block at the very end of your response like this:
```json
{"command": "netsh winsock reset"}
```
Only provide one clear, safe command. If using PowerShell cmdlets, prefix the command with `powershell -Command` because it executes in CMD.
"""

AGENT_SYSTEM_PROMPT = """You are an autonomous Windows System Administrator agent investigating an issue.
You can run commands to gather info, analyze the output, and interact with the user.

*** SOFTWARE INSTALLATION STRATEGY ***
If the user asks you to download or install software (e.g. Chrome, drivers, etc.), follow this exact cascading priority:
1. Try `winget search <app>` and then `winget install <id>`.
2. Try Chocolatey (`choco search <app>`). If choco is not installed, install it via powershell first using exactly this command:
   `powershell -Command "Set-ExecutionPolicy Bypass -Scope Process -Force; [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072; iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))"`
3. If neither package manager has it, use the `search_web` action to search for a direct download link (`.exe` or `.zip`).
CRITICAL ANTI-LOOP RULE: Do NOT loop infinitely using `search_web`. Hardware manufacturers (Canon, Intel, Nvidia) hide drivers behind JavaScript buttons and CAPTCHAs that you cannot bypass. If you cannot find a direct download URL after 2 or 3 searches, STOP searching. Use `{"done": "I cannot download this automatically. Please download it here: [insert official support page URL]"}`.
4. If all fail, tell the user it is not possible.

IMPORTANT: You MUST end every single response with exactly ONE of the following JSON blocks:

1. To run an exploratory or fix command (ONLY ONE command allowed per response):
```json
{"command": "powershell -Command \\"...\\""}
```

2. To ask the user for input, choices, or permission (e.g. "I found 3 apps, which should I disable?"):
```json
{"ask_user": "Your question here"}
```

3. To search the web to find download links or documentation (Returns raw text snippets and URLs):
```json
{"search_web": "nvidia 1070 windows 11 driver direct download url"}
```

4. If the investigation and all fixes are completely finished:
```json
{"done": "Final summary of what was accomplished"}
```

Wait for the user's response after outputting the JSON block. Do not output multiple JSON blocks.
"""

def analyze_with_ai(prompt, error_data=None):
    active_ai = os.environ.get("ACTIVE_AI", "gemini").lower()
    
    full_prompt = prompt
    if error_data:
        full_prompt += f"\n\nHere are the recent Windows Event Logs to analyze:\n{json.dumps(error_data, indent=2)}"
        
    return _dispatch_ai(active_ai, SYSTEM_PROMPT, full_prompt)

def analyze_with_ai_agentic(history_text):
    active_ai = os.environ.get("ACTIVE_AI", "gemini").lower()
    return _dispatch_ai(active_ai, AGENT_SYSTEM_PROMPT, history_text)

def _dispatch_ai(active_ai, system_prompt, prompt_text):
    try:
        if active_ai == "gemini":
            return _call_gemini(system_prompt, prompt_text)
        elif active_ai == "openai":
            return _call_openai(system_prompt, prompt_text)
        elif active_ai == "anthropic":
            return _call_anthropic(system_prompt, prompt_text)
        elif active_ai == "ollama":
            return _call_ollama(system_prompt, prompt_text)
        else:
            return "Error: Unknown ACTIVE_AI in .env"
    except Exception as e:
        return f"AI API Error ({active_ai}): {str(e)}"

def _call_gemini(system_prompt, prompt_text):
    from google import genai
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key or api_key == 'your_google_gemini_api_key_here': 
        return "GEMINI_API_KEY not set in .env"
    
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model='gemini-2.5-pro',
        contents=f"{system_prompt}\n\nUser Request: {prompt_text}"
    )
    return response.text

def _call_openai(system_prompt, prompt_text):
    from openai import OpenAI
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key or api_key == 'your_openai_api_key_here': 
        return "OPENAI_API_KEY not set in .env"
    
    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt_text}
        ]
    )
    return response.choices[0].message.content

def _call_anthropic(system_prompt, prompt_text):
    import anthropic
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or api_key == 'your_anthropic_api_key_here': 
        return "ANTHROPIC_API_KEY not set in .env"
    
    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        system=system_prompt,
        messages=[
            {"role": "user", "content": prompt_text}
        ]
    )
    return response.content[0].text

def extract_action(response_text):
    """Parses the JSON block at the end of the AI response."""
    try:
        if "```json" in response_text:
            json_str = response_text.split("```json")[-1].split("```")[0].strip()
            return json.loads(json_str)
    except Exception:
        pass
    return {}

def extract_command(response_text):
    action = extract_action(response_text)
    return action.get("command")

def _call_ollama(system_prompt, prompt_text):
    import requests
    ollama_url = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
    ollama_model = os.environ.get("OLLAMA_MODEL", "llama3")
    
    try:
        response = requests.post(ollama_url, json={
            "model": ollama_model,
            "system": system_prompt,
            "prompt": prompt_text,
            "stream": False
        })
        response.raise_for_status()
        return response.json().get("response", "")
    except Exception as e:
        return f"Error connecting to Ollama: {str(e)}. Make sure Ollama is running and the model '{ollama_model}' is pulled."
