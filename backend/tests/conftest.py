import json

import pytest

from app.providers.base import Completion


@pytest.fixture
def proposal():
    return {
        "description": "One application server handles all traffic. Recovery takes four hours.",
        "requirements": {"availability_percent": 99.99, "expected_users": 50000},
    }


@pytest.fixture
def draft():
    return {
        "summary": "Recovery time threatens availability.",
        "open_questions": ["How frequently do outages occur?"],
        "findings": [
            {
                "title": "Single point of failure",
                "category": "reliability",
                "severity": "high",
                "severity_rationale": "A four-hour outage would breach the annual target.",
                "observation": "One application server handles all traffic.",
                "impact": "An instance failure stops service.",
                "recommendation": "Provide a second instance with failover.",
                "trade_offs": "Higher hosting cost.",
            }
        ],
    }


class FakeProvider:
    name = "mock"
    model = "test-model"

    def __init__(self, draft):
        self.calls = []
        self.outcomes = [Completion(json.dumps(draft), 100, 75)]

    async def generate(self, system, user, schema, *, max_tokens=2500):
        self.calls.append((system, user, schema))
        result = self.outcomes.pop(0)
        if isinstance(result, Exception):
            raise result
        return result


@pytest.fixture
def provider(draft):
    return FakeProvider(draft)
