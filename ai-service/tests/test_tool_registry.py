
import unittest

from app.tools.tool_registry import ToolRegistry


class TestToolRegistry(unittest.TestCase):

    def setUp(self):

        self.registry = ToolRegistry()

        def add_numbers(a, b):
            return a + b

        self.registry.register(
            name="math.add",
            description="Add two numbers.",
            handler=add_numbers,
            required_args={"a", "b"}
        )

    def test_register_tool(self):

        self.assertTrue(
            self.registry.has_tool("math.add")
        )

    def test_discover_tools(self):

        tools = self.registry.list_tools()

        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["name"], "math.add")

    def test_get_tool(self):

        tool = self.registry.get_tool("math.add")

        self.assertIsNotNone(tool)

    def test_invoke_tool(self):

        result = self.registry.invoke(
            "math.add",
            a=10,
            b=20
        )

        self.assertTrue(result["ok"])
        self.assertEqual(result["result"], 30)

    def test_missing_tool(self):

        result = self.registry.invoke(
            "math.subtract",
            a=10,
            b=5
        )

        self.assertFalse(result["ok"])

    def test_missing_arguments(self):

        result = self.registry.invoke(
            "math.add",
            a=10
        )

        self.assertFalse(result["ok"])

    def test_unexpected_arguments(self):

        result = self.registry.invoke(
            "math.add",
            a=10,
            b=20,
            c=30
        )

        self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
