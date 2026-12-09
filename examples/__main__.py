import argparse
import json
from . import scenarios

WORKFLOWS = {
    "balanced": scenarios.balanced,
    "zero": scenarios.zero,
    "scale": scenarios.scale,
    "asymmetric": scenarios.asymmetric,
    "strict": scenarios.strict,
    "bounded": scenarios.bounded,
    "transfer": scenarios.transfer,
    "barycentric": scenarios.barycentric,
    "sweep": scenarios.sweep,
    "divergence": scenarios.divergence,
    "routing": scenarios.routing,
    "undeliverable": scenarios.undeliverable,
}


def main():
    parser = argparse.ArgumentParser(description="Run a production API example")
    parser.add_argument("workflow", nargs="?", choices=WORKFLOWS)
    name = parser.parse_args().workflow
    if name is None:
        result = {key: example() for key, example in WORKFLOWS.items()}
    else:
        result = WORKFLOWS[name]()
    print(json.dumps(result, sort_keys=True, ensure_ascii=True, allow_nan=False))


if __name__ == "__main__":
    main()
