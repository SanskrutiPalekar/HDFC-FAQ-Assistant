"""Try the Phase 2 engine in a terminal:  python -m phase2_router.cli"""
from .config import DISCLAIMER
from .engine import Engine


def main():
    engine = Engine()
    print(f"HDFC Mutual Fund facts assistant  ({DISCLAIMER})  - type 'exit' to quit.\n")
    while True:
        try:
            q = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"exit", "quit"}:
            break
        r = engine.answer(q)
        print(f"Bot [{r.kind}]: {r.render()}\n")


if __name__ == "__main__":
    main()
