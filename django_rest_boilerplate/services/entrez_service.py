# notes/services/ncbi_service.py
import requests
import xmltodict
from xml.parsers.expat import ExpatError
from dataclasses import dataclass
from typing import Optional, Tuple

from exceptions.entrez_exceptions import EntrezFetchError, EntrezXMLError, EntrezMissingFieldError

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

    # # if these ever get reused then put them in their own exceptions module
    # class EntrezFetchError(Exception):
    #     """Base exception, raised when an error occurs fetching from Entrez."""
    #     pass
    #
    # # a child of the fetch error
    # class EntrezXMLError(EntrezFetchError):
    #     """Raised when XML parsing fails on the Entrez response."""
    #     pass
    #
    # # a child of the fetch error
    # class EntrezMissingFieldError(EntrezFetchError):
    #     """Raised when expected field is missing in the Entrez response."""
    #     pass

    try:
        response = requests.get(ENTREZ_API_URL, headers=REST_HEADERS, params=params)
        response.raise_for_status()

        data_dict = xmltodict.parse(response.text)
        if not data_dict:
            return None, "requires a non-empty dictionary"

        tseqset_obj = parse_tseqset(data_dict)

        if not tseqset_obj.TSeq or not tseqset_obj.TSeq.TSeq_sequence:
            return None, "'TSeq_sequence' not found in the record fetched from nucleotide Database"

        return tseqset_obj, None


    except requests.RequestException as e: # requests.get(...)
        return None, f"HTTP error: {str(e)}"

    except ExpatError as e: # xmltodict.parse(response.text)
        return None, f"XML parsing error: {str(e)}"

    except Exception as e:
        return None, f"Unexpected error: {str(e)}"
