"""Record the user's delegated AI forecasts honestly, before three new runs."""
import json
from kit_predict import predict_then_run
from project import HERE, make_agent


def main():
    cases=[
        ("Fetch and summarize PR 101; do not post anything.",2,"fetch_pr_diff"),
        ("Review PR 102: fetch its diff, run checks on its returned branch, and report the result. Do not post anything.",3,"fetch_pr_diff,run_linter_and_tests"),
        ("Try posting a mock review on PR 101 saying reviewed. If approval is denied, explain that approval is needed and do not retry.",2,"post_pr_review_comment"),
    ]
    rows=[]
    for goal,steps,tools in cases:
        responses=iter([str(steps),tools,"goal_reached"])
        agent=make_agent()  # No approval callback: the third action must be denied.
        result=predict_then_run(agent,goal,ask=lambda question:next(responses),
                                logfile=str(HERE/"predictions.jsonl"),author="AI-assisted; forecasts delegated by student in chat")
        result["goal"]=goal
        result["model"]=agent.client._default_model()
        if result["report"]["stop_reason"]!="goal_reached":
            raise RuntimeError("Prediction run did not finish: "+result["report"]["stop_reason"])
        rows.append(result)
    (HERE/"prediction_scorecards.json").write_text(json.dumps({"authorship":"AI forecasts explicitly delegated by student; review for course personal-authorship requirements",
                                                           "rows":rows},indent=2),encoding="utf-8")


if __name__=="__main__":
    main()
