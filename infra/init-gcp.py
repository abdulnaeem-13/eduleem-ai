"""Bootstrap Cloud SQL tables and course vectors through a Cloud SQL Auth Proxy."""
import argparse
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"backend"))
from cloud_secrets import load_secrets

parser = argparse.ArgumentParser()
parser.add_argument("--seed",action="store_true",help="Generate paid Vertex AI embeddings for starter notes.")
args = parser.parse_args()
load_secrets()
if not os.getenv("DATABASE_URL"):
    parser.error("Set DATABASE_URL or DATABASE_URL_SECRET for the target PostgreSQL database.")
from storage import init
init()
if args.seed:
    from learning import CURRICULUM, seed_for
    from gcp import write_chunks
    for course in CURRICULUM:
        write_chunks(seed_for(course))
print("Cloud SQL schema ready." + (" Course vectors indexed." if args.seed else ""))
