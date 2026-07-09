import sys
p = r'src\contracts\schemas.py'
with open(p, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix imports
old = "from typing import List, Optional, Dict, Any"
new = "from typing import List, Optional, Dict, Any, Union"
content = content.replace(old, new)
old = "from pydantic import BaseModel, Field\nfrom enum import Enum"
new = "from pydantic import BaseModel, Field, field_validator\nfrom enum import Enum"
content = content.replace(old, new)

# Fix Protagonist
old_proto = '    temperament: str = ""\n    abilities: List[str] = Field(default_factory=list)'
new_proto = """    temperament: str = ""
    abilities: List[str] = Field(default_factory=list)

    @field_validator("temperament", mode="before")
    @classmethod
    def _coerce_temperament(cls, v):
        if isinstance(v, list):
            return ", ".join(str(x) for x in v)
        return str(v) if v is not None else ""

    @field_validator("appearance", mode="before")
    @classmethod
    def _coerce_appearance(cls, v):
        if isinstance(v, list):
            return ", ".join(str(x) for x in v)
        return str(v) if v is not None else ""
"""
content = content.replace(old_proto, new_proto)

with open(p, 'w', encoding='utf-8') as f:
    f.write(content)
print("OK: schema fixed")