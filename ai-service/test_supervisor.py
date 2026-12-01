
from app.agents.supervisor import SupervisorAgent

supervisor = SupervisorAgent()

task = "Create a Java calculator class with addition, subtraction, multiplication and division."

result = supervisor.execute_task(task)

print("\n========== FINAL RESULT ==========")

print("\nTASK:")
print(result["task"])

print("\nPLAN:")
print(result["plan"])

print("\nGENERATED CODE:")
print(result["generated_code"])

print("\nTESTING RESULT:")
print(result["testing_result"])

print("\nREVIEW RESULT:")
print(result["review_result"])
