import sys
from ai_core.router import classify_query

if __name__ == "__main__":
    test_queries = [
        "안녕하세요 오늘 날씨 어때요?",
        "Python에서 REST API 호출할 때 401 에러 나는데 헤더 설정 예제 알려줘.",
        "A 요금제와 B 요금제 중 어떤 것이 이득인가?"
    ]
    
    print("=== gemma4:e2b 라우팅 추론 테스트 ===")
    for q in test_queries:
        print(f"\n[질문]: {q}")
        res = classify_query(q)
        print(f"[결과]: {res}")
