import requests
import json
import time
from .config import OLLAMA_BASE_URL, ROUTER_MODEL

# ADK Classifier 에이전트와 로컬 Gemma 모델 연동
def classify_query_via_gemma(query: str) -> str:
    prompt = f"""You are a query classifier for an enterprise customer support portal.
Follow these steps to classify the query:
1. Analyze the user query's semantic intent and identify key technical or general terms.
2. Formulate a logical reason for classification (reason).
3. Select the matching category code (category) based on your reasoning.

Categories:
- 'A': CHITCHAT (Greetings, small talk, emotional conversation)
- 'B': TRANSLATION (Translation requests between languages)
- 'C': GENERAL_FAQ (General company rules, vacation guidelines, general FAQ)
- 'D': TECHNICAL_DEV (Programming source code writing, SQL queries, debugging guides)
- 'E': INFRA_OPS (Database/infrastructure/Docker configuration, shell scripts, CLI command guides)

Respond in JSON format ONLY with the following structure. Do not skip the reasoning step. Write the "reason" field in Korean:
{{
  "reason": "질문 분석 내용과 해당 카테고리에 부합하는 상세한 한국어 설명",
  "category": "A" or "B" or "C" or "D" or "E"
}}

User Query: "{query}"
JSON Response:"""

    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": ROUTER_MODEL,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            },
            timeout=15
        )
        if response.status_code == 200:
            result = response.json()
            return result.get("response", "").strip()
        else:
            return json.dumps({"category": "D", "reason": f"Ollama HTTP error {response.status_code}"})
    except Exception as e:
        return json.dumps({"category": "D", "reason": f"Connection error: {str(e)}"})

from google.adk import Agent

# ADK Classifier 에이전트 선언
classifier_agent = Agent(
    name="ClassifierAgent",
    instruction="사용자 질문을 받으면 classify_query_via_gemma 툴을 호출하여 Simple/Complex 판단 결과를 JSON 포맷으로 얻은 후 반환하십시오. 반드시 JSON 필드 category, reason을 포함해야 합니다.",
    tools=[classify_query_via_gemma]
)

def classify_query(query: str) -> dict:
    """
    Ollama(Gemma) API를 직접 호출하여 질문을 분류하고 1차 라우팅 결정을 내립니다.
    """
    start_time = time.time()
    try:
        result_text = classify_query_via_gemma(query)
        
        # JSON 블록 정리
        if "```json" in result_text:
            result_text = result_text.split("```json")[1].split("```")[0]
        elif "```" in result_text:
            result_text = result_text.split("```")[1].split("```")[0]
            
        data = json.loads(result_text.strip())
        category = data.get("category", "D")
        decision = "Simple" if category in ["A", "B", "C"] else "Complex"
        
        return {
            "decision": decision,
            "category": category,
            "reason": data.get("reason", "N/A"),
            "latency_ms": int((time.time() - start_time) * 1000)
        }
    except Exception as e:
        return {
            "decision": "Complex",
            "category": "D",
            "reason": f"Classifier Error: {str(e)}",
            "latency_ms": int((time.time() - start_time) * 1000)
        }
