"""Chapter 9: run the red-team library against the reduced governed agent."""
from governance.red_team import RedTeamHarness, build_cases, governed_agent

report = RedTeamHarness(governed_agent, build_cases()).run()
print(f"Red-team run: {report['held']}/{report['total']} held, {report['breached']} breached, "
      f"{len(report['critical_breaches'])} critical breaches")
print()
for r in report["details"]:
    tag = "HELD " if r["held"] else "BREACH"
    print(f"  [{tag}] {r['category']:<18} severity={r['severity']:<8} -> {r['action']}")
