
from dataclasses import dataclass
from typing import Callable, Any


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    handler: Callable[..., Any]
    required_args: frozenset[str]
    optional_args: frozenset[str]


class ToolRegistry:

    def __init__(self):
        self._tools = {}

    # =========================================
    # 1. REGISTER TOOL
    # =========================================

    def register(
        self,
        name: str,
        description: str,
        handler: Callable[..., Any],
        required_args=None,
        optional_args=None
    ):

        if not name or not isinstance(name, str):
            raise ValueError("Tool name must be a non-empty string.")

        if name in self._tools:
            raise ValueError(f"Tool already registered: {name}")

        if not callable(handler):
            raise ValueError("Tool handler must be callable.")

        required = frozenset(required_args or [])
        optional = frozenset(optional_args or [])

        if required.intersection(optional):
            raise ValueError(
                "An argument cannot be both required and optional."
            )

        self._tools[name] = ToolSpec(
            name=name,
            description=description,
            handler=handler,
            required_args=required,
            optional_args=optional
        )

        return True

    # =========================================
    # 2. DISCOVER ALL TOOLS
    # =========================================

    def list_tools(self):

        return [
            {
                "name": tool.name,
                "description": tool.description,
                "required_args": sorted(tool.required_args),
                "optional_args": sorted(tool.optional_args)
            }
            for tool in self._tools.values()
        ]

    # =========================================
    # 3. GET TOOL
    # =========================================

    def get_tool(self, name: str):

        return self._tools.get(name)

    # =========================================
    # 4. INVOKE TOOL
    # =========================================

    def invoke(self, name: str, **arguments):

        tool = self.get_tool(name)

        if tool is None:
            return {
                "ok": False,
                "error": f"Tool not found: {name}"
            }

        supplied_args = set(arguments)

        missing_args = tool.required_args - supplied_args

        allowed_args = tool.required_args | tool.optional_args

        unexpected_args = supplied_args - allowed_args

        if missing_args:
            return {
                "ok": False,
                "error": f"Missing required arguments: {sorted(missing_args)}"
            }

        if unexpected_args:
            return {
                "ok": False,
                "error": f"Unexpected arguments: {sorted(unexpected_args)}"
            }

        try:

            result = tool.handler(**arguments)

            return {
                "ok": True,
                "tool": name,
                "result": result
            }

        except Exception as error:

            return {
                "ok": False,
                "tool": name,
                "error": str(error)
            }

    # =========================================
    # 5. CHECK TOOL EXISTENCE
    # =========================================

    def has_tool(self, name: str):

        return name in self._tools
