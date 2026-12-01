
import requests
import re

class ReviewAgent:

    def __init__(self):
        self.model = "qwen2.5-coder:1.5b"
        self.ollama_url = "http://localhost:11434/api/chat"

    def review_code(self, code, test_result, requirements):

        if not isinstance(test_result, str):
            return (
                "===== REVIEW DECISION =====\n"
                "Final Decision: REJECTED\n"
                "Reason: Testing report is missing or invalid."
            )

        # ==========================================
        # 1. Rule-Based Testing Validation
        # ==========================================

        summary_match = re.search(
            r"Total Test Cases:\s*(\d+).*?"
            r"Passed:\s*(\d+).*?"
            r"Failed:\s*(\d+)",
            test_result,
            re.DOTALL | re.IGNORECASE
        )

        # Reject if actual testing results are unavailable
        if not summary_match:
            return (
                "===== REVIEW DECISION =====\n"
                "Final Decision: REJECTED\n"
                "Reason: Valid testing summary not found. "
                "Testing results could not be verified."
            )

        total = int(summary_match.group(1))
        passed = int(summary_match.group(2))
        failed = int(summary_match.group(3))

        # Check for compilation or execution failures
        execution_failure = re.search(
            r"COMPILATION FAILED|EXECUTION FAILED|"
            r"FAIL:\s*Java",
            test_result,
            re.IGNORECASE
        )

        # Check individual test-case failures
        test_failure = re.search(
            r'"status"\s*:\s*"FAIL"',
            test_result,
            re.IGNORECASE
        )

        # Reject if compilation, execution or testing fails
        if (
            total == 0
            or failed > 0
            or passed != total
            or execution_failure
            or test_failure
        ):
            return (
                "===== REVIEW DECISION =====\n"
                "Final Decision: REJECTED\n\n"
                "Reason: Testing validation failed.\n"
                f"Total Test Cases: {total}\n"
                f"Passed: {passed}\n"
                f"Failed: {failed}\n\n"
                "The code cannot be approved until "
                "all tests pass successfully."
            )

        # ==========================================
        # 2. LLM-Based Code Review
        # ==========================================

        prompt = f"""
        You are a Review Agent in a multi-agent AI system.

        Review the generated Java source code carefully.

        Evaluate:
        1. Code quality
        2. Readability
        3. Maintainability
        4. Security concerns
        5. Whether requirements are satisfied

        Requirements:
        {requirements}

        Testing Agent Report:
        {test_result}

        Source Code:
        {code}

        All reported test cases have passed.

        Provide:
        - Overall review
        - Strengths
        - Weaknesses
        - Recommended improvements
        - Final decision: APPROVED or NEEDS IMPROVEMENT

        Do not claim that you performed compilation or execution.
        Base your review on the supplied testing report.
        """

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "stream": False
        }

        response = requests.post(
            self.ollama_url,
            json=payload,
            timeout=600
        )

        response.raise_for_status()

        result = response.json()

        review_result = result["message"]["content"]

        return (
            "===== REVIEW DECISION =====\n"
            "Testing Validation: PASSED\n"
            f"Total Test Cases: {total}\n"
            f"Passed: {passed}\n"
            f"Failed: {failed}\n\n"
            "===== LLM CODE REVIEW =====\n"
            f"{review_result}"
        )
