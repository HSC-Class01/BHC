"""LLM parses a question; only the official API supplies statistics."""
import argparse
import json
import os
from urllib.request import Request, urlopen
from urllib.error import URLError

from agent import answer, fetch

SCHEMA = {'type': 'object', 'properties': {
    'intent': {'type': 'string', 'enum': ['lookup', 'compare', 'peak_cases', 'peak_patients', 'unsupported']},
    'years': {'type': 'array', 'items': {'type': 'integer'}},
    'month': {'type': ['integer', 'null']},
}, 'required': ['intent', 'years', 'month'], 'additionalProperties': False}
HELP = '지원 범위: 연도별·월별 조회, 두 연도 비교, 한 해의 최다 월. 연도를 숫자로 명시해 주세요.'


def interpret(question, key, model):
    payload = {
        'model': model,
        'input': [
            {'role': 'developer', 'content': '한국어 식중독 통계 질문을 조회 조건으로만 변환한다. 명시된 숫자 연도만 추출한다. 지역, 시설, 원인별 필터, 기간 범위, 예측, 상대 연도, 미명시 연도, 두 월 비교, 식중독 통계와 무관한 질문은 unsupported. lookup은 연도 하나와 선택적 월 하나. compare는 연도 둘과 선택적 공통 월 하나. 최다 월은 연도 하나, month null. 환자 수 기준이면 peak_patients, 아니면 peak_cases. 통계 숫자를 생성하지 않는다.'},
            {'role': 'user', 'content': question}],
        'text': {'format': {'type': 'json_schema', 'name': 'statistics_query', 'strict': True, 'schema': SCHEMA}},
        'store': False,
    }
    req = Request('https://api.openai.com/v1/responses', json.dumps(payload).encode(),
                  {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=30) as response:
            result = json.load(response)
        if result.get('status') != 'completed':
            raise ValueError
        parts = [p['text'] for item in result.get('output', []) if item.get('type') == 'message'
                 for p in item.get('content', []) if p.get('type') == 'output_text']
        return json.loads(''.join(parts))
    except (URLError, TimeoutError, ValueError, KeyError, TypeError):
        raise ValueError('LLM 조회 실패: 인증키, 모델 접근 권한 또는 사용량을 확인하세요.') from None


def validate(plan):
    if not isinstance(plan, dict):
        return None
    intent, years, month = (plan.get(k) for k in ('intent', 'years', 'month'))
    if intent not in ('lookup', 'compare', 'peak_cases', 'peak_patients'):
        return None
    if not isinstance(years, list) or len(years) != (2 if intent == 'compare' else 1):
        return None
    if any(type(y) is not int or not 1900 <= y <= 2099 for y in years) or len(set(years)) != len(years):
        return None
    if month is not None and (type(month) is not int or not 1 <= month <= 12 or intent.startswith('peak')):
        return None
    query = ' '.join(f'{y}년' for y in years)
    if month is not None:
        query += f' {month}월'
    if intent.startswith('peak'):
        query += ' 환자 최다' if intent == 'peak_patients' else ' 발생 건수 최다'
    return query


def run(question, planner, loader):
    query = validate(planner(question))
    return answer(query, loader) if query else HELP


def main():
    parser = argparse.ArgumentParser(description='LLM + 식약처 API 식중독 통계 에이전트')
    parser.add_argument('question')
    args = parser.parse_args()
    key, food_key = (os.getenv(k, '').strip() for k in ('OPENAI_API_KEY', 'FOODSAFETY_API_KEY'))
    if not key or not food_key or food_key == 'sample':
        parser.error('OPENAI_API_KEY와 발급받은 FOODSAFETY_API_KEY를 설정하세요.')
    try:
        print(run(args.question, lambda q: interpret(q, key, os.getenv('OPENAI_MODEL', 'gpt-4o-mini')),
                  lambda: fetch(food_key)))
    except (ValueError, KeyError, TypeError):
        print('조회 실패: API 키, 사용 권한, 네트워크 또는 응답 상태를 확인하세요.')
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
