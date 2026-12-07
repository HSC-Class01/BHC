import io
import json
import unittest
from unittest.mock import patch
from agent import answer, fetch


def row(month, count, patient, cause='불명'):
    return dict(OCCRNC_YEAR='2024', OCCRNC_MM=str(month), OCCRNC_CNT=str(count), PATNT_CNT=str(patient), OCCRNC_VIRS=cause)


class AgentTests(unittest.TestCase):
    def test_month_and_peak(self):
        data = [row(4, 2, 8), row(4, 3, 6, '진행중'), row(5, 1, 20)]
        self.assertIn('5건 / 환자 14명', answer('2024년 4월 식중독', lambda: data))
        self.assertIn('5월: 1건', answer('2024년 환자 최다', lambda: data))
        self.assertIn('0건을 뜻하지 않음', answer('2024년 8월', lambda: data))

    def test_paging(self):
        def page(rows):
            return io.BytesIO(json.dumps({'I2850': {'total_count': '1001', 'row': rows, 'RESULT': {'CODE':'INFO-000'}}}).encode())
        with patch('agent.urlopen', side_effect=[page([row(1,1,1)] * 1000), page([row(2,1,1)])]) as http:
            self.assertEqual(len(fetch('fake')), 1001)
            self.assertTrue(http.call_args.args[0].endswith('/1001/2000'))

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            answer('2024년', lambda: [row(1,1,1)] * 2)
