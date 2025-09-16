from dataclasses import dataclass

@dataclass
class Regex:
    pattern: str
    global_match: bool = False
