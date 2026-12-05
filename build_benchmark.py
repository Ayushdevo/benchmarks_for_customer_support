"""Build a Kaggle-ready notebook with the repository's extra support cases."""
import argparse
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build():
    notebook = json.loads((ROOT / "Task1").read_text(encoding="utf-8"))
    matches = []
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        cell["execution_count"] = None
        cell["outputs"] = []
        source = "".join(cell["source"])
        for node in ast.parse(source).body:
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "CASES"
                for target in node.targets
            ):
                matches.append((cell, source, node))
    if len(matches) != 1:
        raise ValueError("Expected one top-level CASES assignment in Task1")
    cell, source, node = matches[0]
    cases = ast.literal_eval(node.value)
    paths = sorted((ROOT / "cases").glob("*.json"))
    if not paths:
        raise ValueError("No supplemental cases found")
    for path in paths:
        cases.append(json.loads(path.read_text(encoding="utf-8")))
    for key in ("name", "order_id"):
        values = [c["name"] if key == "name" else c["state"][key] for c in cases]
        if len(set(values)) != len(values):
            raise ValueError(f"Duplicate {key} in benchmark")
    # Embed the data so the exported notebook can run independently on Kaggle.
    lines = source.splitlines(keepends=True)
    payload = json.dumps(cases, ensure_ascii=False)
    lines[node.lineno - 1 : node.end_lineno] = [f"CASES = json.loads({payload!r})\n"]
    cell["source"] = "".join(lines).splitlines(keepends=True)
    return notebook


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New .ipynb file to create")
    output = parser.parse_args().output
    if output.suffix != ".ipynb":
        parser.error("Output must have the .ipynb extension")
    notebook = build()
    with output.open("x", encoding="utf-8") as stream:
        json.dump(notebook, stream, ensure_ascii=False, indent=1)
        stream.write("\n")
