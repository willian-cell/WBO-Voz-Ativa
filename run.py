import os
import subprocess
import sys

def check_requirements():
    print("[*] Checking for dependencies...")
    try:
        import flask
        import faster_whisper
        import speechbrain
        import torch
    except ImportError:
        print("[!] Missing dependencies. Installing from requirements.txt...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def start_server():
    print("[*] Iniciando WBO tecnologia - Voz Ativa...")
    print("[*] Painel disponível em: http://localhost:5001")
    os.system("python app.py")

if __name__ == "__main__":
    check_requirements()
    start_server()
