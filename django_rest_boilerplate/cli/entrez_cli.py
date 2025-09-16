# cli/run_regex.py
import argparse
import json
import os
import shutil
import sys
import logging
from time import sleep, time
from uuid import uuid4

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "simonssolution.settings")
import django
django.setup()

from services.chunker import get_task_match_file
from services.entrez_service import fetch_and_process_stream

# TODO: this is hacky but I'm running out of time
#  Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from models.regex_models import Regex
from dotenv import load_dotenv
from entrez_api.tasks import fetch_and_store_sequence

__version__ = '1.0.0'

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
    stream=sys.stdout
)

# Load environment variables from the CLI .env file
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))


# Determine the Nucleotide ID
try:
    NUCLEOTIDE_ID = int(os.getenv("NUCLEOTIDE_ID_CLI", "224589800"))  # default to 30271926 if not set
except (TypeError, ValueError):
    raise RuntimeError("NUCLEOTIDE_ID_CLI environment variable must be a valid integer")


# Where we are caching
CACHE_DIR = Path(__file__).parent / ".cache" # subdirectory of .cache at this same dir
CACHE_DIR.mkdir(exist_ok=True) # if directory already exists then that's fine
CACHE_FILE = CACHE_DIR / f"sequence_{NUCLEOTIDE_ID}.txt" # where it's cached
CHUNK_SIZE = 1000


def poll_task_result(group_result, task_id: str, poll_interval: float = 1.0, timeout: float = 300.0):
    """
    Wait for all subtasks in the group to finish.
    """
    elapsed = 0.0
    while not group_result.ready() and elapsed < timeout:
        time.sleep(poll_interval)
        elapsed += poll_interval

    if not group_result.ready():
        raise TimeoutError(f"Task {task_id} did not finish within {timeout} seconds")
    return group_result.successful()

def main() -> None:
    parser = argparse.ArgumentParser(description="Apply regex and output matches in a nucleotide sequence.")
    parser.add_argument("-p", "--pattern", required=True, help="Regex pattern to search for")
    parser.add_argument("-o", "--output_file", required=True, type=str, help="File to write output to")
    parser.add_argument("-g", "--global-match", action="store_true", help="Find every match, not just the first")
    parser.add_argument("-f", "--force_overwrite", action="store_true", help="Overwrite output file if it already exists")
    parser.add_argument("-r", "--refresh-cache", action="store_true", help="Refreshes the sequence cache file")
    parser.add_argument("-v", "--verbose", action="store_true", help="increases logging detail")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Prepare regex object
    regex_request = Regex(pattern=args.pattern, global_match=args.global_match)

    # Dispatch fetch + regex tasks
    logging.info("Dispatching Celery tasks for nucleotide sequence...")
    task_id = str(uuid4())
    group_result = fetch_and_process_stream(nucleotide_id=NUCLEOTIDE_ID, regex=regex_request,task_id=task_id)  # Use default NUCLEOTIDE_ID in settings
    logging.info(f"Task dispatched. Task ID: {task_id}")
    print(group_result)
    # Wait for all workers to finish
    logging.info("Waiting for all Celery workers to finish...")
    try:
        poll_task_result(group_result, task_id)
    except TimeoutError as e:
        logging.error(str(e))
        return

    # All workers finished, copy match file to output file
    match_file = get_task_match_file(task_id)
    if not match_file.exists():
        logging.error(f"Match file not found after task completion: {match_file}")
        return

    output_path = Path(args.output_file)
    if not output_path.suffix:
        logging.debug("output file provided has no '.json' suffix, adding it")
        output_path = output_path.with_suffix(".jsonl")

    # Simply copy the match file to the user-specified output
    shutil.copy(match_file, output_path)

    logging.info(f"All matches written to {output_path}")
    logging.info("CLI finished successfully.")



if __name__ == "__main__":
    main()
