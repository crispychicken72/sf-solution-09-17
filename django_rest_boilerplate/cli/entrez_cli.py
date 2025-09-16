# cli/run_regex.py
import argparse
import json
import os
import sys
import logging
from pathlib import Path

from models.regex_models import Regex
from services.entrez_service import fetch_nucleotide_sequence, find_matches
from dotenv import load_dotenv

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


def load_sequence(refresh_cache: bool = False) -> str:
    #Load nucleotide sequence from cache or fetch from API if not in cache and set cache.
    if not refresh_cache and CACHE_FILE.exists():
        logging.debug("Reading nucleotide sequence from cache")
        return CACHE_FILE.read_text()

    # Fetch from API
    try:
        logging.debug("Fetching nucleotide sequence from API")
        sequence = fetch_nucleotide_sequence(nucleotide_id=NUCLEOTIDE_ID)
    except Exception as e: # catches the subclasses we defined for entrez as well
        logging.error(f"Error fetching nucleotide sequence: {e}")
        sys.exit(1)

    # Save to cache filee
    CACHE_FILE.write_text(sequence)
    logging.debug(f"Cached nucleotide sequence at {CACHE_FILE}")
    return sequence


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply regex and output matches in a nucleotide sequence.")
    parser.add_argument("-p", "pattern", help="Regex pattern to search for")
    parser.add_argument("-g", "--global-match", action="store_true", help="Find every match, not just the first")
    parser.add_argument("-o", "--output_file", type=str, help="File to write output to")
    parser.add_argument("-f", "--force_overwrite", action="store_true", help="Overwrite output file if it already exists")
    parser.add_argument("-r", "--refresh-cache", action="store_true", help="Refreshes the sequence cache file")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="increases logging detail")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    regex_pattern = args.pattern
    logging.debug("loading sequence string")
    sequence = load_sequence(refresh_cache=args.refresh_cache)

    # Map to our Regex Object
    regex_request = Regex(
        pattern=regex_pattern,
        global_match=args.global_match,
    )
    # Find regex matches
    logging.debug("checking regex pattern against sequence string")
    matches = find_matches(sequence, regex_request)

    if not matches:
        logging.info("No matches found.")
        return

    # output file logic
    path: Path | None = None
    if args.output_file:
        path = Path(args.output_file)
        if not path.suffix:
            logging.debug("output file provided has no '.json' suffix, adding it")
            path = path.with_suffix(".json")

        # if they didn't provide flag to overwrite output
        if path.exists() and not args.force_overwrite:
            logging.error(f"Output file {path} already exists. Use --force to overwrite.")
            sys.exit(1)

    # how we will be outputing the result
    # I chose to output in JSON in case a subsequent tooling is developed to take it as input
    result_obj = {
        "match_count": len(matches),
        "matches": matches,
    }
    logging.info(f"Found {len(matches)} matches:")

    if args.output_file:
        path.write_text(json.dumps(result_obj, indent=2))
        logging.info(f"Wrote output to {path}")

    for m in matches:
        # for simplicitly assume overwrite
        logging.info(f"Start: {m['start']}, End: {m['end']}, Match: {m['match']}")

if __name__ == "__main__":
    main()
