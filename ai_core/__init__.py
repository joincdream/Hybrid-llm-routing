import time
from .router import classify_query, classifier_agent
from .agent import run_concierge_agent, run_desk_assistant_agent, run_tech_lead_agent, concierge_agent
from google.adk import Workflow

# GEMINI ADK 2.0 기반 Multi-Agent Workflow 정의 (구조 설계 명세 반영)
# 에이전트 간의 조건부 전이(Simple / Complex) 및 최종 워커 전이 흐름을 오케스트레이션합니다.
hybrid_router_workflow = Workflow(
    name="hybrid_router_workflow",
    edges=[
        ("START", classifier_agent),
        (classifier_agent, {
            "Simple": run_desk_assistant_agent,
            "Complex": concierge_agent
        }),
        (concierge_agent, {
            "Tech-Lead": run_tech_lead_agent,
            "Desk-Assistant": run_desk_assistant_agent
        })
    ]
)

CATEGORY_MAP = {
    "A": "일상 대화 (Chitchat)",
    "B": "다국어 번역 (Translation)",
    "C": "일반 규정/FAQ (General FAQ)",
    "D": "개발 및 디버깅 (Technical Dev)",
    "E": "인프라/OS 장애 (Infra Ops)"
}

def route_and_execute(query: str) -> dict:
    """
    GEMINI ADK Workflow 오케스트레이션 설계에 부합하는 하이브리드 라우팅 흐름을 실행하고
    실시간 답변 스트림(Generator)을 포함한 메타데이터를 반환합니다.
    """
    # 1. 1차 라우팅: ADK ClassifierAgent 실행
    router_result = classify_query(query)
    router_decision = router_result.get("decision", "Complex")
    router_category = router_result.get("category", "D")
    router_reason = router_result.get("reason", "")
    router_latency = router_result.get("latency_ms", 100)
    
    # 디버깅 가독성을 위해 한글 상세 설명 카테고리로 매핑
    category_desc = CATEGORY_MAP.get(router_category, f"미분류 ({router_category})")
    
    # 2. ADK Workflow의 엣지 전이 제어 흐름
    if router_decision == "Simple":
        # ClassifierAgent -- Simple --> DeskAssistantAgent (Ollama)
        answer_stream = run_desk_assistant_agent(query)
        return {
            "router_decision": f"Simple ({category_desc})",
            "model_used": "gemma4:e2b (Desk-Assistant)",
            "routing_latency_ms": router_latency,
            "execution_latency_ms": 0,
            "total_latency_ms": router_latency,
            "cost_usd": 0.0,
            "answer_stream": answer_stream,
            "router_reason": router_reason
        }
    else:
        # ClassifierAgent -- Complex --> ConciergeAgent (Gemini Manager)
        manager_start = time.time()
        manager_result = run_concierge_agent(query)
        target_agent = manager_result.get("target_agent", "Desk-Assistant")
        manager_reason = manager_result.get("reason", "")
        manager_latency = int((time.time() - manager_start) * 1000)
        
        # ConciergeAgent -- 분기 결과 --> 각 워커 에이전트 실행
        if target_agent == "Tech-Lead":
            answer_stream = run_tech_lead_agent(query)
            model_used = "gemini-3.5-flash (Tech-Lead)"
        else:
            answer_stream = run_desk_assistant_agent(query)
            model_used = "gemma4:e2b (Desk-Assistant)"
            
        return {
            "router_decision": f"Complex -> {target_agent} ({category_desc})",
            "model_used": model_used,
            "routing_latency_ms": router_latency + manager_latency,
            "execution_latency_ms": 0,
            "total_latency_ms": router_latency + manager_latency,
            "cost_usd": 0.00015 if "gemini" in model_used.lower() else 0.0,
            "answer_stream": answer_stream,
            "router_reason": f"[1차 라우터]: {router_reason}\n\n[2차 매니저]: {manager_reason}"
        }
