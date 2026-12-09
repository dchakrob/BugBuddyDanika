'''
Name: Danica Chakroborty
Assignment: Bug Buddy!! Assignment 4
Pledge: I pledge my honor that I have abided by the Stevens Honor System - Danica Chakroborty
'''
import json
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent
CASES = ["calculator", "task_counter", "average"]
DEFAULT_MODEL = "gemini-3.5-flash-lite"

def ask_model(api_key, model, prompt, context):
    from google import genai
    from google.genai import types

    retry = types.HttpRetryOptions(attempts=1)
    options = types.HttpOptions(timeout=30000, retry_options=retry)
    config = types.GenerateContentConfig(
        system_instruction=prompt,
        response_mime_type="application/json",
        temperature=0.2
    )
    with genai.Client(api_key=api_key, http_options=options) as client:
        response = client.models.generate_content(
            model=model,
            contents=json.dumps(context),
            config=config
        )
        answer = json.loads(response.text)
    return answer
def execute_tool(action, case_id):
    command = [sys.executable, str(ROOT / "tool_runner.py"), action, case_id]
    completed = subprocess.run(command, cwd=ROOT, capture_output=True,
                               text=True, encoding="utf-8", timeout=40)
    if completed.returncode != 0:
        raise RuntimeError("The classroom tool could not finish.")
    return json.loads(completed.stdout)
def investigate(case_id, task, api_key, model=DEFAULT_MODEL):
    result = {"case_id": case_id, "task": task, "model": model,
              "trace": [], "report": None, "error": "", "calls": 0,
              "tool_count": 0, "saved_at": datetime.now(timezone.utc).isoformat()}
    if case_id not in CASES:
        result["error"] = "This classroom case is not supported sorry!!"
        return result
    if not api_key:
        result["error"] = "The model service is not configured. Try a saved replay."
        return result

    prompt = (ROOT / "system_prompt.txt").read_text(encoding="utf-8")
    used_tools = []
    notices = []
    for call in range(5):
        context = {"case_id": case_id, "task": task,
                   "observations": result["trace"], "notices": notices,
                   "tools_already_used": used_tools,
                   "tool_calls_remaining": 4 - result["tool_count"],
                   "model_calls_remaining_after_this": 4 - call}
        result["calls"] += 1
        try:
            answer = ask_model(api_key, model, prompt, context)
        except (ValueError, TypeError):
            notices.append("The last reply was not valid JSON unfortunately so return a valid action object.")
            continue
        except Exception as error:
            code = getattr(error, "code", None)
            if code == 429 or str(code) == "429":
                result["error"] = "The model quota has been reached, I'm so sorry - please try again later or use a saved replay."
            elif "timeout" in type(error).__name__.lower():
                result["error"] = "The model request timed out, I'm so sorry - please try again or use a saved replay."
            else:
                result["error"] = "The model service could not respond, please check the configuration or try a saved replay."
            return result

        if not isinstance(answer, dict):
            notices.append("Return a JSON object, not a list or other value.")
            continue
        action = answer.get("action")
        selected_case = answer.get("case_id")
        reason = answer.get("reason")
        if selected_case != case_id:
            notices.append("Use the selected case ID only please: " + case_id)
            continue
        if not isinstance(reason, str) or not reason.strip():
            notices.append("Include a short reason for the selected action")
            continue

        if action == "final":
            if "inspect_case" not in used_tools or "run_checks" not in used_tools:
                notices.append("Both tool observations are required before a final report.")
                continue
            report = answer.get("report")
            if not isinstance(report, dict):
                notices.append("Include a report object with all four requested fields.")
                continue
            fields = ["requirement", "finding", "next_step", "limitation"]
            valid = True
            for field in fields:
                if not isinstance(report.get(field), str) or not report[field].strip():
                    valid = False
            if not valid:
                notices.append("All four report fields must contain text.")
                continue
            result["report"] = report
            result["final_reason"] = reason
            return result

        if action not in ["inspect_case", "run_checks"]:
            notices.append("That action is not allowed unfortunately but please choose one of the two supplied tools or final.")
            continue
        if result["tool_count"] >= 4 or call == 4:
            notices.append("No more tool actions are available, please return final if both tools ran.")
            continue
        result["tool_count"] += 1
        entry = {"action": action, "reason": reason}
        try:
            observation = execute_tool(action, case_id)
        except subprocess.TimeoutExpired:
            entry["result"] = "The tool timed out, no completed result is available I'm sorry!!"
            result["trace"].append(entry)
            result["error"] = "The classroom tool timed out so no test outcome can be inferred from this error I'm sorry!!"
            return result
        except Exception:
            entry["result"] = "The tool could not execute."
            result["trace"].append(entry)
            result["error"] = "The classroom tool could not execute, sorry, please check that the original starter files are in the Starter Files folder next to app.py."
            return result
        entry["result"] = observation
        result["trace"].append(entry)
        if not isinstance(observation, dict):
            result["error"] = "The classroom tool returned an unexpected result...."
            return result
        if observation.get("case_id") != case_id:
            result["error"] = "The classroom tool returned evidence for the wrong case...."
            return result
        if action == "inspect_case":
            if not observation.get("requirements") or not observation.get("source_code") or not observation.get("test_code"):
                result["error"] = "The inspection did not return the complete classroom case..."
                return result
        if action == "run_checks":
            if observation.get("status") == "timeout":
                notices.append("The test run timed out. No completed test result is available, I'm sorry!!")
            elif observation.get("exit_code") not in [0, 1]:
                notices.append("Pytest did not complete normally please don't interpret this as a confirmed defect or passing test.")
        used_tools.append(action)

    result["error"] = "The investigation reached its model call limit without a complete report, so please see the evidence collected so far."
    return result
