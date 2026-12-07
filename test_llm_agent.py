import io
import json
import unittest
from unittest.mock import Mock, patch
from llm_agent import run, interpret
from test_agent import row


class LLMTests(unittest.TestCase):
    def test_routing(self):
        planner = Mock(return_value={'intent': 'lookup', 'years': [2024], 'month': 4})
        loader = Mock(return_value=[row(4, 2, 8), row(5, 5, 9)])
        self.assertIn('2건 / 환자 8명', run('2024년 벚꽃철 말고 4월 식중독', planner, loader))
        loader.assert_called_once()

    def test_invalid_month_does_not_call_api(self):
        loader = Mock()
        self.assertIn('지원 범위', run('질문', lambda q: {'intent':'lookup','years':[2024], 'month':13}, loader))
        loader.assert_not_called()

    def test_response_format(self):
        plan = {'intent':'peak_patients','years':[2024],'month':None}
        response = {'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':json.dumps(plan)}]}]}
        with patch('llm_agent.urlopen', return_value=io.BytesIO(json.dumps(response).encode())) as http:
            self.assertEqual(interpret('2024년 환자 최다 월', 'test-key', 'test-model'), plan)
            self.assertFalse(json.loads(http.call_args.args[0].data)['store'])
