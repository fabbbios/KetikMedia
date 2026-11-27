@echo off
rem Klik dua kali untuk menjalankan aplikasi (Windows). Pastikan MySQL XAMPP sudah Start.
cd /d "%~dp0"
if not exist .venv (
  echo Membuat lingkungan Python pertama kali...
  python -m venv .venv
  call .venv\Scripts\activate
  pip install -r requirements.txt
) else (
  call .venv\Scripts\activate
)
python serve.py
pause
