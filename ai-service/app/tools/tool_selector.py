
class ToolSelector:

    def __init__(self, tool_registry):
        self.tool_registry = tool_registry

    def select_tool(self, task):

        task = task.lower()

        available_tools = {
            tool["name"]
            for tool in self.tool_registry.list_tools()
        }

        # Choose testing tool when validation is requested
        testing_keywords = [
            "test",
            "testing",
            "verify",
            "validate",
            "unit test"
        ]

        # Choose execution tool when direct execution is requested
        execution_keywords = [
            "execute",
            "run the program",
            "run this code",
            "compile"
        ]

        # Input-based Java programs should use the testing tool
        input_keywords = [
            "scanner",
            "standard input",
            "stdin",
            "read input"
        ]

        if any(word in task for word in input_keywords):
            selected_tool = "java.test"

        elif any(word in task for word in testing_keywords):
            selected_tool = "java.test"

        elif any(word in task for word in execution_keywords):
            selected_tool = "java.execute"

        else:
            # Safe default for generated Java programs
            selected_tool = "java.test"

        if selected_tool not in available_tools:
            return None

        print("\nTool Selector: Selected tool:", selected_tool)

        return selected_tool
