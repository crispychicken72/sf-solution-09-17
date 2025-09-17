import json
import logging
from uuid import uuid4

import requests
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.request import Request
from rest_framework.response import Response
from models.regex_models import Regex
from services.entrez_service import fetch_and_process_stream
from services.chunker import get_task_match_file
from itertools import islice

from simonssolution import settings

logger = logging.getLogger(__name__)

@api_view(['GET'])
def health_check(request: Request):
    return Response({"status": "OK"}, status=status.HTTP_200_OK)

@api_view(["POST"])
def nucleotide_regex_match(request: Request, nucleotide_id: int):
    regex_request = Regex(
        pattern=request.data.get("regex_pattern", ""),
        # global_match=request.data.get("flags", {}).get("global_match", False) # TODO: Stretch goal
    )
    task_id = str(uuid4())

    result = fetch_and_process_stream(
        nucleotide_id=nucleotide_id,
        regex=regex_request,
        task_id=task_id
    )

    if not result:
        # meaning we've already triggered celery to refresh
        return Response(
            {"status": "Cache is empty and is being refreshed now. Try again soon."},
            status=status.HTTP_202_ACCEPTED
        )

    logger.info(f"Dispatched regex search task_id={task_id}")
    return Response(
        {"status": "Regex processing started", "task_id": task_id},
        status=status.HTTP_202_ACCEPTED
    )

@api_view(["GET"])
def regex_result(request: Request, task_id: str):
    page = int(request.query_params.get("page", 1))
    per_page = int(request.query_params.get("per_page", 100))
    file_path = get_task_match_file(task_id)

    # if the task id file doesn't exist then the worker is still on it
    if not file_path.exists():
        return Response({"status": "Processing"}, status=status.HTTP_202_ACCEPTED)

    # Read requested page
    start_line = (page - 1) * per_page
    end_line = start_line + per_page
    matches_page = []

    with file_path.open() as f:
        for line in islice(f, start_line, end_line):
            matches_page.append(json.loads(line))

    # Count total matches efficiently
    with file_path.open() as f:
        total_matches = sum(1 for _ in f)

    return Response({
        "task_id": task_id,
        "match_count": total_matches,
        "page": page,
        "per_page": per_page,
        "matches_for_page": matches_page
    })

