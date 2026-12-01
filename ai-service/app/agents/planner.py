
import requests
import re


class PlannerAgent:

    def __init__(self):
        self.model = "qwen2.5-coder:1.5b"
        self.ollama_url = "http://localhost:11434/api/chat"

    def create_plan(self, task):

        prompt = f"""
You are a Java coding task planner.

Create a simple implementation plan.

Rules:
- Maximum 5 steps.
- One short sentence per step.
- No substeps.
- No Java code.
- No explanations.
- Do not repeat the plan.

Task:
{task}

Return only a numbered list.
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
                "temperature": 0.1,
                "num_predict": 120
            }
        }

        try:

            print("Planner Agent: Generating plan...")

            response = requests.post(
                self.ollama_url,
                json=payload,
                timeout=120
            )

            response.raise_for_status()

            result = response.json()

            raw_plan = result["message"]["content"].strip()

            # Extract only numbered top-level steps
            steps = re.findall(
                r"(?m)^\s*\d+[.)]\s+(.+?)\s*$",
                raw_plan
            )

            # Keep only the first five steps
            steps = steps[:5]

            # Remove markdown formatting
            cleaned_steps = []

            for step in steps:
                step = re.sub(r"\*\*", "", step)
                step = step.strip()

                if step:
                    cleaned_steps.append(step)

            if not cleaned_steps:
                raise ValueError("No valid planning steps generated")

            plan = "\n".join(
                f"{index}. {step}"
                for index, step in enumerate(cleaned_steps, start=1)
            )

            print("Planner Agent: Plan generated successfully")

            return plan

        except requests.exceptions.Timeout:

            print("Planner Agent: Timeout. Using fallback plan.")

        except requests.exceptions.RequestException as error:

            print(f"Planner Agent: Connection error: {error}")

        except (KeyError, ValueError) as error:

            print(f"Planner Agent: Invalid response: {error}")

        return """
1. Analyze the coding requirements.
2. Generate the Java implementation.
3. Compile the Java source code.
4. Execute the test cases.
5. Review the execution results.
"""
