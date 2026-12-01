from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from utils.llm_client import LLMClient


class RateLimited(Exception):
    status_code=429
    def __init__(self,message,headers):
        super().__init__(message)
        self.response=SimpleNamespace(headers=headers)


def client_with(create):
    client=LLMClient.__new__(LLMClient)
    client.provider="groq"
    client.client=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return client


class RetryTests(unittest.TestCase):
    def test_daily_or_minutes_long_limits_do_not_busy_retry(self):
        for headers,message in (({"retry-after":"248"},"limited"),({},"Please try again in 4m7.9s.")):
            create=Mock(side_effect=RateLimited(message,headers))
            with patch("time.sleep") as sleep:
                with self.assertRaises(RateLimited):
                    client_with(create)._create(model="test",messages=[])
                sleep.assert_not_called()
            self.assertEqual(create.call_count,1)

    def test_short_server_backoff_is_respected(self):
        create=Mock(side_effect=[RateLimited("limited",{"retry-after":"3"}),"response"])
        with patch("time.sleep") as sleep:
            self.assertEqual(client_with(create)._create(model="test",messages=[]),"response")
            sleep.assert_called_once_with(4.0)
        self.assertEqual(create.call_count,2)


if __name__=="__main__":
    unittest.main()
