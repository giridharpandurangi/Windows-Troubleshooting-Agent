import os
import threading
import customtkinter as ctk
import subprocess
from dotenv import load_dotenv, set_key
import re
import json
import sys
from duckduckgo_search import DDGS

def get_env_path():
    if getattr(sys, 'frozen', False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, ".env")

# Import backend functions
from ai_handler import analyze_with_ai_agentic, extract_action
from windows_utils import run_suggested_command

# Initialize theme
ctk.set_appearance_mode("System")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Windows AI Troubleshooter")
        self.geometry("900x600")
        
        # Configure grid layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        self.create_sidebar()
        self.create_troubleshoot_frame()
        self.create_settings_frame()
        self.create_ollama_frame()
        self.create_installer_frame()
        
        # Load env early
        load_dotenv(get_env_path(), override=True)
        
        # Select default frame
        self.select_frame_by_name("troubleshoot")
        
        # State variables for agentic loop
        self.agent_thread = None
        self.agent_stop_event = threading.Event()
        self.user_input_event = threading.Event()
        self.user_input_value = None
        self.history = ""
        self.executed_commands = []

    def create_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=200, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(5, weight=1)
        
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="AI Troubleshooter", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        self.btn_troubleshoot = ctk.CTkButton(self.sidebar_frame, text="Troubleshoot", command=lambda: self.select_frame_by_name("troubleshoot"))
        self.btn_troubleshoot.grid(row=1, column=0, padx=20, pady=10)
        
        self.btn_settings = ctk.CTkButton(self.sidebar_frame, text="Settings", command=lambda: self.select_frame_by_name("settings"))
        self.btn_settings.grid(row=2, column=0, padx=20, pady=10)
        
        self.btn_ollama = ctk.CTkButton(self.sidebar_frame, text="Ollama Manager", command=lambda: self.select_frame_by_name("ollama"))
        self.btn_ollama.grid(row=3, column=0, padx=20, pady=10)
        
        self.btn_installer = ctk.CTkButton(self.sidebar_frame, text="Bulk Installer", command=lambda: self.select_frame_by_name("installer"))
        self.btn_installer.grid(row=4, column=0, padx=20, pady=10)

    def select_frame_by_name(self, name):
        self.btn_troubleshoot.configure(fg_color=("gray75", "gray25") if name == "troubleshoot" else "transparent")
        self.btn_settings.configure(fg_color=("gray75", "gray25") if name == "settings" else "transparent")
        self.btn_ollama.configure(fg_color=("gray75", "gray25") if name == "ollama" else "transparent")
        self.btn_installer.configure(fg_color=("gray75", "gray25") if name == "installer" else "transparent")
        
        if name == "troubleshoot":
            self.troubleshoot_frame.grid(row=0, column=1, sticky="nsew")
        else:
            self.troubleshoot_frame.grid_forget()
            
        if name == "settings":
            self.settings_frame.grid(row=0, column=1, sticky="nsew")
            self.load_settings()
        else:
            self.settings_frame.grid_forget()
            
        if name == "ollama":
            self.ollama_frame.grid(row=0, column=1, sticky="nsew")
        else:
            self.ollama_frame.grid_forget()
            
        if name == "installer":
            self.installer_frame.grid(row=0, column=1, sticky="nsew")
        else:
            self.installer_frame.grid_forget()

    # ================= TROUBLESHOOT FRAME =================
    def create_troubleshoot_frame(self):
        self.troubleshoot_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.troubleshoot_frame.grid_columnconfigure(0, weight=1)
        self.troubleshoot_frame.grid_rowconfigure(0, weight=1)
        
        # Chat log
        self.chat_textbox = ctk.CTkTextbox(self.troubleshoot_frame, wrap="word", font=ctk.CTkFont(size=13))
        self.chat_textbox.grid(row=0, column=0, padx=20, pady=(20, 0), sticky="nsew")
        self.chat_textbox.insert("0.0", "Welcome to the Windows AI Troubleshooter!\nType your issue below to begin an investigation.\n\n")
        self.chat_textbox.configure(state="disabled")
        
        # Action Buttons (hidden by default)
        self.action_frame = ctk.CTkFrame(self.troubleshoot_frame, fg_color="transparent")
        self.action_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        self.btn_yes = ctk.CTkButton(self.action_frame, text="Yes / Run", fg_color="green", hover_color="darkgreen", command=lambda: self.submit_choice('y'))
        self.btn_no = ctk.CTkButton(self.action_frame, text="No / Deny", fg_color="red", hover_color="darkred", command=lambda: self.submit_choice('n'))
        self.btn_cancel = ctk.CTkButton(self.action_frame, text="Cancel Investigation", fg_color="gray", command=lambda: self.submit_choice('cancel'))
        
        # Input Area
        self.input_frame = ctk.CTkFrame(self.troubleshoot_frame, fg_color="transparent")
        self.input_frame.grid(row=2, column=0, padx=20, pady=(0, 20), sticky="ew")
        self.input_frame.grid_columnconfigure(0, weight=1)
        
        self.entry_box = ctk.CTkEntry(self.input_frame, placeholder_text="Type your issue or reply here...")
        self.entry_box.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        self.entry_box.bind("<Return>", lambda event: self.send_message())
        
        self.btn_send = ctk.CTkButton(self.input_frame, text="Send", command=self.send_message, width=80)
        self.btn_send.grid(row=0, column=1)
        
        self.btn_stop = ctk.CTkButton(self.input_frame, text="Stop", fg_color="red", hover_color="darkred", command=self.stop_investigation, width=80)
        self.btn_stop.grid(row=0, column=2, padx=(10, 0))
        
        self.btn_export = ctk.CTkButton(self.input_frame, text="Export Script", fg_color="purple", hover_color="#6A1B9A", command=self.export_history, width=100)
        self.btn_export.grid(row=0, column=3, padx=(10, 0))
        
    def append_chat(self, text):
        self.chat_textbox.configure(state="normal")
        self.chat_textbox.insert("end", text + "\n")
        self.chat_textbox.see("end")
        self.chat_textbox.configure(state="disabled")
        
    def show_action_buttons(self, show=True):
        if show:
            self.btn_yes.pack(side="left", padx=5, expand=True, fill="x")
            self.btn_no.pack(side="left", padx=5, expand=True, fill="x")
            self.btn_cancel.pack(side="left", padx=5, expand=True, fill="x")
        else:
            self.btn_yes.pack_forget()
            self.btn_no.pack_forget()
            self.btn_cancel.pack_forget()
            
    def submit_choice(self, choice):
        self.user_input_value = choice
        self.show_action_buttons(False)
        self.user_input_event.set()
        
    def stop_investigation(self):
        if self.agent_thread and self.agent_thread.is_alive():
            self.append_chat("\n[System]: Stopping investigation...")
            self.agent_stop_event.set()
            self.user_input_value = 'cancel'
            self.user_input_event.set()
        
    def export_history(self):
        if not self.executed_commands:
            self.append_chat("\n[System]: No commands have been executed yet to export.")
            return
        
        filepath = ctk.filedialog.asksaveasfilename(defaultextension=".ps1", filetypes=[("PowerShell Script", "*.ps1"), ("Batch File", "*.bat"), ("Text File", "*.txt")], title="Save Command History")
        if filepath:
            try:
                with open(filepath, "w") as f:
                    f.write("# Windows AI Troubleshooter - Exported History\n")
                    f.write("# Run this script as Administrator to apply the same fixes.\\n\\n")
                    for cmd in self.executed_commands:
                        f.write(f"{cmd}\\n")
                self.append_chat(f"\\n[System]: Successfully exported {len(self.executed_commands)} commands to {filepath}")
            except Exception as e:
                self.append_chat(f"\\n[System Error]: Failed to save file: {str(e)}")
        
    def send_message(self):
        text = self.entry_box.get().strip()
        if not text: return
        self.entry_box.delete(0, "end")
        
        if self.user_input_event.is_set() == False and self.agent_thread and self.agent_thread.is_alive():
            # If waiting for user text input
            self.append_chat(f"\n[You]: {text}")
            self.user_input_value = text
            self.user_input_event.set()
        else:
            # Start new investigation
            if self.agent_thread and self.agent_thread.is_alive():
                self.append_chat("\n[System]: Stopping previous investigation...")
                self.agent_stop_event.set()
                self.agent_thread.join(timeout=1.0)
                
            self.append_chat(f"\n[You]: {text}")
            self.history = f"User Request: {text}\n"
            
            self.agent_stop_event.clear()
            self.user_input_event.clear()
            
            self.agent_thread = threading.Thread(target=self.agentic_loop, daemon=True)
            self.agent_thread.start()

    def agentic_loop(self):
        max_steps = 15
        step = 0
        
        while step < max_steps and not self.agent_stop_event.is_set():
            self.after(0, lambda s=step: self.append_chat(f"\n[Step {s+1}/{max_steps}] AI is thinking..."))
            
            # Run AI call (this blocks the thread, which is why we use a thread)
            response = analyze_with_ai_agentic(self.history)
            
            if self.agent_stop_event.is_set(): break
            
            action = extract_action(response)
            clean_response = re.sub(r'```json.*?```', '', response, flags=re.DOTALL).strip()
            
            if clean_response:
                self.after(0, lambda r=clean_response: self.append_chat(f"\n[AI]: {r}"))
                self.history += f"\nAI Thought: {clean_response}\n"
                
                if "AI API Error" in clean_response or "Error connecting" in clean_response:
                    self.after(0, lambda: self.append_chat("\n[System Error]: The AI API returned a critical error. Halting investigation to prevent a loop."))
                    break
                
            if not action:
                self.history += "\nSystem: You did not provide a valid JSON block. You MUST end with {\"command\":...}, {\"ask_user\":...}, or {\"done\":...}.\n"
                step += 1
                continue
                
            if "command" in action:
                command = action["command"]
                self.after(0, lambda c=command: self.append_chat(f"\n[!] AI wants to run:\n{c}\n\nAwaiting your approval..."))
                
                # Wait for GUI button press
                self.user_input_event.clear()
                self.after(0, lambda: self.show_action_buttons(True))
                self.user_input_event.wait()
                if self.agent_stop_event.is_set(): break
                
                choice = self.user_input_value
                if choice == 'y':
                    self.executed_commands.append(command)
                    self.after(0, lambda: self.append_chat("[*] Executing command..."))
                    result = run_suggested_command(command)
                    output = result['stdout'] if result['success'] else result['stderr']
                    if len(output) > 2000: output = output[:2000] + "\n...[TRUNCATED]"
                    if not output.strip(): output = "[Command executed successfully with no output]"
                    
                    self.after(0, lambda o=output: self.append_chat(f"Result:\n{o[:500]}..." + ("" if len(o) <= 500 else " (truncated)")))
                    self.history += f"\nCommand Executed: {command}\nCommand Output:\n{output}\n"
                elif choice == 'cancel':
                    self.after(0, lambda: self.append_chat("[*] Investigation cancelled by user."))
                    break
                else:
                    self.after(0, lambda: self.append_chat("[*] Command denied. Telling AI..."))
                    self.history += f"\nCommand Executed: {command}\nCommand Output: USER DENIED EXECUTION. Try a different approach.\n"
                    
            elif "ask_user" in action:
                self.after(0, lambda q=action['ask_user']: self.append_chat(f"\n[AI Question]: {q}\n(Please type your reply in the text box below)"))
                
                # Wait for text input
                self.user_input_event.clear()
                self.user_input_event.wait()
                if self.agent_stop_event.is_set(): break
                
                user_reply = self.user_input_value
                self.history += f"\nAI Asked: {action['ask_user']}\nUser Replied: {user_reply}\n"
                
            elif "search_web" in action:
                query = action["search_web"]
                self.after(0, lambda q=query: self.append_chat(f"\n[!] Searching Web for: {q}..."))
                try:
                    results = DDGS().text(query, max_results=3)
                    res_str = json.dumps(results, indent=2)
                    self.history += f"\nWeb Search Results for '{query}':\n{res_str}\n"
                    self.after(0, lambda: self.append_chat("[*] Search complete. Analyzing results..."))
                except Exception as e:
                    self.history += f"\nWeb Search Error: {str(e)}\n"
                    self.after(0, lambda: self.append_chat(f"[*] Search failed: {str(e)}"))
                
                
            elif "done" in action:
                self.after(0, lambda d=action['done']: self.append_chat(f"\n[+] Investigation complete:\n{d}"))
                break
                
            step += 1
            if step >= max_steps:
                self.after(0, lambda m=max_steps: self.append_chat(f"\n[!] Reached maximum of {m} steps. Do you want to grant 5 more steps? (Click Yes to extend, No to stop)"))
                
                self.user_input_event.clear()
                self.after(0, lambda: self.show_action_buttons(True))
                self.user_input_event.wait()
                if self.agent_stop_event.is_set(): break
                
                if self.user_input_value == 'y':
                    max_steps += 5
                    self.after(0, lambda m=max_steps: self.append_chat(f"[*] Step limit increased to {m}."))
                else:
                    self.after(0, lambda: self.append_chat("[-] Stopping investigation."))
                    break

    # ================= BULK INSTALLER FRAME =================
    def create_installer_frame(self):
        self.installer_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        
        ctk.CTkLabel(self.installer_frame, text="Bulk Software Installer", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(20, 10))
        ctk.CTkLabel(self.installer_frame, text="Select a folder containing .exe or .msi installers. It will try to install them silently.").pack(pady=(0,20))
        
        btn_frame = ctk.CTkFrame(self.installer_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20)
        
        self.lbl_folder = ctk.CTkLabel(btn_frame, text="No folder selected", text_color="gray")
        self.lbl_folder.pack(side="left", padx=10)
        
        ctk.CTkButton(btn_frame, text="Select Folder", command=self.select_install_folder).pack(side="right")
        
        self.install_log = ctk.CTkTextbox(self.installer_frame, wrap="word", height=250)
        self.install_log.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.btn_install_all = ctk.CTkButton(self.installer_frame, text="Install All", fg_color="green", state="disabled", command=self.start_bulk_install)
        self.btn_install_all.pack(pady=(0, 20))
        
        self.install_folder_path = None
        self.install_files = []

    def select_install_folder(self):
        folder = ctk.filedialog.askdirectory(title="Select Folder with Installers")
        if folder:
            self.install_folder_path = folder
            self.lbl_folder.configure(text=folder, text_color=("white", "white"))
            
            # Scan for files
            self.install_files = []
            for f in os.listdir(folder):
                if f.lower().endswith(".exe") or f.lower().endswith(".msi"):
                    self.install_files.append(f)
                    
            self.install_log.delete("0.0", "end")
            if self.install_files:
                self.install_log.insert("end", f"Found {len(self.install_files)} installers:\\n")
                for f in self.install_files:
                    self.install_log.insert("end", f"- {f}\\n")
                self.btn_install_all.configure(state="normal")
            else:
                self.install_log.insert("end", "No .exe or .msi files found in the selected folder.")
                self.btn_install_all.configure(state="disabled")

    def start_bulk_install(self):
        if not self.install_files or not self.install_folder_path: return
        self.btn_install_all.configure(state="disabled")
        threading.Thread(target=self._bulk_install_thread, daemon=True).start()
        
    def _bulk_install_thread(self):
        self.install_log.insert("end", "\\n--- Starting Bulk Installation ---\\n")
        self.install_log.see("end")
        
        for file in self.install_files:
            filepath = os.path.join(self.install_folder_path, file)
            self.install_log.insert("end", f"\\nInstalling: {file}\\n")
            self.install_log.see("end")
            
            try:
                if file.lower().endswith(".msi"):
                    cmd = f'msiexec.exe /i "{filepath}" /qn /norestart'
                    subprocess.run(cmd, shell=True, check=True)
                else:
                    cmd = f'Start-Process -FilePath "{filepath}" -ArgumentList "/S","/VERYSILENT","/quiet","/norestart" -Wait'
                    subprocess.run(["powershell", "-Command", cmd], check=True)
                    
                self.install_log.insert("end", f"Success: {file}\\n")
            except Exception as e:
                self.install_log.insert("end", f"Error/User Cancelled {file}: {str(e)}\\n")
            self.install_log.see("end")
            
        self.install_log.insert("end", "\\n--- Bulk Installation Complete ---\\n")
        self.install_log.see("end")
        self.after(0, lambda: self.btn_install_all.configure(state="normal"))

    # ================= SETTINGS FRAME =================
    def create_settings_frame(self):
        self.settings_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        
        ctk.CTkLabel(self.settings_frame, text="Configuration Settings", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(20, 10))
        
        # Active AI
        ctk.CTkLabel(self.settings_frame, text="Active AI Provider:").pack(anchor="w", padx=20)
        self.active_ai_var = ctk.StringVar(value="gemini")
        self.combo_ai = ctk.CTkComboBox(self.settings_frame, variable=self.active_ai_var, values=["gemini", "openai", "anthropic", "ollama"])
        self.combo_ai.pack(fill="x", padx=20, pady=(0, 15))
        
        # API Keys
        ctk.CTkLabel(self.settings_frame, text="Gemini API Key:").pack(anchor="w", padx=20)
        self.gemini_key = ctk.CTkEntry(self.settings_frame)
        self.gemini_key.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(self.settings_frame, text="OpenAI API Key:").pack(anchor="w", padx=20)
        self.openai_key = ctk.CTkEntry(self.settings_frame)
        self.openai_key.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(self.settings_frame, text="Anthropic API Key:").pack(anchor="w", padx=20)
        self.anthropic_key = ctk.CTkEntry(self.settings_frame)
        self.anthropic_key.pack(fill="x", padx=20, pady=(0, 10))
        
        # Ollama settings
        ctk.CTkLabel(self.settings_frame, text="Ollama Model (e.g., llama3):").pack(anchor="w", padx=20)
        self.ollama_model = ctk.CTkEntry(self.settings_frame)
        self.ollama_model.pack(fill="x", padx=20, pady=(0, 10))
        
        ctk.CTkLabel(self.settings_frame, text="Ollama URL:").pack(anchor="w", padx=20)
        self.ollama_url = ctk.CTkEntry(self.settings_frame)
        self.ollama_url.pack(fill="x", padx=20, pady=(0, 20))
        
        self.btn_save = ctk.CTkButton(self.settings_frame, text="Save Settings", command=self.save_settings)
        self.btn_save.pack(pady=10)
        
        self.lbl_save_status = ctk.CTkLabel(self.settings_frame, text="")
        self.lbl_save_status.pack()

    def load_settings(self):
        env_path = get_env_path()
        load_dotenv(env_path, override=True)
        self.active_ai_var.set(os.environ.get("ACTIVE_AI", "gemini"))
        
        self.gemini_key.delete(0, "end")
        self.gemini_key.insert(0, os.environ.get("GEMINI_API_KEY", ""))
        
        self.openai_key.delete(0, "end")
        self.openai_key.insert(0, os.environ.get("OPENAI_API_KEY", ""))
        
        self.anthropic_key.delete(0, "end")
        self.anthropic_key.insert(0, os.environ.get("ANTHROPIC_API_KEY", ""))
        
        self.ollama_model.delete(0, "end")
        self.ollama_model.insert(0, os.environ.get("OLLAMA_MODEL", "llama3"))
        
        self.ollama_url.delete(0, "end")
        self.ollama_url.insert(0, os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate"))
        
    def save_settings(self):
        env_path = get_env_path()
        if not os.path.exists(env_path):
            with open(env_path, "w") as f: f.write("")
            
        set_key(env_path, "ACTIVE_AI", self.active_ai_var.get())
        set_key(env_path, "GEMINI_API_KEY", self.gemini_key.get())
        set_key(env_path, "OPENAI_API_KEY", self.openai_key.get())
        set_key(env_path, "ANTHROPIC_API_KEY", self.anthropic_key.get())
        set_key(env_path, "OLLAMA_MODEL", self.ollama_model.get())
        set_key(env_path, "OLLAMA_URL", self.ollama_url.get())
        
        load_dotenv(override=True)
        self.lbl_save_status.configure(text="Settings saved successfully!", text_color="green")
        self.after(3000, lambda: self.lbl_save_status.configure(text=""))

    # ================= OLLAMA MANAGER FRAME =================
    def create_ollama_frame(self):
        self.ollama_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        
        ctk.CTkLabel(self.ollama_frame, text="Ollama Manager", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(20, 10))
        
        self.ollama_status_lbl = ctk.CTkLabel(self.ollama_frame, text="Status: Unknown", font=ctk.CTkFont(weight="bold"))
        self.ollama_status_lbl.pack(pady=10)
        
        ctk.CTkButton(self.ollama_frame, text="Check Ollama Status", command=self.check_ollama).pack(pady=10)
        
        ctk.CTkFrame(self.ollama_frame, height=2, fg_color="gray50").pack(fill="x", padx=20, pady=20)
        
        ctk.CTkLabel(self.ollama_frame, text="Step 1: Install Ollama").pack()
        ctk.CTkButton(self.ollama_frame, text="Download & Install Ollama", command=self.install_ollama).pack(pady=10)
        
        ctk.CTkLabel(self.ollama_frame, text="Step 2: Pull Model").pack(pady=(20,0))
        self.pull_model_entry = ctk.CTkEntry(self.ollama_frame, placeholder_text="Model name (e.g. llama3)")
        self.pull_model_entry.pack(pady=5)
        self.pull_model_entry.insert(0, "llama3")
        ctk.CTkButton(self.ollama_frame, text="Pull Model", command=self.pull_ollama_model).pack(pady=5)
        
        self.ollama_log = ctk.CTkTextbox(self.ollama_frame, height=150)
        self.ollama_log.pack(fill="x", padx=20, pady=20)

    def log_ollama(self, text):
        self.ollama_log.insert("end", text + "\n")
        self.ollama_log.see("end")

    def check_ollama(self):
        try:
            import requests
            res = requests.get("http://localhost:11434/")
            if res.status_code == 200:
                self.ollama_status_lbl.configure(text="Status: Running", text_color="green")
                self.log_ollama("Ollama is running.")
            else:
                self.ollama_status_lbl.configure(text="Status: Stopped / Error", text_color="red")
        except Exception:
            self.ollama_status_lbl.configure(text="Status: Not Running / Not Installed", text_color="red")
            self.log_ollama("Could not connect to Ollama. It may not be installed or running.")

    def install_ollama(self):
        self.log_ollama("Starting Ollama installation... (Requires Admin privileges)")
        # PowerShell script to download and install Ollama silently with admin elevation
        ps_script = '''
        Write-Host "Downloading Ollama installer..."
        Invoke-WebRequest -Uri "https://ollama.com/download/OllamaSetup.exe" -OutFile "$env:TEMP\\OllamaSetup.exe"
        Write-Host "Installing Ollama (This will trigger a UAC Admin prompt)..."
        Start-Process -FilePath "$env:TEMP\\OllamaSetup.exe" -ArgumentList "/SILENT" -Wait -Verb RunAs
        Write-Host "Installation Complete!"
        '''
        threading.Thread(target=self._run_ps_script, args=(ps_script,), daemon=True).start()

    def pull_ollama_model(self):
        model = self.pull_model_entry.get().strip()
        if not model: return
        self.log_ollama(f"Pulling model '{model}'... This may take a while.")
        
        # Run in thread
        def task():
            try:
                # ollama pull is a blocking command
                process = subprocess.Popen(["ollama", "pull", model], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in process.stdout:
                    self.after(0, lambda l=line: self.log_ollama(l.strip()))
                process.wait()
                self.after(0, lambda: self.log_ollama(f"Finished pulling {model}."))
            except Exception as e:
                self.after(0, lambda: self.log_ollama(f"Error pulling model: {str(e)}"))
                
        threading.Thread(target=task, daemon=True).start()

    def _run_ps_script(self, script):
        try:
            process = subprocess.Popen(["powershell", "-Command", script], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            for line in process.stdout:
                self.after(0, lambda l=line: self.log_ollama(l.strip()))
            process.wait()
        except Exception as e:
            self.after(0, lambda: self.log_ollama(f"Error executing script: {str(e)}"))

if __name__ == "__main__":
    app = App()
    app.mainloop()
