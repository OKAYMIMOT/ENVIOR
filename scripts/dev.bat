@echo off
setlocal
set PYTHONPATH=.;apps/control-plane
set DATABASE_URL=sqlite:///./local.db
start "ENVIOR Control Plane" cmd /k ".venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000"
start "ENVIOR Dashboard" cmd /k "cd apps\dashboard && npm run dev -- --host 127.0.0.1 --port 5173"
echo Started Control Plane (http://127.0.0.1:8000/docs) and Dashboard (http://127.0.0.1:5173).
