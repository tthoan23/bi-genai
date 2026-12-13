@echo off
rem Mo giao dien chat hoi dap (Streamlit). Can GEMINI_API_KEY va OLIST_SQL_SERVER.
if "%OLIST_SQL_SERVER%"=="" set OLIST_SQL_SERVER=localhost
set PYTHONIOENCODING=utf-8
"%~dp0.venv\Scripts\python.exe" -m streamlit run "%~dp0ai\chat_app.py"
