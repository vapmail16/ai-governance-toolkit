"""Chapter 10: the ninety-day governance roadmap as data."""

ROADMAP = {
    "Days 1-30 (Establish)": [
        "stand up one model registry and inventory every deployed model",
        "define risk tiers and assign an owner to each model",
        "identify the regulations that apply to the portfolio"],
    "Days 31-60 (Gate)": [
        "add the governance record to the registry (Chapter 1 schema)",
        "wire the risk-score promotion gate into the deployment pipeline",
        "map each high-risk model to its obligations (Chapter 4)"],
    "Days 61-90 (Operate)": [
        "turn on drift monitoring and alerting (Chapter 6)",
        "run the first red-team cycle against any deployed agent (Chapter 9)",
        "score the program with the maturity assessment and set the next target"],
}

if __name__ == "__main__":
    for phase, steps in ROADMAP.items():
        print(phase)
        for step in steps:
            print(f"- {step}")
