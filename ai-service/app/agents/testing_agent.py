
import requests
import subprocess
import tempfile
import re
import json
from pathlib import Path


class TestingAgent:

    def __init__(self):
        self.model = "qwen2.5-coder:1.5b"
        self.ollama_url = "http://localhost:11434/api/chat"

    # ==================================================
    # 1. COMMON HELPER METHODS
    # ==================================================

    def clean_java_code(self, code):

        code = code.strip()

        code_match = re.search(
            r"```(?:java)?\s*(.*?)```",
            code,
            re.DOTALL | re.IGNORECASE
        )

        if code_match:
            code = code_match.group(1).strip()

        return code

    def extract_java_files(self, code):

        if isinstance(code, dict):
            return code

        code_blocks = re.findall(
            r"```(?:java)?[ \t]*\r?\n(.*?)```",
            code,
            re.DOTALL | re.IGNORECASE
        )

        if not code_blocks:
            code_blocks = [code.strip()]

        java_files = {}

        filename_pattern = re.compile(
            r"^[ \t]*//[ \t]*([\w$.-]+\.java)[ \t]*$"
        )

        for block in code_blocks:

            lines = block.strip().splitlines()

            current_filename = None
            current_source = []

            def save_current_file():

                if current_filename and current_source:
                    java_files[current_filename] = (
                        "\n".join(current_source).strip()
                    )

            for line in lines:

                match = filename_pattern.match(line)

                if match:

                    save_current_file()

                    current_filename = match.group(1)
                    current_source = []

                else:
                    current_source.append(line)

            save_current_file()

            # If no filename comments were found,
            # identify the Java class name.

            if not any(
                filename_pattern.match(line)
                for line in lines
            ):

                source = block.strip()

                class_match = re.search(
                    r"\b(?:public\s+)?"
                    r"(?:(?:abstract|final|sealed)\s+)?"
                    r"(?:class|interface|enum|record)\s+"
                    r"([A-Za-z_$][\w$]*)",
                    source
                )

                if class_match:
                    filename = class_match.group(1) + ".java"
                else:
                    filename = (
                        f"GeneratedFile{len(java_files) + 1}.java"
                    )

                java_files[filename] = source

        return java_files

    def has_main_method(self, code):

        pattern = (
            r"\bpublic\s+static\s+void\s+main\s*"
            r"\(\s*String\s*\[\s*\]\s+\w+\s*\)"
        )

        return bool(re.search(pattern, code))

    def get_class_and_package(self, code):

        package_match = re.search(
            r"^\s*package\s+([\w.]+)\s*;",
            code,
            re.MULTILINE
        )

        package_name = (
            package_match.group(1)
            if package_match else None
        )

        class_match = re.search(
            r"\bpublic\s+"
            r"(?:(?:abstract|final|sealed)\s+)?"
            r"class\s+([A-Za-z_$][\w$]*)",
            code
        )

        if not class_match:
            return None, package_name

        return class_match.group(1), package_name


    # ==================================================
    # 2. GENERATE METHOD TEST CASES
    # ==================================================

    def generate_method_test_cases(self, code, requirements):

        prompt = f"""
You are a Java Testing Agent.

Generate 4 test cases for the Java class.

Requirements:
{requirements}

Java Code:
{code}

Return ONLY valid JSON in this format:

{{
    "test_cases": [
        {{
            "method": "add",
            "arguments": [10, 5],
            "expected_output": "15"
        }}
    ]
}}

Rules:

1. Generate test cases for actual methods in the class.
2. Use valid arguments matching method parameter types.
3. Expected output must be the correct method return value.
4. Do not include methods that do not exist.
5. For this version, use integer arguments only.
6. Return only JSON.
"""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "format": "json"
        }

        response = requests.post(
            self.ollama_url,
            json=payload,
            timeout=600
        )

        response.raise_for_status()

        generated_result = json.loads(
            response.json()["message"]["content"]
        )

        test_cases = generated_result.get("test_cases")

        if not isinstance(test_cases, list) or not test_cases:
            raise ValueError(
                "No valid method test cases generated."
            )

        for test_case in test_cases:

            if not isinstance(test_case, dict):
                raise ValueError(
                    "Invalid method test case format."
                )

            if not isinstance(test_case.get("method"), str):
                raise ValueError(
                    "Method name must be a string."
                )

            if not isinstance(test_case.get("arguments"), list):
                raise ValueError(
                    "Arguments must be a list."
                )

            if not isinstance(
                test_case.get("expected_output"), str
            ):
                raise ValueError(
                    "Expected output must be a string."
                )

        return test_cases

    # ==================================================
    # 3. EXECUTE ONE JAVA METHOD TEST CASE
    # ==================================================

    def execute_method_test_case(self, code, test_case):

        code = self.clean_java_code(code)

        method = test_case.get("method")
        arguments = test_case.get("arguments")

        if not isinstance(method, str) or not re.fullmatch(
            r"[A-Za-z_$][A-Za-z0-9_$]*",
            method
        ):
            return "FAIL: Invalid Java method name."

        if not isinstance(arguments, list):
            return "FAIL: Arguments must be a list."

        if not all(type(arg) is int for arg in arguments):
            return "FAIL: Only integer arguments are supported."

        class_name, package_name = self.get_class_and_package(code)

        if not class_name:
            return "FAIL: Could not identify a public Java class."

        full_class_name = (
            f"{package_name}.{class_name}"
            if package_name else class_name
        )

        argument_string = ", ".join(
            str(arg) for arg in arguments
        )

        with tempfile.TemporaryDirectory() as temp_dir:

            temp_path = Path(temp_dir)

            source_dir = temp_path

            if package_name:
                source_dir = temp_path.joinpath(
                    *package_name.split(".")
                )

                source_dir.mkdir(
                    parents=True,
                    exist_ok=True
                )

            java_file = source_dir / f"{class_name}.java"

            java_file.write_text(
                code,
                encoding="utf-8"
            )

            runner_name = "MethodTestRunner"

            runner_code = f"""
{f"package {package_name};" if package_name else ""}

public class {runner_name} {{

    public static void main(String[] args) {{

        {full_class_name} instance = new {full_class_name}();

        System.out.println(
            instance.{method}({argument_string})
        );
    }}
}}
"""

            runner_file = source_dir / f"{runner_name}.java"

            runner_file.write_text(
                runner_code,
                encoding="utf-8"
            )

            # Compile Java class and test runner.

            try:

                compile_result = subprocess.run(
                    [
                        "javac",
                        "-encoding",
                        "UTF-8",
                        "-d",
                        str(temp_path),
                        str(java_file),
                        str(runner_file)
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    stdin=subprocess.DEVNULL
                )

            except subprocess.TimeoutExpired:
                return "FAIL: Java compilation timed out."

            except FileNotFoundError:
                return "FAIL: javac compiler was not found."

            if compile_result.returncode != 0:
                return (
                    "COMPILATION FAILED\n"
                    + compile_result.stderr
                )

            runner_full_name = (
                f"{package_name}.{runner_name}"
                if package_name else runner_name
            )

            # Execute generated test runner.

            try:

                execution_result = subprocess.run(
                    [
                        "java",
                        "-cp",
                        str(temp_path),
                        runner_full_name
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    stdin=subprocess.DEVNULL
                )

            except subprocess.TimeoutExpired:
                return "FAIL: Java method execution timed out."

            except FileNotFoundError:
                return "FAIL: Java runtime was not found."

            if execution_result.returncode != 0:
                return (
                    "EXECUTION FAILED\n"
                    + execution_result.stderr
                )

            return execution_result.stdout.strip()

    # ==================================================
    # 4. RUN AND COMPARE METHOD TEST CASES
    # ==================================================

    def run_method_test_cases(self, code, test_cases):

        results = []

        for index, test_case in enumerate(
            test_cases,
            start=1
        ):

            expected_output = (
                test_case["expected_output"].strip()
            )

            actual_output = self.execute_method_test_case(
                code,
                test_case
            )

            successful_execution = not (
                actual_output.startswith("FAIL:")
                or actual_output.startswith("COMPILATION FAILED")
                or actual_output.startswith("EXECUTION FAILED")
            )

            status = (
                "PASS"
                if successful_execution
                and actual_output == expected_output
                else "FAIL"
            )

            results.append(
                {
                    "test_case": index,
                    "method": test_case["method"],
                    "arguments": test_case["arguments"],
                    "expected_output": expected_output,
                    "actual_output": actual_output,
                    "status": status
                }
            )

        return results

    # ==================================================
    # 5. COMPILE AND EXECUTE STANDALONE JAVA PROGRAMS
    # ==================================================

    def execute_java_code(self, code, input_data=""):

        # Extract all Java files.

        if isinstance(code, dict):
            java_files = code
        else:
            java_files = self.extract_java_files(code)

        if not java_files:
            return "FAIL: No Java source files found."

        with tempfile.TemporaryDirectory() as temp_dir:

            temp_path = Path(temp_dir)

            source_files = []
            main_class = None

            for filename, source in java_files.items():

                # Identify package declaration.

                package_match = re.search(
                    r"^\s*package\s+([\w.]+)\s*;",
                    source,
                    re.MULTILINE
                )

                package_name = (
                    package_match.group(1)
                    if package_match else None
                )

                # Create package directory.

                source_dir = temp_path

                if package_name:

                    source_dir = temp_path.joinpath(
                        *package_name.split(".")
                    )

                    source_dir.mkdir(
                        parents=True,
                        exist_ok=True
                    )

                # Save Java source file.

                java_file = source_dir / filename

                java_file.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                java_file.write_text(
                    source,
                    encoding="utf-8"
                )

                source_files.append(str(java_file))

                # Identify main class.

                if self.has_main_method(source):

                    class_name = Path(filename).stem

                    main_class = (
                        f"{package_name}.{class_name}"
                        if package_name else class_name
                    )

            if not main_class:
                return (
                    "FAIL: No public static void main() "
                    "method found."
                )

            # Compile every Java source file together.

            try:

                compile_result = subprocess.run(
                    [
                        "javac",
                        "-encoding",
                        "UTF-8",
                        "-d",
                        str(temp_path),
                        *source_files
                    ],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    stdin=subprocess.DEVNULL
                )

            except subprocess.TimeoutExpired:
                return "FAIL: Java compilation timed out."

            except FileNotFoundError:
                return "FAIL: javac compiler was not found."

            if compile_result.returncode != 0:
                return (
                    "COMPILATION FAILED\n"
                    + compile_result.stderr
                )

            # Execute main class.

            try:

                execution_result = subprocess.run(
                    [
                        "java",
                        "-cp",
                        str(temp_path),
                        main_class
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    input=input_data
                )

            except subprocess.TimeoutExpired:
                return "FAIL: Java program execution timed out."

            except FileNotFoundError:
                return "FAIL: Java runtime was not found."

            if execution_result.returncode != 0:
                return (
                    "EXECUTION FAILED\n"
                    + execution_result.stderr
                )

            return (
                "COMPILATION: SUCCESS\n"
                "EXECUTION: SUCCESS\n"
                f"OUTPUT:\n{execution_result.stdout}\n"
                f"ERROR OUTPUT:\n{execution_result.stderr}"
            )

    # ==================================================
    # 6. GENERATE CONSOLE INPUT TEST CASES
    # ==================================================

    def generate_test_cases(self, code, requirements):

        reads_input = bool(
            re.search(
                r'\b(nextInt|nextLine|nextDouble|nextFloat|'
                r'nextLong|nextBoolean|next)\s*\(',
                code
            )
        )

        prompt = f"""
You are a Java Testing Agent.

Generate exactly 3 meaningful test cases.

Requirements:
{requirements}

Java Source Code:
{code}

Return ONLY valid JSON:

{{
    "test_cases": [
        {{
            "input": "1\\n2\\n",
            "expected_output": "3"
        }}
    ]
}}

STRICT RULES:

1. Read the Java code carefully.
2. Identify how many inputs the program requires.
3. Every test case MUST provide all required inputs.
4. NEVER generate empty input when the program reads input.
5. Include normal, zero and negative-number cases when appropriate.
6. expected_output must contain ONLY the actual console output.
7. NEVER include labels such as "Expected output:".
8. NEVER include explanations or Markdown.
9. Include program prompts in expected_output only if the Java program prints them.
10. Do not invent output that the program does not print.
11. Match the exact Java output.
12. Do not include invalid JSON.
"""

        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "format": "json",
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

        generated_result = json.loads(
            response.json()["message"]["content"]
        )

        test_cases = generated_result.get("test_cases")

        if not isinstance(test_cases, list):
            raise ValueError("Invalid test cases generated.")

        if not test_cases:
            raise ValueError("No test cases generated.")

        validated_cases = []

        for test_case in test_cases:

            if not isinstance(test_case, dict):
                continue

            input_data = test_case.get("input")
            expected_output = test_case.get("expected_output")

            if not isinstance(input_data, str):
                continue

            if not isinstance(expected_output, str):
                continue

            # Reject empty input when the Java program
            # requires console input.

            if reads_input and not input_data.strip():

                print(
                    "Testing Agent: Rejected test case "
                    "because required input is missing."
                )

                continue

            # Remove accidental explanatory labels.

            expected_output = re.sub(
                r'^\s*expected\s+output\s*:\s*',
                '',
                expected_output,
                flags=re.IGNORECASE
            )

            expected_output = expected_output.strip()

            if not expected_output:
                continue

            validated_cases.append(
                {
                    "input": input_data,
                    "expected_output": expected_output
                }
            )

        if not validated_cases:
            raise ValueError(
                "No valid test cases remained after validation."
            )

        print(
            "\nTesting Agent: Valid test cases:",
            len(validated_cases)
        )

        return validated_cases

    # ==================================================
    # 7. RUN AND COMPARE CONSOLE TEST CASES
    # ==================================================

    
    def run_test_cases(self, code, test_cases):

        results = []

        for index, test_case in enumerate(
            test_cases,
            start=1
        ):

            input_data = test_case["input"]

            expected_output = str(
                test_case["expected_output"]
            ).strip()

            execution_report = self.execute_java_code(
                code,
                input_data=input_data
            )

            if not execution_report.startswith(
                "COMPILATION: SUCCESS\nEXECUTION: SUCCESS"
            ):

                results.append({
                    "test_case": index,
                    "input": input_data,
                    "expected_output": expected_output,
                    "actual_output": execution_report,
                    "status": "FAIL"
                })

                continue

            actual_output = (
                execution_report.split("OUTPUT:\n", 1)[1]
                .split("\nERROR OUTPUT:", 1)[0]
                .strip()
            )

            # Normalize output
            normalized_actual = " ".join(
                actual_output.split()
            )

            normalized_expected = " ".join(
                expected_output.split()
            )

            # Check exact output or output ending with expected result
            status = (
                "PASS"
                if (
                    normalized_actual == normalized_expected
                    or normalized_actual.endswith(
                        normalized_expected
                    )
                )
                else "FAIL"
                )

            results.append({
                "test_case": index,
                "input": input_data,
                "expected_output": expected_output,
                "actual_output": actual_output,
                "status": status
            })

        return results

    # ==================================================
    # 8. COMPLETE TESTING AGENT WORKFLOW
    # ==================================================

    
    def test_code(self, code, requirements):

    # ==========================================
    # 1. EXTRACT JAVA SOURCE FILES
    # ==========================================

        java_files = self.extract_java_files(code)

        if not java_files:
            raise ValueError("No Java source files found.")

        # Combine source files for static analysis

        combined_code = "\n\n".join(
            f"// {filename}\n{source}"
            for filename, source in java_files.items()
        )

        # ==========================================
        # 2. DETECT PROGRAM TYPE
        # ==========================================

        has_main = any(
            self.has_main_method(source)
            for source in java_files.values()
        )

        if has_main:

            print(
                "Testing Agent: Console program detected."
            )

            # Generate console input test cases

            test_cases = self.generate_test_cases(
                combined_code,
                requirements
            )

            print(
                "Testing Agent: Valid test cases:",
                len(test_cases)
            )

            # Execute console test cases

            test_results = self.run_test_cases(
                java_files,
                test_cases
            )

            testing_type = "Multi-File Java Program Testing"

        else:

            print(
                "Testing Agent: Java class method detected."
            )

            primary_code = next(
                iter(java_files.values())
            )

            # Generate method test cases

            test_cases = self.generate_method_test_cases(
                primary_code,
                requirements
            )

            # Execute method test cases

            test_results = self.run_method_test_cases(
                primary_code,
                test_cases
            )

            testing_type = "Java Class Method Testing"

    # ==========================================
    # 3. VALIDATE TEST RESULTS
    # ==========================================

        if not isinstance(test_results, list):

            raise ValueError(
                "Testing execution did not return a valid list."
            )

        # ==========================================
        # 4. CALCULATE TEST COUNTS
        # ==========================================

        passed = sum(
            1
            for result in test_results
            if isinstance(result, dict)
            and str(result.get("status", "")).upper() == "PASS"
        )

        failed = sum(
            1
            for result in test_results
            if isinstance(result, dict)
            and str(result.get("status", "")).upper() == "FAIL"
        )

        total = len(test_results)

        if total == 0:
            raise ValueError("No test cases were executed.")

        print("\n===== TEST SUMMARY =====")
        print("Total Test Cases:", total)
        print("Passed:", passed)
        print("Failed:", failed)

    # Convert execution results into JSON

        execution_report = json.dumps(
            test_results,
            indent=4
        )

    # ==========================================
    # 5. LLM STATIC ANALYSIS
    # ==========================================

        prompt = f"""
            You are a Testing Agent in a multi-agent AI system.

            Perform static analysis of all Java source files.

            Check:

            1. Logical errors
            2. Missing functionality
            3. Edge cases
            4. Whether requirements are satisfied

            Requirements:
            {requirements}

            Source Code:
            {combined_code}

            Actual {testing_type} Results:
            {execution_report}

            The actual execution results are authoritative.

            Do not claim additional compilation or execution.
            Do not contradict actual PASS/FAIL results.
            Do not invent errors.

            Return:

            - Static analysis observations
            - Identified logical errors
            - Suggested corrections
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

        static_result = response.json()["message"]["content"]

    # ==========================================
    # 6. FINAL TESTING REPORT
    # ==========================================

        return (
            f"===== {testing_type.upper()} =====\n"
            f"Total Test Cases: {total}\n"
            f"Passed: {passed}\n"
            f"Failed: {failed}\n\n"
            f"{execution_report}\n\n"
                "===== LLM STATIC ANALYSIS =====\n"
            f"{static_result}"
        )
