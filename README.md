# 공공데이터 기반 식중독 통계 에이전트

LLM이 한국어 질문을 해석하고, 식품의약품안전처 식품안전나라 Open API I2850에서 가져온 수치를 Python으로 집계합니다. 엑셀은 사용하지 않습니다.

## 실행

Python 3.9 이상에서 `OPENAI_API_KEY`와 `FOODSAFETY_API_KEY`를 환경 변수로 설정한 뒤 실행합니다. 키는 저장소에 올리지 마세요.

```sh
python llm_agent.py "2024년 식중독 환자가 가장 많았던 달은?"
python -m unittest -v
```

출처: [식품안전나라 Open API](https://www.foodsafetykorea.go.kr/api/openApiInfo.do?menu_grp=MENU_GRP31&menu_no=661&svc_no=I2850). 누락 월은 0으로 보지 않으며, API 행 합계는 확정 통계와 다를 수 있습니다.
