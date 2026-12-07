import argparse
import json
import os
import re
from collections import defaultdict
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

SOURCE = '식품의약품안전처 식품안전나라 I2850 (식중독 원인물질별 현황)'
BASE = 'https://openapi.foodsafetykorea.go.kr/api'


def fetch(key, sample=False):
    if not re.fullmatch(r'[A-Za-z0-9_-]+', key):
        raise ValueError('식품안전나라 인증키를 확인하세요.')
    size = 5 if sample else 1000
    start, rows = 1, []
    while True:
        try:
            with urlopen(f'{BASE}/{key}/I2850/json/{start}/{start + size - 1}', timeout=20) as response:
                payload = json.load(response)
        except HTTPError as exc:
            raise ValueError(f'식약처 API가 HTTP {exc.code}를 반환했습니다.') from None
        except (URLError, TimeoutError, ValueError):
            raise ValueError('식약처 API 연결 또는 응답 읽기에 실패했습니다.') from None
        block = payload.get('I2850', payload)
        code = block.get('RESULT', {}).get('CODE')
        if code == 'INFO-200' and start == 1:
            return []
        if code != 'INFO-000':
            raise ValueError('API 요청이 거부되었습니다. 인증키 또는 이용 상태를 확인하세요.')
        total = int(block['total_count'])
        page = block.get('row', [])
        if start == 1:
            expected = total
        if total != expected or len(page) != min(size, max(0, total - start + 1)):
            raise ValueError('조회 중 데이터 건수가 달라졌거나 일부 행이 누락됐습니다.')
        rows.extend(page)
        if sample or len(rows) == total:
            return rows
        start += size


def answer(question, load):
    years = list(dict.fromkeys(map(int, re.findall(r'(?<!\d)((?:19|20)\d{2})\s*년', question))))
    months = list(dict.fromkeys(map(int, re.findall(r'(?<!\d)(\d{1,2})\s*월', question))))
    if (not 1 <= len(years) <= 2 or len(months) > 1 or any(not 1 <= m <= 12 for m in months)
            or re.search(r'부터|까지|~|원인별|지역별|시설별|예측|올해|작년|전년|최근', question)):
        return '예: 2024년 식중독 / 2024년 8월 식중독 / 2023년과 2024년 비교 / 2024년 환자가 가장 많았던 달'
    peak = bool(re.search(r'가장|최다|최대', question))
    if peak and (months or len(years) != 1):
        return '최다 월을 조회할 때는 연도 하나만 입력하세요.'
    grouped = defaultdict(lambda: [0, 0])
    seen = set()
    for row in load():
        y, m = int(row['OCCRNC_YEAR']), int(row['OCCRNC_MM'])
        if y not in years or (months and m != months[0]):
            continue
        identity = y, m, row['OCCRNC_VIRS']
        if identity in seen:
            raise ValueError('동일한 연도·월·원인 행이 중복되어 합산하지 않았습니다.')
        seen.add(identity)
        grouped[y, m][0] += int(row['OCCRNC_CNT'])
        grouped[y, m][1] += int(row['PATNT_CNT'])
    lines = []
    for y in years:
        data = sorted((m, v) for (yy, m), v in grouped.items() if y == yy)
        if not data:
            lines.append(f'{y}년: 조회 조건에 맞는 API 행이 없습니다(0건을 뜻하지 않음).')
        elif peak:
            idx = int('환자' in question)
            best = max(v[idx] for _, v in data)
            lines.append(f'{y}년 조회된 월 중 최다 ({"환자 수" if idx else "발생 건수"} 기준)')
            lines.extend(f'{m}월: {c:,}건 / 환자 {p:,}명' for m, (c,p) in data if (c,p)[idx] == best)
        else:
            c, p = map(sum, zip(*(v for _, v in data)))
            scope = ', '.join(f'{m}월' for m, _ in data)
            lines.append(f'{y}년 ({scope}) API 행 합계: {c:,}건 / 환자 {p:,}명')
    return '\n'.join(lines + [f'출처: {SOURCE}', '원인 미상·진행 중 항목도 포함합니다. 누락 월을 0으로 채우지 않으며 확정 통계와 다를 수 있습니다.'])


def main():
    parser = argparse.ArgumentParser(description='식약처 Open API 기반 식중독 통계 에이전트')
    parser.add_argument('question', nargs='?')
    parser.add_argument('--sample', action='store_true', help='공식 샘플 행만 조회 (합산하지 않음)')
    args = parser.parse_args()
    try:
        if args.sample:
            print(f'공식 샘플 최대 5행(전체 통계 아님) — {SOURCE}')
            for r in fetch('sample', sample=True):
                print(f"{r['OCCRNC_YEAR']}년 {r['OCCRNC_MM']}월 | {r['OCCRNC_VIRS']} | {r['OCCRNC_CNT']}건 | {r['PATNT_CNT']}명")
            return 0
        key = os.environ.get('FOODSAFETY_API_KEY', '').strip()
        if not key or key == 'sample':
            raise ValueError('FOODSAFETY_API_KEY를 설정하세요. 키 없이 확인하려면 --sample을 사용하세요.')
        question = args.question or input('질문> ')
        print(answer(question, lambda: fetch(key)))
        return 0
    except (ValueError, KeyError, TypeError, EOFError) as exc:
        print('조회 실패: ' + (str(exc) if type(exc) is ValueError else '응답 형식 또는 입력을 확인하세요.'))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
