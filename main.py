import sys
import re
import colorama
from colorama import Fore, Style
from windows_utils import clean_temp_folders, get_recent_errors, run_suggested_command
from ai_handler import analyze_with_ai, analyze_with_ai_agentic, extract_command, extract_action
from dotenv import load_dotenv

# Initialize colorama for Windows terminal colors
colorama.init(autoreset=True)

def print_header():
    print(Fore.CYAN + Style.BRIGHT + "="*50)
    print(Fore.CYAN + Style.BRIGHT + "       Windows AI Troubleshooter CLI")
    print(Fore.CYAN + Style.BRIGHT + "="*50)
    print("Commands:")
    print(f"  {Fore.YELLOW}scan logs{Style.RESET_ALL}   - Scan recent event logs and diagnose with AI")
    print(f"  {Fore.YELLOW}clean temp{Style.RESET_ALL}  - Clear Windows temporary files")
    print(f"  {Fore.YELLOW}ask <query>{Style.RESET_ALL}         - Ask the AI a general troubleshooting question")
    print(f"  {Fore.YELLOW}investigate <query>{Style.RESET_ALL} - Agentic loop to deeply investigate and fix an issue")
    print(f"  {Fore.YELLOW}exit{Style.RESET_ALL}                - Quit the application")
    print("="*50 + "\n")

def handle_scan_logs():
    print(Fore.CYAN + "[*] Fetching recent critical/error events from Windows...")
    logs = get_recent_errors(count=5)
    
    if not logs:
        print(Fore.GREEN + "[+] No recent critical errors found in Event Logs!")
        return

    print(Fore.YELLOW + f"[*] Found {len(logs)} recent errors. Sending to AI for analysis...")
    print(Fore.CYAN + "-"*50)
    
    response = analyze_with_ai("Analyze these Windows errors and provide a diagnosis and solution.", logs)
    
    clean_response = re.sub(r'```json.*?```', '', response, flags=re.DOTALL).strip()
    if not clean_response: clean_response = "I have a command ready to run."
    
    print(Fore.GREEN + "\n[AI Diagnosis & Solution]:" + Style.RESET_ALL)
    print(clean_response)
    print(Fore.CYAN + "-"*50)
    
    # Check for suggested command
    command = extract_command(response)
    if command:
        print(Fore.RED + Style.BRIGHT + f"\n[!] The AI suggests running this fix: {command}")
        choice = input(Fore.YELLOW + "Do you want to run this command now? (y/n): " + Style.RESET_ALL).strip().lower()
        if choice == 'y':
            print(Fore.CYAN + "[*] Executing command...")
            result = run_suggested_command(command)
            if result['success']:
                print(Fore.GREEN + "[+] Command executed successfully!")
                if result['stdout']:
                    print(result['stdout'])
            else:
                print(Fore.RED + "[-] Command failed:")
                print(result['stderr'])
        else:
            print("[*] Skipping command execution.")

def handle_clean_temp():
    print(Fore.CYAN + "[*] Cleaning temporary files...")
    cleaned, failed = clean_temp_folders()
    print(Fore.GREEN + f"[+] Cleaned {cleaned} items.")
    if failed > 0:
        print(Fore.YELLOW + f"[-] Skipped {failed} items (likely in use).")

def handle_ask(query):
    print(Fore.CYAN + "[*] Asking AI...")
    response = analyze_with_ai(query)
    
    clean_response = re.sub(r'```json.*?```', '', response, flags=re.DOTALL).strip()
    if not clean_response: clean_response = "I have a command ready to run."
    
    print(Fore.GREEN + "\n[AI Response]:" + Style.RESET_ALL)
    print(clean_response)
    print(Fore.CYAN + "-"*50)
    
    command = extract_command(response)
    if command:
        print(Fore.RED + Style.BRIGHT + f"\n[!] The AI suggests running this command: {command}")
        choice = input(Fore.YELLOW + "Do you want to run this command now? (y/n): " + Style.RESET_ALL).strip().lower()
        if choice == 'y':
            print(Fore.CYAN + "[*] Executing command...")
            result = run_suggested_command(command)
            if result['success']:
                print(Fore.GREEN + "[+] Command executed successfully!")
                if result['stdout']:
                    print(result['stdout'])
            else:
                print(Fore.RED + "[-] Command failed:")
                print(result['stderr'])
        else:
            print("[*] Skipping command execution.")

def handle_investigate(query):
    print(Fore.CYAN + f"[*] Starting investigation: {query}")
    history = f"User Request: {query}\n"
    
    max_steps = 15
    step = 0
    
    while step < max_steps:
        print(Fore.YELLOW + f"\n[Step {step+1}/{max_steps}] AI is thinking...")
        response = analyze_with_ai_agentic(history)
        
        action = extract_action(response)
        clean_response = re.sub(r'```json.*?```', '', response, flags=re.DOTALL).strip()
        
        if clean_response:
            print(Fore.GREEN + f"[AI]: {clean_response}" + Style.RESET_ALL)
            history += f"\nAI Thought: {clean_response}\n"
            
        if not action:
            history += "\nSystem: You did not provide a valid JSON block. You MUST end with {\"command\":...}, {\"ask_user\":...}, or {\"done\":...}.\n"
            # Don't increment step for syntax errors so it can try again
            continue
            
        if "command" in action:
            command = action["command"]
            print(Fore.RED + Style.BRIGHT + f"[!] AI wants to run: {command}")
            choice = input(Fore.YELLOW + "Run this? (y/n/cancel): " + Style.RESET_ALL).strip().lower()
            
            if choice == 'y':
                print(Fore.CYAN + "[*] Executing...")
                result = run_suggested_command(command)
                
                output = result['stdout'] if result['success'] else result['stderr']
                if len(output) > 2000: output = output[:2000] + "\n...[TRUNCATED]"
                if not output.strip(): output = "[Command executed successfully with no output]"
                
                print(Fore.WHITE + f"Result:\n{output[:500]}..." + ("" if len(output) <= 500 else " (truncated)"))
                history += f"\nCommand Executed: {command}\nCommand Output:\n{output}\n"
            elif choice == 'cancel':
                print("[*] Investigation cancelled.")
                break
            else:
                print(Fore.YELLOW + "[*] Command denied. Telling AI..." + Style.RESET_ALL)
                history += f"\nCommand Executed: {command}\nCommand Output: USER DENIED EXECUTION. Try a different approach.\n"
                
        elif "ask_user" in action:
            print(Fore.MAGENTA + Style.BRIGHT + f"[AI Question]: {action['ask_user']}")
            user_reply = input(Fore.YELLOW + "Your reply: " + Style.RESET_ALL).strip()
            history += f"\nAI Asked: {action['ask_user']}\nUser Replied: {user_reply}\n"
            
        elif "done" in action:
            print(Fore.GREEN + f"[+] Investigation complete: {action['done']}" + Style.RESET_ALL)
            break
            
        step += 1
        
        if step >= max_steps:
            print(Fore.RED + Style.BRIGHT + f"\n[!] Reached maximum of {max_steps} steps.")
            extend = input(Fore.YELLOW + "Do you want to grant 5 more steps? (y/n): " + Style.RESET_ALL).strip().lower()
            if extend == 'y':
                max_steps += 5
                print(Fore.CYAN + f"[*] Step limit increased to {max_steps}.")
            else:
                print(Fore.RED + "[-] Stopping investigation." + Style.RESET_ALL)
                break

def main():
    load_dotenv()
    print_header()
    
    while True:
        try:
            cmd = input(Fore.WHITE + Style.BRIGHT + "troubleshooter> " + Style.RESET_ALL).strip()
            
            if not cmd:
                continue
                
            if cmd.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
                
            elif cmd.lower() == 'scan logs':
                handle_scan_logs()
                
            elif cmd.lower() == 'clean temp':
                handle_clean_temp()
                
            elif cmd.lower().startswith('ask '):
                query = cmd[4:].strip()
                if query:
                    handle_ask(query)
                else:
                    print(Fore.RED + "[-] Please provide a question after 'ask'.")
                    
            elif cmd.lower().startswith('investigate '):
                query = cmd[12:].strip()
                if query:
                    handle_investigate(query)
                else:
                    print(Fore.RED + "[-] Please provide an issue to investigate.")
                    
            else:
                print(Fore.RED + "[-] Unknown command. Available: scan logs, clean temp, ask <query>, investigate <query>, exit")
                
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(Fore.RED + f"[-] An error occurred: {e}")

if __name__ == "__main__":
    main()
