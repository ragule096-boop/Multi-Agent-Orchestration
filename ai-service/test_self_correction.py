
from app.agents.supervisor import SupervisorAgent


supervisor_agent = SupervisorAgent()

original_generate_code = supervisor_agent.coder.generate_code


def generate_code_with_error(task, previous_code=None, error_message=None):

    if previous_code is None:

        print("\nTEST: Introducing an intentional Java error.")

        return """
public class Calculator {
    public static void main(String[] args) {
        System.out.println(10 + );
    }
}
"""

    return original_generate_code(
        task,
        previous_code=previous_code,
        error_message=error_message
    )


supervisor_agent.coder.generate_code = generate_code_with_error


result = supervisor_agent.execute_task("""
Create a Java Calculator program.

Requirements:
1. Read exactly two integers from standard input.
2. Calculate their sum.
3. Print only the result in this format:
   The sum of 2 and 3 is: 5
4. Use only one Scanner object.
5. Do not print input prompts or additional messages.
""")


print("\n===== SELF-CORRECTION TEST =====")

print("Execution Status:", result["execution_status"])

print("Correction Attempts:", result["correction_attempts"])

print(result["testing_result"])
