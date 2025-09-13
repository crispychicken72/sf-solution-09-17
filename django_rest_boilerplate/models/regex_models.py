from dataclasses import dataclass

@dataclass
class RegexRequest:
    regex_pattern: str
    global_match: bool = False
