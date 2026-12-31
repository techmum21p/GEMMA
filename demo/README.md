# GEMMA demos

## Recorded demo (static, for Vercel)
Replays saved outputs for sample patients. No model or server runs.

    python demo/build_demo.py          # writes demo/public/
    # publishes publicly: copy demo/public/ to a folder named gemma-demo outside the repo, then
    vercel link --project gemma-demo --scope ai4good && vercel deploy --prod --scope ai4good

Live: https://gemma-demo.vercel.app

To record again (Ollama running), from `backend/`:

    rm -f demo.db
    DATABASE_URL=sqlite+aiosqlite:///./demo.db .venv/bin/python -m uvicorn main:app --port 8001
    # in a second terminal, from the repo root
    backend/.venv/bin/python demo/record.py

## Live app in a container
Ollama runs on the host; only the app is containerized.

    docker compose up -d --build       # then open http://localhost:8000
    docker compose down                # stop (add -v to erase patient data)
