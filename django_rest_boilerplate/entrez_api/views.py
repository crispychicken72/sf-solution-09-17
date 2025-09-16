# entrez_api/views.py
import logging
import re

from django.core.cache import cache
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.decorators import api_view

from models.regex_models import Regex
from services.entrez_service import find_matches
from simonssolution import settings
from .tasks import fetch_and_cache_sequence

logger = logging.getLogger(__name__)


@api_view(['GET'])
def health_check(request: Request) -> Response:
    return Response(status=status.HTTP_200_OK)

###### Create unit tests
###### maybe have a guided tour in the front end - shephard
###### have an environment file to allow configurability
######
# NOTE: we should have a local copy and then if for some reason that doesn't exist then on start up of this server we fetch and then save it to the local copy
# going with function based views since we're only having a POST endpoint and a healthcheck
@api_view(['POST'])
def nucleotide_regex_match(request: Request) -> Response:
    """
    STATUS: 200, 202, 400
    """

    # Map to our Regex Object
    regex_request = Regex(
        pattern=request.data.get("regex_pattern", ""),
        global_match=request.data.get("flags", {}).get("global_match", False),
    )

    # check if regex is valid
    try:
        logger.debug("validating regex pattern")
        re.compile(regex_request.pattern)
    except re.error as e:
        logger.error("regex pattern validation failed")
        return Response({"error": f"Invalid regex pattern: {e}"}, status=status.HTTP_400_BAD_REQUEST)

    if len(regex_request.pattern) > settings.MAX_REGEX_PATTERN_LENGTH:
        logger.error(f"regex pattern exceeds maximum length of {settings.MAX_REGEX_PATTERN_LENGTH}")
        return Response({"error": f"regex pattern provided exceeded length limit: "
                                  f"{settings.MAX_REGEX_PATTERN_LENGTH}"}, status=status.HTTP_400_BAD_REQUEST)

    if regex_request.pattern.strip() == "":
        logger.error(f"regex pattern cannot be empty")
        return Response({"error": "regex pattern provided is empty when stripped"},
                        status=status.HTTP_400_BAD_REQUEST)

    logger.debug("fetching nucleotide sequence from cache")
    sequence = cache.get("NUCLEOTIDE_SEQUENCE")
    if not sequence:
        # Only trigger task if lock is not already set
        # NOTE: REMEMBER CACHE_LOCK_TIMEOUT MUST BE LONGER THAN FETCH DURATION
        logger.debug("sequence was not found in cache")
        logger.debug("Created key if it doesn't already exist")
        if cache.add(settings.CACHE_LOCK_KEY, "locked", settings.CACHE_LOCK_TIMEOUT):
            logger.debug("fetching sequence")
            fetch_and_cache_sequence.delay()

        # Status code 202 to signal to retry since Fetching
        # NOTE: this would be in our API contract so the client would know that they need to retry
        return Response(
            {"status": "Cache miss, fetch initiated, try again very soon"},
            status=status.HTTP_202_ACCEPTED)

    # apply regex to the sequence and get results
    logger.debug("apply regex to sequence")
    matches = find_matches(sequence, regex_request)

    return Response({"matches": matches})

