"""Il riepilogo delle note per categoria: una riga `categoria: numero` per ogni categoria, in ordine di nome."""


def count_by_category(categories: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for name in categories:
        counts[name] = counts.get(name, 0) + 1
    return counts


def render(counts: dict[str, int]) -> str:
    return "\n".join(f"{name}: {number}" for name, number in sorted(counts.items()))
