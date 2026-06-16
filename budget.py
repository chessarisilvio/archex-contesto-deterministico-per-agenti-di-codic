#!/usr/bin/env python3
"""
Token budgeting algorithm for archex.

Assigns a token budget to each file in the repository graph based on
a simple weight (number of symbols + number of imports) and a total
configurable budget.

Usage:
    TOTAL_TOKEN_BUDGET=4096 python3 budget.py
Outputs budgeted_context.json in the current directory.
"""

import json
import os
import sys
from typing import Dict, Any


def load_graph(graph_path: str = "repo_graph.json") -> Dict[str, Any]:
    """Load the repository graph JSON."""
    with open(graph_path, "r") as f:
        return json.load(f)


def compute_weight(file_info: Dict[str, Any]) -> int:
    """
    Compute weight for a file.
    Simple heuristic: number of symbols + number of imports.
    Ensure at least 1 to avoid zero weight.
    """
    imports = len(file_info.get("imports", []))
    symbols = len(file_info.get("symbols", []))
    weight = imports + symbols
    return max(weight, 1)


def allocate_budget(
    graph: Dict[str, Any], total_budget: int
) -> Dict[str, Any]:
    """
    Allocate token budget to each file in the graph.
    Returns a copy of the graph with an added 'token_budget' field per file.
    """
    files = graph.get("files", {})
    if not files:
        return graph

    # Compute weights
    weights = {}
    total_weight = 0
    for filepath, info in files.items():
        w = compute_weight(info)
        weights[filepath] = w
        total_weight += w

    # Allocate proportionally
    allocated = {}
    remaining = total_budget
    for filepath, info in files.items():
        w = weights[filepath]
        # Exact proportional share (float)
        share = total_budget * w / total_weight
        # Assign integer part
        alloc = int(share)
        allocated[filepath] = alloc
        remaining -= alloc

    # Distribute remaining budget to files with largest fractional parts
    if remaining > 0:
        # Compute fractional parts
        fractions = []
        for filepath, w in weights.items():
            share = total_budget * w / total_weight
            frac = share - int(share)
            fractions.append((frac, filepath))
        # Sort descending by fraction
        fractions.sort(reverse=True)
        for i in range(int(remaining)):
            _, filepath = fractions[i % len(fractions)]
            allocated[filepath] += 1

    # Build output graph with token_budget
    output = json.loads(json.dumps(graph))  # deep copy
    for filepath, info in output["files"].items():
        info["token_budget"] = allocated[filepath]

    return output


def main() -> None:
    total_budget_env = os.environ.get("TOTAL_TOKEN_BUDGET")
    if total_budget_env is None:
        total_budget = 2048  # default
        print(
            f"Warning: TOTAL_TOKEN_BUDGET not set, using default {total_budget}",
            file=sys.stderr,
        )
    else:
        try:
            total_budget = int(total_budget_env)
        except ValueError:
            print(
                f"Error: TOTAL_TOKEN_BUDGET must be an integer, got '{total_budget_env}'",
                file=sys.stderr,
            )
            sys.exit(1)

    graph = load_graph()
    budgeted = allocate_budget(graph, total_budget)

    output_path = "budgeted_context.json"
    with open(output_path, "w") as f:
        json.dump(budgeted, f, indent=2)

    print(f"Budgeted context written to {output_path}")


if __name__ == "__main__":
    main()