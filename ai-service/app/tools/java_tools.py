
def register_java_tools(registry, testing_agent):

    registry.register(
        name="java.execute",
        description="Compile and execute Java source code.",
        handler=testing_agent.execute_java_code,
        required_args={"code"},
        optional_args={"input_data"}
    )

    registry.register(
        name="java.test",
        description="Generate and execute Java program tests.",
        handler=testing_agent.test_code,
        required_args={"code", "requirements"}
    )
