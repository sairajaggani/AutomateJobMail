from datetime import datetime

def log_event(message):
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    NameStamp = datetime.now().strftime("%Y%m%d")
    with open(f"logs/logfile{NameStamp}.txt", "a") as file:
        file.write(f"\n \n \n \n [{timestamp}] \n  {message}\n")
       
