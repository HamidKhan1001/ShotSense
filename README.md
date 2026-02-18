# ShotSense 🎬
A local, free cinematography + editing copilot for event coverage.

## Features
- Angles & coverage plan (lens, camera height, movement, lighting)
- Editing blueprint (beats, pacing, transitions, color, audio)
- “What to shoot next” on-set prompts
- Runs locally using GGUF models (llama.cpp) + Streamlit UI

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m streamlit run app.py
