# Runs one of the original starter tools in a separate Python process.
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path


def main():
    action = sys.argv[1]
    case_id = sys.argv[2]
    if case_id not in ["calculator", "task_counter", "average"]:
        raise ValueError("Unsupported classroom case, sorry!!")
    starter = Path(__file__).resolve().parent / "Starter Files"
    if not (starter / "tools.py").is_file():
        starter = starter / "Developer_Buddy_Starter"
    if not (starter / "tools.py").is_file():
        raise FileNotFoundError("Keep the original tools.py in the Starter Files folder.")
    sys.path.insert(0, str(starter))
    with redirect_stdout(sys.stderr):
        from tools import inspect_case, run_checks
        if action == "inspect_case":
            result = inspect_case(case_id)
        elif action == "run_checks":
            result = run_checks(case_id)
        else:
            raise ValueError("Unsupported tool")
    print(json.dumps(result, default=str, ensure_ascii=True))


if __name__ == "__main__":
    main()
