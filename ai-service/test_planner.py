from app.agents.planner import PlannerAgent

planner = PlannerAgent()

task = "Create a Java calculator application"

plan = planner.create_plan(task)

print("\nGenerated Plan:\n")
print(plan)
