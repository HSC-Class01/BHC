# 공공데이터 기반 식중독 통계 에이전트

LLM은 한국어 질문을 해석하고, 식약처 [식품안전나라 I2850 Open API](https://www.foodsafetykorea.go.kr/api/openApiInfo.do?menu_grp=MENU_GRP31&menu_no=661&svc_no=I2850)가 통계 데이터를 제공합니다. 엑셀이나 별도 Python 패키지는 필요하지 않습니다.

## 실행

Python 3.9 이상. [OpenAI](https://platform.openai.com/api-keys)와 [식품안전나라](https://www.foodsafetykorea.go.kr/api/howToUseApi.do?menu_grp=MENU_GRP34&menu_no=687)에서 각자 키를 발급받으세요. 인증키는 커밋하지 마세요.

macOS/Linux: `export OPENAI_API_KEY='발급키'`, `export FOODSAFETY_API_KEY='발급키'`.
Windows PowerShell: `$env:OPENAI_API_KEY = '발급키'`, `$env:FOODSAFETY_API_KEY = '발급키'`.

```sh
python llm_agent.py "2024년 식중독 환자가 가장 많았던 달은?"
python llm_agent.py "2024년 8월 식중독 통계 알려줘"
python llm_agent.py "2023년과 2024년 식중독 통계를 비교해 줘"
python -m unittest -v
```

기본 모델은 `gpt-4o-mini`이며 `OPENAI_MODEL`로 변경할 수 있습니다(Responses API 구조화 출력 지원 필요). 키 없이 식약처 공식 샘플을 확인하려면 `python agent.py --sample`을 실행하세요. 샘플은 합산하지 않습니다.

## 처리 흐름과 한계

질문 → LLM의 조회 조건 JSON → 입력 검증 → 식약처 API 페이지 조회 → 코드로 합산 → 출처와 범위 표시. 질문만 LLM에 전달하므로 개인정보를 입력하지 마세요. 원인 미상·진행 중 행도 포함합니다. 누락 월은 0으로 처리하지 않으며 조회된 합계는 확정 연간 통계가 아닙니다. 두 연도 비교 시 포함 월을 확인하세요. 지역·시설별 조회 및 예측은 지원하지 않습니다.
