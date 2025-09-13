# if these ever get reused then put them in their own exceptions module
class EntrezFetchError(Exception):
    """Base exception, raised when an error occurs fetching from Entrez."""
    pass

# a child of the fetch error
class EntrezXMLError(EntrezFetchError):
    """Raised when XML parsing fails on the Entrez response."""
    pass

# a child of the fetch error
class EntrezMissingFieldError(EntrezFetchError):
    """Raised when expected field is missing in the Entrez response."""
    def __init__(self, field_name: str):
        super().__init__(f"From Entrez data, missing field: {field_name}")