import pytest
from unittest.mock import patch, MagicMock
from src.agent.data_scientist import DataScientistAgent
from src.core.context import AppContext

class MockToolCall:
    def __init__(self, id, name, arguments):
        self.id = id
        self.type = "function"
        self.function = MagicMock()
        self.function.name = name
        self.function.arguments = arguments

class MockMessage:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls

@pytest.fixture
def empty_context():
    return AppContext()

def test_scenario_1(empty_context):
    agent = DataScientistAgent()
    
    call_idx = 0
    def mock_chat_with_tools(messages, tools):
        nonlocal call_idx
        if call_idx == 0:
            call_idx += 1
            return MockMessage(tool_calls=[MockToolCall("call_1", "profile_dataset", "{}")])
        else:
            return MockMessage(content="Here is the overview.")
            
    with patch("src.agent.data_scientist.chat_with_tools", side_effect=mock_chat_with_tools):
        result = agent.run("Give me an overview of this dataset.", empty_context)
        
        assert result["status"] == "success"
        assert result["answer"] == "Here is the overview."
        assert len(result["tool_calls"]) == 1
        assert result["tool_calls"][0]["tool"] == "profile_dataset"

def test_scenario_2(empty_context):
    agent = DataScientistAgent()
    
    call_idx = 0
    def mock_chat_with_tools(messages, tools):
        nonlocal call_idx
        if call_idx == 0:
            call_idx += 1
            return MockMessage(tool_calls=[MockToolCall("call_1", "profile_dataset", "{}")])
        elif call_idx == 1:
            call_idx += 1
            return MockMessage(tool_calls=[MockToolCall("call_2", "detect_anomalies", '{"method": "zscore"}')])
        else:
            return MockMessage(content="Anomalies found.")
            
    with patch("src.agent.data_scientist.chat_with_tools", side_effect=mock_chat_with_tools):
        result = agent.run("Find anomalies.", empty_context)
        
        assert result["status"] == "success"
        assert len(result["tool_calls"]) == 2
        assert result["tool_calls"][0]["tool"] == "profile_dataset"
        assert result["tool_calls"][1]["tool"] == "detect_anomalies"

def test_scenario_3(empty_context):
    agent = DataScientistAgent()
    
    responses = [
        MockMessage(tool_calls=[MockToolCall("1", "profile_dataset", "{}")]),
        MockMessage(tool_calls=[MockToolCall("2", "get_suggested_targets", "{}")]),
        MockMessage(tool_calls=[MockToolCall("3", "detect_problem_type", '{"target_column": "churn"}')]),
        MockMessage(tool_calls=[MockToolCall("4", "compare_models", '{"target_column": "churn"}')]),
        MockMessage(content="Random Forest is best.")
    ]
    
    call_idx = 0
    def mock_chat_with_tools(messages, tools):
        nonlocal call_idx
        res = responses[call_idx]
        call_idx += 1
        return res
        
    with patch("src.agent.data_scientist.chat_with_tools", side_effect=mock_chat_with_tools):
        result = agent.run("Which model performs best?", empty_context)
        assert result["status"] == "success"
        assert len(result["tool_calls"]) == 4

def test_scenario_4(empty_context):
    agent = DataScientistAgent()
    
    call_idx = 0
    def mock_chat_with_tools(messages, tools):
        nonlocal call_idx
        if call_idx == 0:
            call_idx += 1
            return MockMessage(tool_calls=[MockToolCall("1", "fake_tool", "{}")])
        else:
            return MockMessage(content="Sorry, tool failed.")
            
    with patch("src.agent.data_scientist.chat_with_tools", side_effect=mock_chat_with_tools):
        result = agent.run("Do a fake thing.", empty_context)
        assert result["status"] == "success"
        assert len(result["tool_calls"]) == 1
        assert result["tool_calls"][0]["status"] == "error"

def test_scenario_5(empty_context):
    agent = DataScientistAgent(max_steps=2)
    
    def mock_chat_with_tools(messages, tools):
        return MockMessage(tool_calls=[MockToolCall("1", "profile_dataset", "{}")])
            
    with patch("src.agent.data_scientist.chat_with_tools", side_effect=mock_chat_with_tools):
        result = agent.run("Loop forever.", empty_context)
        assert result["status"] == "error"
        assert "Max iterations reached" in result["answer"]
        assert len(result["tool_calls"]) == 2

def test_scenario_duplicate_calls(empty_context):
    agent = DataScientistAgent(max_steps=5)
    call_idx = 0
    def mock_chat_with_tools(messages, tools):
        nonlocal call_idx
        call_idx += 1
        if call_idx <= 3:
            return MockMessage(tool_calls=[MockToolCall("1", "fake_tool", "{}")])
        else:
            return MockMessage(content="Ok I'll stop.")
            
    with patch("src.agent.data_scientist.chat_with_tools", side_effect=mock_chat_with_tools):
        result = agent.run("Repeat.", empty_context)
        assert result["status"] == "success"
        assert len(result["tool_calls"]) == 3
        # Third one should be a RepetitionError
        assert "RepetitionError" in str(result["tool_calls"][2]["status"]) or "error" in str(result["tool_calls"][2]["status"])
