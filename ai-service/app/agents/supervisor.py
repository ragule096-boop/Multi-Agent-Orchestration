
import re

from app.agents.planner import PlannerAgent
from app.agents.coding_agent import CodingAgent
from app.agents.testing_agent import TestingAgent
from app.agents.review_agent import ReviewAgent

from app.tools.tool_registry import ToolRegistry
from app.tools.java_tools import register_java_tools
from app.tools.tool_selector import ToolSelector


class SupervisorAgent:

    MAX_CORRECTION_ATTEMPTS = 3

    def __init__(self):

        self.planner = PlannerAgent()
        self.coder = CodingAgent()
        self.tester = TestingAgent()
        self.reviewer = ReviewAgent()

        # Initialize Tool Registry

        self.tool_registry = ToolRegistry()

        register_java_tools(
            self.tool_registry,
            self.tester
        )

        # Initialize Tool Selector after registering tools

        self.tool_selector = ToolSelector(
            self.tool_registry
        )

    # ==========================================
    # 1. GET TEST COUNTS
    # ==========================================

    def get_test_counts(self, test_result):

        if test_result is None:
            return None, None

        if isinstance(test_result, dict):

            if test_result.get("ok") is False:
                return None, None

            if "result" in test_result:
                return self.get_test_counts(
                    test_result["result"]
                )

            passed = test_result.get("passed")
            failed = test_result.get("failed")

            if passed is not None and failed is not None:

                return int(passed), int(failed)

            test_cases = test_result.get(
                "test_cases", []
            )

            if isinstance(test_cases, list) and test_cases:

                passed = sum(
                    1 for case in test_cases
                    if isinstance(case, dict)
                    and str(
                        case.get("status", "")
                    ).upper() == "PASS"
                )

                failed = sum(
                    1 for case in test_cases
                    if isinstance(case, dict)
                    and str(
                        case.get("status", "")
                    ).upper() == "FAIL"
                )

                return passed, failed

            return None, None

        if isinstance(test_result, str):

            passed_match = re.search(
                r"Passed:\s*(\d+)",
                test_result,
                re.IGNORECASE
            )

            failed_match = re.search(
                r"Failed:\s*(\d+)",
                test_result,
                re.IGNORECASE
            )

            if passed_match and failed_match:

                return (
                    int(passed_match.group(1)),
                    int(failed_match.group(1))
                )

        return None, None

    # ==========================================
    # 2. CHECK WHETHER TESTS PASSED
    # ==========================================

    def tests_passed(self, test_result):

        passed, failed = self.get_test_counts(
            test_result
        )

        return (
            passed is not None
            and failed is not None
            and passed > 0
            and failed == 0
        )

    # ==========================================
    # 3. EXTRACT ERROR FEEDBACK
    # ==========================================

    def extract_error_feedback(self, test_result):

        if test_result is None:
            return "Testing Agent returned no result."

        if not isinstance(test_result, str):
            test_result = str(test_result)

        # Remove LLM static analysis because
        # actual compiler and execution errors
        # should guide correction.

        actual_result = re.split(
            r"===== LLM STATIC ANALYSIS =====",
            test_result,
            maxsplit=1,
            flags=re.IGNORECASE
        )[0]

        feedback = (
            "Correct the Java code using the following "
            "actual testing feedback.\n\n"
        )

        feedback += actual_result

        # Compiler errors

        if re.search(
            r"COMPILATION FAILED|cannot find symbol|"
            r"error:",
            actual_result,
            re.IGNORECASE
        ):

            feedback += """

COMPILER CORRECTION RULES:

1. Fix all Java compilation errors.
2. Add missing imports.
3. If Scanner is used, include:
   import java.util.Scanner;
4. Check class names and method names.
5. Correct static and non-static method calls.
6. Return complete compilable Java source code.
"""

        # Scanner-specific correction

        if re.search(
            r"Scanner|nextInt|nextLine|"
            r"cannot find symbol",
            actual_result,
            re.IGNORECASE
        ):

            feedback += """

SCANNER CORRECTION:

If the program reads input using Scanner,
make sure the following import exists:

import java.util.Scanner;

Create the Scanner using:

Scanner sc = new Scanner(System.in);

Read the required inputs correctly.
"""

        # Output mismatch

        if re.search(
            r"OUTPUT MISMATCH|EXPECTED:|ACTUAL:",
            actual_result,
            re.IGNORECASE
        ):

            feedback += """

OUTPUT CORRECTION:

1. Match the expected output exactly.
2. Do not print unnecessary prompts.
3. Do not print explanations unless requested.
4. Remove extra spaces and unnecessary messages.
5. Preserve the required input and output behavior.
"""

        feedback += """

GENERAL RULES:

1. Do not change the original requirements.
2. Do not remove required functionality.
3. Do not introduce unnecessary classes.
4. Do not use placeholder implementations.
5. Return the complete corrected Java code.
"""

        return feedback

    # ==========================================
    # 4. RUN TESTING TOOL
    # ==========================================

    def run_testing_tool(self, code, requirements):

        print("\nSupervisor: Invoking java.test tool")

        tool_result = self.tool_registry.invoke(
            "java.test",
            code=code,
            requirements=requirements
        )

        print(
            "\nDEBUG - Tool Result Type:",
            type(tool_result)
        )

        print(
            "DEBUG - Tool Result:",
            repr(tool_result)[:2000]
        )

        if not isinstance(tool_result, dict):

            return (
                "TOOL INVOCATION FAILED: "
                "ToolRegistry returned an invalid response."
            )

        if not tool_result.get("ok"):

            return (
                "TOOL INVOCATION FAILED: "
                + str(
                    tool_result.get(
                        "error",
                        "Unknown error"
                    )
                )
            )

        result = tool_result.get("result")

        if result is None:

            return (
                "TESTING AGENT ERROR: "
                "TestingAgent returned None."
            )

        return result

    # ==========================================
    # 5. EXECUTE TASK
    # ==========================================

    def execute_task(self, task):

        print("\nSupervisor: Starting task execution")

        # STEP 1: PLANNING

        print("\nSupervisor: Calling Planner Agent")

        plan = self.planner.create_plan(task)

        print("\nPlan Generated:\n")
        print(plan)

        coding_task = (
            task
            + "\n\nImplementation Plan:\n"
            + str(plan)
        )

        # STEP 2: INITIAL CODE GENERATION

        print("\nSupervisor: Calling Coding Agent")

        code = self.coder.generate_code(
            coding_task
        )

        print("\nCode Generated")

        # DEBUG: GENERATED JAVA CODE

        print(
            "\n===== DEBUG: GENERATED JAVA CODE ====="
        )

        print(code)

        # DEBUG: MAIN METHOD DETECTION

        print(
            "\n===== DEBUG: MAIN METHOD DETECTION ====="
        )

        main_detected = self.tester.has_main_method(
            code
        )

        print(
            "Main Method Detected:",
            main_detected
        )

        # STEP 3: DYNAMIC TOOL SELECTION

        print(
            "\nSupervisor: Selecting appropriate tool"
        )

        selected_tool = self.tool_selector.select_tool(
            task
        )

        if selected_tool is None:

            return {
                "task": task,
                "plan": plan,
                "selected_tool": None,
                "generated_code": code,
                "testing_result": "No suitable tool found.",
                "review_result": None,
                "correction_attempts": 0,
                "execution_status": "TOOL_NOT_FOUND"
            }

        print(
            "\nSupervisor: Selected Tool:",
            selected_tool
        )

        test_result = None
        correction_attempts = 0

        # STEP 4: TOOL EXECUTION

        if selected_tool == "java.execute":

            print(
                "\nSupervisor: Calling Java Execution Tool"
            )

            tool_result = self.tool_registry.invoke(
                "java.execute",
                code=code
            )

            if tool_result.get("ok"):

                test_result = tool_result.get("result")

            else:

                test_result = (
                    "TOOL INVOCATION FAILED: "
                    + str(tool_result.get("error"))
                )

            execution_status = "EXECUTION_ATTEMPTED"

        elif selected_tool == "java.test":

            # TESTING AND SELF-CORRECTION

            while True:

                print(
                    "\nSupervisor: Calling Testing Agent"
                )

                test_result = self.run_testing_tool(
                    code,
                    task
                )

                if isinstance(test_result, dict):

                    test_result = str(test_result)

                if test_result is None:

                    test_result = (
                        "TESTING AGENT ERROR: "
                        "No testing result returned."
                    )

                print("\nTesting Completed")
                print(test_result)

                # CHECK ACTUAL TEST RESULTS

                if self.tests_passed(test_result):

                    print(
                        "\nSupervisor: All tests passed."
                    )

                    break

                # STOP AFTER MAXIMUM ATTEMPTS

                if (
                    correction_attempts
                    >= self.MAX_CORRECTION_ATTEMPTS
                ):

                    print(
                        "\nSupervisor: Maximum correction "
                        "attempts reached."
                    )

                    break

                correction_attempts += 1

                print(
                    f"\nSupervisor: Self-correction attempt "
                    f"{correction_attempts}/"
                    f"{self.MAX_CORRECTION_ATTEMPTS}"
                )

                # EXTRACT ERROR FEEDBACK

                error_message = self.extract_error_feedback(
                    test_result
                )

                print(
                    "\nSupervisor: Sending actual errors "
                    "to Coding Agent."
                )

                # GENERATE CORRECTED CODE

                code = self.coder.generate_code(
                    coding_task,
                    previous_code=code,
                    error_message=error_message
                )

                print(
                    "\nSupervisor: Corrected code generated."
                )

            # DETERMINE TESTING STATUS

            passed, failed = self.get_test_counts(
                test_result
            )

            if passed is not None and failed is not None:

                execution_status = (
                    "TESTS_PASSED"
                    if passed > 0 and failed == 0
                    else "TESTS_FAILED"
                )

            else:

                execution_status = (
                    "TEST_RESULTS_UNAVAILABLE"
                )

        else:

            execution_status = "UNSUPPORTED_TOOL"

        # STEP 5: CODE REVIEW

        print(
            "\nSupervisor: Calling Review Agent"
        )

        if not isinstance(test_result, str):
            test_result = str(test_result)

        review_result = self.reviewer.review_code(
            code,
            test_result,
            task
        )

        print("\nReview Completed")

        # STEP 6: FINAL EXECUTION SUMMARY

        print(
            "\n===== FINAL EXECUTION SUMMARY ====="
        )

        print(
            "Selected Tool:",
            selected_tool
        )

        print(
            "Correction Attempts:",
            correction_attempts
        )

        print(
            "Execution Status:",
            execution_status
        )

        # STEP 7: RETURN RESULTS

        return {
            "task": task,
            "plan": plan,
            "selected_tool": selected_tool,
            "generated_code": code,
            "testing_result": test_result,
            "review_result": review_result,
            "correction_attempts": correction_attempts,
            "execution_status": execution_status
        }
