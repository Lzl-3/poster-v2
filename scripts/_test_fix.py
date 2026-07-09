import sys; sys.path.insert(0, '.')
from src.contracts.schemas import Protagonist

# Test 1: str input (normal)
p1 = Protagonist(name="test", temperament="calm and collected", appearance="tall")
print(f"Test 1 (str): temperament={p1.temperament!r}")

# Test 2: list input (LLM edge case)
p2 = Protagonist(name="test", temperament=["resilient", "protective", "calm"], appearance=["sharp jawline", "black hair"])
print(f"Test 2 (list): temperament={p2.temperament!r}")
print(f"Test 2 (list): appearance={p2.appearance!r}")

# Test 3: mixed
p3 = Protagonist(name="test", temperament="bold", appearance=["tall", "muscular"])
print(f"Test 3 (mixed): temperament={p3.temperament!r}, appearance={p3.appearance!r}")

print("\nAll tests PASSED")