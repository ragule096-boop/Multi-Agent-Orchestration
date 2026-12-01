
import tempfile
import subprocess
from pathlib import Path

files = {
    "Calculator.java": """
public class Calculator {
    public int add(int a, int b) {
        return a + b;
    }
}
""",
    "CalculatorTest.java": """
class CalculatorTest {
    public static void main(String[] args) {
        Calculator calculator = new Calculator();
        System.out.println(calculator.add(10, 5));
    }
}
"""
}

with tempfile.TemporaryDirectory() as temp_dir:

    temp_path = Path(temp_dir)
    source_files = []

    for filename, source in files.items():
        java_file = temp_path / filename
        java_file.write_text(source, encoding="utf-8")
        source_files.append(str(java_file))

    compile_result = subprocess.run(
        ["javac", "-encoding", "UTF-8", "-d", str(temp_path), *source_files],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        print("COMPILATION FAILED")
        print(compile_result.stderr)

    else:
        print("COMPILATION SUCCESS")

        execution_result = subprocess.run(
            ["java", "-cp", str(temp_path), "CalculatorTest"],
            capture_output=True,
            text=True,
            timeout=10
        )

        if execution_result.returncode == 0:
            print("EXECUTION SUCCESS")
            print("OUTPUT:")
            print(execution_result.stdout)
        else:
            print("EXECUTION FAILED")
            print(execution_result.stderr)
