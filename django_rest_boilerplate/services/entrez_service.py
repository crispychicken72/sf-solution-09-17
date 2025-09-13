# notes/services/ncbi_service.py
import re

import requests
import xmltodict
from xml.parsers.expat import ExpatError
from dataclasses import dataclass
from typing import Optional, Tuple, List, Dict, Union


from exceptions.entrez_exceptions import EntrezFetchError, EntrezXMLError, EntrezMissingFieldError
from models.regex_models import RegexRequest

ENTREZ_API_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
REST_HEADERS = {"Accept": "application/xml"}
NUCLEOTIDE_DB_NAME = "nucleotide"
UNIQUE_IDENTIFIER = "30271926"
RETURN_TYPE = "fasta"
RETURN_MODE = "xml"

# Python decorator for a data storage class - gives us dunders for init, repr, eq
@dataclass
class TSeqSet:
    TSeq: Optional[TSeq] = None

@dataclass
class TSeq:
    # there are more fields of course, but we only care about this one for now
    TSeq_sequence: Optional[str] = None


def parse_tseqset(data_dict: dict) -> TSeqSet:
    tseq_data = data_dict.get("TSeqSet", {}).get("TSeq", {})
    tseq = TSeq(TSeq_sequence=tseq_data.get("TSeq_sequence"))
    return TSeqSet(TSeq=tseq)

def fetch_nucleotide_sequence() -> str:
    # NOTE: the below will be environment variables
    params = {
        "db": NUCLEOTIDE_DB_NAME,
        "id": UNIQUE_IDENTIFIER,
        "rettype": RETURN_TYPE,
        "retmode": RETURN_MODE
    }

    try:
        response = requests.get(ENTREZ_API_URL, params=params, headers=REST_HEADERS)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        raise EntrezFetchError(f"Error fetching from Entrez API: {e}")

    try:
        data_dict = xmltodict.parse(response.text)
    except ExpatError as e:
        raise EntrezXMLError(f"Error parsing XML response from Entrez API: {e}")

    tseqset_obj: TSeqSet = parse_tseqset(data_dict)
    if not tseqset_obj.TSeq:
        raise EntrezMissingFieldError("TSeq")
    if not tseqset_obj.TSeq.TSeq_sequence:
        raise EntrezMissingFieldError("TSeq_sequence")

    return tseqset_obj.TSeq.TSeq_sequence

def find_matches(nucleotide_sequence: str, regex_pattern: RegexRequest) -> List[Dict[str, Union[int, str]]]:
    matches = []
    # Use re.finditer to get match positions
    for match in re.finditer(regex_pattern.regex_pattern, nucleotide_sequence):
        matches.append({
            "start": match.start(),
            "end": match.end(),
            "match": match.group()
        })

    return matches