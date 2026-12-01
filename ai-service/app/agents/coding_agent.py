import requests


class CodingAgent:

    def __init__(self):
        self.model = "qwen2.5-coder:1.5b"
        self.ollama_url = "http://localhost:11434/api/chat"

    def generate_code(self, task, previous_code=None, error_message=None):

        prompt = f"""
You are an expert Java Coding Agent in a Multi-Agent AI Orchestration System.

Your responsibility is to generate complete, correct, compilable,
and testable Java source code that follows the user's task exactly.

STRICT JAVA CODING RULES:

1. Generate actual Java source code only.

2. Never return placeholders, TODO comments, pseudocode, JSON,
   or incomplete implementations.

3. Include all required classes, methods, and imports.

4. Use correct Java syntax, data types, and method signatures.

5. Follow Java primitive type rules strictly.

6. NEVER compare primitive variables with null.
   Primitive types include:
   int, double, float, boolean, char, long, short, byte.

7. NEVER generate unnecessary conditions such as:
   num1 == null
   num1 != null
   num1 != num1
   num2 != num2

8. Do not perform NaN checks on integer variables.

9. Scanner.nextInt() returns a primitive int.
   Never use instanceof or null checks on its result.

10. Use Scanner.hasNextInt() only when input validation
    is explicitly required by the user's task.

11. Do not add unnecessary input validation.

12. Do not invent additional restrictions that are not
    mentioned in the user's task.

13. Do not reject valid inputs unless the task explicitly
    requires such restrictions.

14. Do not add unnecessary constructors, methods,
    conditions, or complicated logic.

15. Ensure every variable is declared before use.

16. Ensure all methods are called using the correct arguments.

17. Ensure the program can compile using javac.

18. Follow the user's requirements exactly.

INPUT HANDLING RULES:

19. If the task requires reading input from the user,
    command line, standard input, Scanner, or console,
    the program MUST read actual input from System.in.

20. NEVER hardcode input values when the task requires
    reading values from standard input.

21. For tasks involving integer input, use Scanner and
    nextInt() unless another input method is explicitly
    required or more appropriate.

22. For tasks involving multiple input values,
    read all required values from standard input.

23. Do not assume that test inputs are always positive.
    Support negative numbers and zero unless the task
    explicitly restricts them.

24. If the task requires input, do not replace input
    values with example values such as 5, 3, 10, or 20.

25. Do not print input prompts such as:
    Enter first number:
    Enter second number:
    Enter your choice:

    unless the task explicitly requires prompts.

26. When automated testing is expected, read inputs from
    standard input and print the expected result only.

OUTPUT RULES:

27. Print only the output required by the task.

28. Do not print unnecessary explanations, debug messages,
    status messages, or additional text.

29. Do not add labels to numeric results unless explicitly
    required by the user's task.

30. Ensure output formatting is suitable for automated testing.

MULTI-FILE JAVA RULES:

31. If multiple Java files are required, separate them
    using filename comments.

    Example:

    // Calculator.java
    public class Calculator {{
        // implementation
    }}

    // Main.java
    public class Main {{
        // implementation
    }}

32. Ensure each Java file contains only its own source code.

33. Do not put imports or class declarations from another
    file inside an existing Java class.

34. Do not omit required source files.

35. Use public class names that match their filenames.

36. For simple tasks, prefer a single Main.java file
    unless multiple files are genuinely required.

QUALITY RULES:

37. Generate straightforward, readable Java code.

38. Do not overcomplicate simple tasks.

39. Avoid unnecessary abstraction.

40. Do not claim that the code has been compiled or tested.

41. Return only the complete Java source code.

USER TASK:

{task}
"""

        # Add previous code and errors during self-correction.
        if previous_code and error_message:

            prompt += f"""

PREVIOUS GENERATED JAVA CODE:

{previous_code}

ERRORS AND TESTING FEEDBACK:

{error_message}

SELF-CORRECTION INSTRUCTIONS:

1. Carefully inspect the previous Java code.

2. Identify the actual compilation, logical,
   or execution errors reported by testing.

3. Correct the identified errors.

4. Do not blindly follow incorrect suggestions
   contained in testing or analysis feedback.

5. Verify corrections against the original task requirements.

6. Pay special attention to Java primitive types.

7. Never compare int, double, float, boolean, char,
   long, short, or byte variables with null.

8. Do not repeat invalid conditions from previous code.

9. Do not introduce unnecessary input restrictions.

10. Do not hardcode test case inputs or outputs.

11. If the original task requires console input,
    continue reading values from System.in.

12. Support negative numbers and zero unless the
    original task explicitly restricts them.

13. Preserve all original task requirements.

14. Do not remove required classes or methods.

15. Return all required Java files completely.

16. Keep each Java file separate using filename comments.

17. Ensure program output matches the expected
    testing requirements.

18. Do not add prompts or explanatory output unless
    explicitly required.

19. Do not merely change the output to match a test case.
    Correct the underlying program logic.

20. Return the complete corrected Java source code,
    not explanations or only the changed lines.

Return only the complete corrected Java source code.
"""

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False,
            "options": {
                "temperature": 0.1
            }
        }

        response = requests.post(
            self.ollama_url,
            json=payload,
            timeout=600
        )

        response.raise_for_status()

        result = response.json()

        return result["message"]["content"]