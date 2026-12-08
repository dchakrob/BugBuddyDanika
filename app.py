'''
Name: Danica Chakroborty
Assignment: Bug Buddy!! Assignment 4
Pledge: I pledge my honor that I have abided by the Stevens Honor System - Danica Chakroborty
'''
import json
from pathlib import Path
import streamlit as st
from agent import investigate, DEFAULT_MODEL

ROOT = Path(__file__).resolve().parent
DEFAULT_TASK = "Investigate this program and explain the most important result to a beginner."


def reset():
    st.session_state["case"] = "calculator"
    st.session_state["task"] = DEFAULT_TASK
    st.session_state["result"] = None
    st.session_state["label"] = ""
    st.session_state["cache"] = {}


def clear_result():
    st.session_state["result"] = None
    st.session_state["label"] = ""


def display_result(result, label):
    if label == "replay":
        st.warning("Saved replay; this is an earlier investigation and no live tools or model were called :)")
    elif label == "cached":
        st.info("Cached result - the same request was completed earlier in this session so no fresh tools ran :)")
    else:
        st.caption("Live investigation" if not result["error"] else "Live attempt — incomplete!!")
    st.write("Case: " + result["case_id"])
    st.write("Request: " + result["task"])
    st.caption("Model: " + result["model"] + " | Recorded: " + result["saved_at"])
    if result["error"]:
        st.error(result["error"])
    st.subheader("Activity trace")
    st.caption(str(result["tool_count"]) + " tool executions | " + str(result["calls"]) + " model calls")
    for index in range(len(result["trace"])):
        entry = result["trace"][index]
        st.write(str(index + 1) + ". " + entry["action"])
        st.write("Why: " + entry["reason"])
        with st.expander("Returned tool result", expanded=entry["action"] == "run_checks"):
            observation = entry["result"]
            if isinstance(observation, (dict, list)):
                st.json(observation, expanded=True)
            else:
                st.code(str(observation), language="text")
        if index + 1 < len(result["trace"]):
            st.caption("Next: " + result["trace"][index + 1]["action"])
        elif result["report"]:
            st.caption("Next: Final report")
        else:
            st.caption("Next: Investigation stopped without a complete report, sorry!!")

    if result["report"]:
        report = result["report"]
        st.write("Conclusion based on observations: " + result["final_reason"])
        st.subheader("Investigation report")
        st.markdown("**Relevant requirement**")
        st.write(report["requirement"])
        st.markdown("**Observed test status and finding**")
        for entry in result["trace"]:
            if entry["action"] == "run_checks":
                observation = entry["result"]
                if isinstance(observation, dict):
                    status = observation.get("exit_code")
                    if observation.get("status") == "timeout":
                        st.warning("The test run timed out unfortunately so no completed test result is available, sorry!!")
                    elif status == 0:
                        st.success("Pytest exit code 0: supplied checks passed :()")
                    elif status == 1:
                        st.warning("Pytest exit code 1: supplied checks failed.")
                    else:
                        st.warning("Pytest did not complete normally but this is not proof of a program defect.")
                    output = observation.get("output", "No test output returned.")
                    st.code(str(output)[-1800:], language="text")
                else:
                    st.code(str(observation)[-1800:], language="text")
        st.write(report["finding"])
        st.markdown("**Suggested improvement / next step**")
        st.write(report["next_step"])
        st.markdown("**Limitation**")
        st.write(report["limitation"])
        if label == "live":
            st.download_button("Download this run for replay", data=json.dumps(result, indent=2),
                               file_name="saved_run.json", mime="application/json")


st.set_page_config(page_title="Bug Buddy", page_icon="🔎")
st.title("🔎 Bug Buddy")
st.caption("Your friendly neighborhood bug detective!!! With great power comes great responsibility :) Don't submit anything confidential or private please!!")
st.write("Hi! I'm Bug Buddy and I look into small classroom Python programs by reading the code and running real tests, and then explain the evidence in beginner friendly language and suggests what you could check next!! I love to help so please feel free to go ahead and use my services :)")
st.info("Choose a case below and ask a question about its testing, and again, please use only nonconfidential classroom requests!!")
if "case" not in st.session_state:
    reset()

st.selectbox("Classroom example", ["calculator", "task_counter", "average"], key="case", on_change=clear_result)
st.text_area("What should I investigate?", key="task", max_chars=800, on_change=clear_result)
left, right = st.columns(2)
run = left.button("Run my buddy!!", type="primary")
right.button("Reset", on_click=reset)

if run:
    clear_result()
    task = st.session_state["task"].strip()
    case_id = st.session_state["case"]
    if not task:
        st.warning("Enter a question or request first!!")
    else:
        api_key = ""
        model = DEFAULT_MODEL
        try:
            api_key = st.secrets.get("GEMINI_API_KEY", "")
            model = st.secrets.get("GEMINI_MODEL", DEFAULT_MODEL)
        except Exception:
            pass
        cache_key = (case_id, task, model)
        if api_key and cache_key in st.session_state["cache"]:
            st.session_state["result"] = st.session_state["cache"][cache_key]
            st.session_state["label"] = "cached"
        else:
            with st.spinner("Investigating the program..."):
                result = investigate(case_id, task, api_key, model)
            st.session_state["result"] = result
            st.session_state["label"] = "live"
            if result["report"]:
                st.session_state["cache"][cache_key] = result

st.divider()
if st.button("Replay a saved run"):
    replay_path = ROOT / "saved_run.json"
    if replay_path.exists():
        try:
            saved = json.loads(replay_path.read_text(encoding="utf-8"))
            if saved["report"] and saved["case_id"] in ["calculator", "task_counter", "average"]:
                st.session_state["result"] = saved
                st.session_state["label"] = "replay"
            else:
                st.warning("The saved investigation is incomplete.")
        except (ValueError, OSError, KeyError, TypeError):
            st.warning("The saved run file could not be read.")
    else:
        st.warning("No saved run is available yet, please complete a live run and add its downloaded JSON file to the project!")

if st.session_state["result"] is not None:
    display_result(st.session_state["result"], st.session_state["label"])
