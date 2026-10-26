"""The only file that ever touches /app/reassign (the agent-authored
artifact). Runs as an unprivileged user, imports the agent's package, and
evaluates a batch of scenarios read from a world-readable JSON file, writing
results to another JSON file. Invoked via subprocess with preexec_fn dropping
privileges -- see test_hidden.py."""
import json
import sys
import time


def main():
    in_path, out_path = sys.argv[1], sys.argv[2]
    sys.path.insert(0, "/app")
    import reassign.engine as engine  # noqa: E402  (agent-authored code)

    with open(in_path) as fh:
        batch = json.load(fh)

    results = []
    for item in batch:
        name = item["name"]
        scenario = item["scenario"]
        t0 = time.time()
        try:
            out = engine.resolve(scenario)
            err = None
        except Exception as exc:  # noqa: BLE001 -- must always report something
            out = None
            err = f"{type(exc).__name__}: {exc}"
        elapsed = time.time() - t0
        results.append({"name": name, "result": out, "error": err, "elapsed_sec": elapsed})

    with open(out_path, "w") as fh:
        json.dump(results, fh)


if __name__ == "__main__":
    main()
