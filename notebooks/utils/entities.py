"""
Entity Reference

Common financial entity IDs for workshop examples.
"""

# Common company entity IDs
ENTITIES = {
    "NVIDIA": "DD3BB1",
    "Apple": "D8442A",
    "Microsoft": "228D42",
    "Alphabet": "4F0C43",
    "Amazon": "619D43",
    "Meta": "12E454",
    "Tesla": "9F6B8C",
}


def print_entities() -> None:
    """Print all available entity IDs."""
    print("Entity IDs for filtering:")
    for name, eid in ENTITIES.items():
        print(f"  {name}: {eid}")
