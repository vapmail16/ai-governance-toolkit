"""Run budget that halts runaway agents (Chapter 7, saved in the book as budget.py)."""


class RunBudget:
    def __init__(self, max_steps=8, max_cost_usd=0.50, max_repeats=3):
        self.max_steps = max_steps
        self.max_cost_usd = max_cost_usd
        self.max_repeats = max_repeats
        self.steps, self.cost, self.history = 0, 0.0, []

    def charge(self, tool, args, cost_usd):
        self.steps += 1
        self.cost += cost_usd
        self.history.append((tool, tuple(sorted(args.items()))))
        if self.steps > self.max_steps:
            return 'HALT: step limit exceeded'
        if self.cost > self.max_cost_usd:
            return 'HALT: cost limit exceeded'
        if self.history.count(self.history[-1]) > self.max_repeats:
            return 'HALT: repeated identical call'
        return 'CONTINUE'


if __name__ == "__main__":
    # A stuck agent that keeps retrying the same lookup.
    budget = RunBudget()
    plan = [('search_knowledge_base', {'q': 'refund policy'}, 0.04)] * 6
    for tool, args, cost in plan:
        verdict = budget.charge(tool, args, cost)
        print(f"step {budget.steps}: {tool:<22} cost=${budget.cost:.2f}  {verdict}")
        if verdict.startswith('HALT'):
            break
