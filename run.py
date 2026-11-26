"""Run the zero-cost Eduleem demo from its prebuilt frontend."""
import argparse
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.request import urlopen

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--port",type=int,default=8000)
parser.add_argument("--ai-port",type=int,default=8001)
parser.add_argument("--data-dir",type=Path,default=root/"data")
parser.add_argument("--no-demo",action="store_true")
args = parser.parse_args()
dist = root/"frontend"/"dist"
if not (dist/"index.html").exists():
    raise SystemExit("Build the React frontend first: cd frontend, npm ci, npm run build.")
base = dict(os.environ,FRONTEND_DIST=str(dist),DATA_DIR=str(args.data_dir.resolve()),AI_INTERNAL_TOKEN=secrets.token_hex(32),
            AI_SERVICE_URL=f"http://127.0.0.1:{args.ai_port}",DEMO_MODE="0" if args.no_demo else "1")


def start(module,port):
    return subprocess.Popen([sys.executable,"-m","uvicorn",module+":app","--host","127.0.0.1","--port",str(port)],
                            cwd=root/"backend",env=base)


ai, app = None, None
try:
    ai = start("ai_service",args.ai_port)
    for _ in range(50):
        if ai.poll() is not None:
            raise SystemExit("The AI worker could not start.")
        try:
            with urlopen(base["AI_SERVICE_URL"]+"/health/ready",timeout=0.5):
                break
        except OSError:
            time.sleep(.15)
    else:
        raise SystemExit("The AI worker is not ready.")
    print(f"Eduleem AI: http://127.0.0.1:{args.port}",flush=True)
    app = start("api",args.port)
    raise SystemExit(app.wait())
except KeyboardInterrupt:
    pass
finally:
    for child in (app,ai):
        if child and child.poll() is None:
            child.terminate()
            try:
                child.wait(5)
            except subprocess.TimeoutExpired:
                child.kill()

