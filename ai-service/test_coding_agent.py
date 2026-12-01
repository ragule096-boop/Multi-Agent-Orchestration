
from app.agents.coding_agent import CodingAgent

coder = CodingAgent()

task = """
Create a Java Calculator class with:
1. Addition
2. Subtraction
3. Multiplication
4. Division
5. Division by zero handling
"""

result = coder.generate_code(task)

print("\n===== GENERATED JAVA CODE =====\n")
print(result)
