# tests/test_run_regex_cli.py
import json
import sys
from pathlib import Path
from unittest import mock

import pytest

from cli import run_regex

@pytest.fixture
def mock_sequence(monkeypatch):
    monkeypatch.setattr(
        run_regex, "fetch_nucleotide_sequence", lambda nucleotide_id: "ACGTACGTACGT"
    )
    # Ensure the cache file does not interfere
    monkeypatch.setattr(run_regex.CACHE_FILE, "exists", lambda: False)
    monkeypatch.setattr(run_regex.CACHE_FILE, "write_text", lambda s: None)
    monkeypatch.setattr(run_regex.CACHE_FILE, "read_text", lambda: "ACGTACGTACGT")

@pytest.mark.parametrize("pattern,expected_count", [
    ("A", 3),
    ("AC", 3),
    ("G", 3),
])
def test_find_matches(monkeypatch, pattern, expected_count):
    from models.regex_models import Regex
    from services.entrez_service import find_matches

    regex_request = Regex(pattern=pattern, global_match=True)
    sequence = "ACGTACGTACGT"
    matches = find_matches(sequence, regex_request)
    assert len(matches) == expected_count

def test_load_sequence_reads_cache(mock_sequence):
    # Should return cache text
    result = run_regex.load_sequence(refresh_cache=False)
    assert result == "ACGTACGTACGT"

def test_load_sequence_refresh_cache(mock_sequence):
    # Should fetch from API and return
    result = run_regex.load_sequence(refresh_cache=True)
    assert result == "ACGTACGTACGT"

def test_main_no_matches(monkeypatch, caplog):
    # Mock find_matches to return empty list
    monkeypatch.setattr(run_regex, "find_matches", lambda seq, req: [])
    sys.argv = ["run_regex.py", "XYZ"]
    with caplog.at_level("INFO"):
        run_regex.main()
        assert "No matches found." in caplog.text

def test_main_with_matches(monkeypatch, tmp_path, caplog):
    # Mock find_matches to return fake matches
    monkeypatch.setattr(run_regex, "find_matches", lambda seq, req: [
        {"start": 0, "end": 1, "match": "A"}
    ])
    tmp_file = tmp_path / "output.json"
    sys.argv = ["run_regex.py", "A", "--output_file", str(tmp_file)]
    with caplog.at_level("INFO"):
        run_regex.main()
        assert "Found 1 matches:" in caplog.text
        # Check that file is written
        content = tmp_file.read_text()
        data = json.loads(content)
        assert data["match_count"] == 1
        assert data["matches"][0]["match"] == "A"

def test_main_force_overwrite(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(run_regex, "find_matches", lambda seq, req: [
        {"start": 0, "end": 1, "match": "A"}
    ])
    tmp_file = tmp_path / "output.json"
    tmp_file.write_text("old content")

    sys.argv = ["run_regex.py", "A", "--output_file", str(tmp_file), "--force_overwrite"]
    with caplog.at_level("INFO"):
        run_regex.main()
        content = tmp_file.read_text()
        data = json.loads(content)
        assert data["match_count"] == 1

def test_output_file_exists_without_force(monkeypatch, tmp_path):
    monkeypatch.setattr(run_regex, "find_matches", lambda seq, req: [
        {"start": 0, "end": 1, "match": "A"}
    ])
    tmp_file = tmp_path / "output.json"
    tmp_file.write_text("old content")
    sys.argv = ["run_regex.py", "A", "--output_file", str(tmp_file)]

    with pytest.raises(SystemExit):
        run_regex.main()
