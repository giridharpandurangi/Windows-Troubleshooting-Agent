import os
import shutil
import subprocess
import json

def clean_temp_folders():
    """Cleans %TEMP% and C:\\Windows\\Temp folders, ignoring files in use."""
    temp_folders = [
        os.environ.get('TEMP'),
        r"C:\Windows\Temp"
    ]
    
    cleaned_count = 0
    failed_count = 0
    
    for folder in temp_folders:
        if not folder or not os.path.exists(folder):
            continue
            
        print(f"Cleaning: {folder}")
        for item in os.listdir(folder):
            item_path = os.path.join(folder, item)
            try:
                if os.path.isfile(item_path) or os.path.islink(item_path):
                    os.unlink(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
                cleaned_count += 1
            except Exception:
                # Typically fails due to "file in use" (PermissionError/OSError)
                failed_count += 1
                
    return cleaned_count, failed_count

def get_recent_errors(count=5):
    """Fetches recent critical/error events from Windows Application and System logs using PowerShell."""
    
    # PowerShell script to get errors from the last 24 hours, limited to 'count'
    ps_script = f"""
    $events = Get-WinEvent -FilterHashtable @{{LogName='System','Application'; Level=1,2,3; StartTime=(Get-Date).AddDays(-1)}} -MaxEvents {count} -ErrorAction SilentlyContinue
    $results = @()
    foreach ($event in $events) {{
        $results += [PSCustomObject]@{{
            TimeCreated = $event.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')
            LogName = $event.LogName
            ProviderName = $event.ProviderName
            Id = $event.Id
            LevelDisplayName = $event.LevelDisplayName
            Message = $event.Message
        }}
    }}
    $results | ConvertTo-Json -Compress
    """
    
    try:
        result = subprocess.run(
            ["powershell", "-Command", ps_script], 
            capture_output=True, 
            text=True, 
            check=True
        )
        
        output = result.stdout.strip()
        if not output:
            return []
            
        logs = json.loads(output)
        if isinstance(logs, dict): # if only 1 event, PS ConvertTo-Json returns a dict instead of list
            logs = [logs]
            
        return logs
    except subprocess.CalledProcessError as e:
        print(f"Error fetching logs: {e.stderr}")
        return []
    except json.JSONDecodeError:
        print("Error parsing Windows logs output.")
        return []

def run_suggested_command(command):
    """Runs a suggested command after user approval."""
    try:
        result = subprocess.run(command, shell=True, capture_output=True, text=True)
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e)
        }
