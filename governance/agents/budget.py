"""Run budget checked before each tool call (Chapter 7, budget.py)."""


class RunBudget:
    def __init__(self, max_steps=8, max_cost_usd=0.50, max_repeats=3):
        self.max_steps = max_steps
        self.max_cost_usd = max_cost_usd
        self.max_repeats = max_repeats
        self.steps, self.cost, self.history = 0, 0.0, []

    def authorize(self, tool, args, cost_usd):
        """Decide before a call runs; charge only calls that may run."""
        if cost_usd < 0:
            raise ValueError('cost estimate cannot be negative')
        key = (tool, repr(sorted(args.items())))
        if self.steps >= self.max_steps:
            return 'HALT: step limit reached'
        if self.cost + cost_usd > self.max_cost_usd:
            return 'HALT: cost limit reached'
        if self.history.count(key) >= self.max_repeats:
            return 'HALT: repeated identical call'
        self.steps += 1
        self.cost += cost_usd
        self.history.append(key)
        return 'CONTINUE'

    # Backward-compatible name used by earlier examples.
    charge = authorize


if __name__ == "__main__":
    # A stuck agent that keeps retrying the same lookup.
    budget = RunBudget()
    plan = [('search_knowledge_base', {'q': 'refund policy'}, 0.04)] * 6
    for n, (tool, args, cost) in enumerate(plan, start=1):
        verdict = budget.authorize(tool, args, cost)
        print(f"call {n}: {tool:<22} spent=${budget.cost:.2f}  {verdict}")
        if verdict.startswith('HALT'):
            break
