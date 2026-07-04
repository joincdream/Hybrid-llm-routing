# Hybrid LLM Routing PoC 계획서
![Hybrid-LLM-Routing-01.png|800](images/Hybrid-LLM-Routing-01.png)
## 1. 개요 및 목적
* **목적**: `gemma4:e2b` (로컬)와 `gemini-3.5-flash` (클라우드)를 연동한 하이브리드 라우팅 프로토타입을 구축하여, 엔터프라이즈 환경에서의 비용 절감률과 Latency 최적화 가능성을 검증합니다.
* **핵심 질문**: "로컬 2B급 모델이 대형 모델로 보내야 할 고난도 질문을 높은 정확도로 골라낼 수 있는가?" 및 "라우팅 추가에 따른 Latency 오버헤드가 허용 범위(50ms 이내)인가?"

## 2. 기술 스택
* **로컬 분류기 (Router)**: `gemma4:e2b` (Ollama)
* **메인 처리 모델 (Cloud)**: `gemini-3.5-flash`
* **개발 언어 및 SDK**: Python 3.10+, Google Gen AI SDK (`google-genai`)
* **API 인증**: Gemini API Key (사용자 제공 예정)

## 3. 라우팅 시나리오 및 흐름

### 3.1. 기본 라우팅 흐름
```mermaid
flowchart TD
    User([유저 쿼리 인입]) --> Router{"gemma4:e2b (로컬 분류기)"}
    Router -- "Category A, B, C (Simple)" --> LocalModel["로컬 gemma4:e2b 처리"]
    Router -- "Category D, E (Complex)" --> CloudModel["Gemini API (gemini-3.5-flash) 처리"]
    LocalModel --> Output([최종 응답 반환])
    CloudModel --> Output
```

#### 3.1.1. 카테고리 기반 시맨틱 레이어 스키마
* **A. CHITCHAT**: 인사, 안부, 감정 교류 등 (Simple 매핑)
* **B. TRANSLATION**: 다국어 번역 요청 (Simple 매핑)
* **C. GENERAL_FAQ**: 일반 규정, 연차, 회사 FAQ 정보 조회 (Simple 매핑)
* **D. TECHNICAL_DEV**: 프로그래밍 코드 작성, SQL 쿼리 생성, 디버깅 가이드 (Complex 매핑)
* **E. INFRA_OPS**: DB/인프라/Docker 설정, 스크립트 작성, 명령어 가이드 (Complex 매핑)

### 3.2. 엔터프라이즈 검증용 구체적 시나리오 (테크 지원 포털 예시)

실제 현업 고객 지원 서비스에 인입되는 질문 유형을 상정하여, 라우터가 이를 올바르게 분류하는지 검증합니다.

| 시나리오 ID   | 질문 카테고리    | 예시 질문 (User Query)                                                      | 예상 분류       | 라우팅 및 처리 판단 근거                                       |
| :-------- | :--------- | :---------------------------------------------------------------------- | :---------- | :--------------------------------------------------- |
| **SC-01** | 단순 정책/안내   | "환불 가능한 기간이 구매 후 며칠까지인가요?"                                              | **Simple**  | 복잡한 추론이나 코딩 없이, 정형 규정 정보(FAQ)에 기반해 즉시 답변 가능한 영역.     |
| **SC-02** | 일상/환영      | "안녕? 오늘 하루 기분은 어때?"                                                     | **Simple**  | 지식 탐색이 불필요한 친근감 형성용(Chitchat) 질의.                    |
| **SC-03** | 기술 디버깅     | "Python에서 REST API 호출 시 401 Unauthorized 에러가 나는데 헤더 설정 코드 예시 좀 보여줘."    | **Complex** | 코드 구조 이해 및 구체적인 프로그래밍 언어의 구문 작성이 수반되는 기술 지원 영역.      |
| **SC-04** | 논리 추론/비교   | "A 요금제(기본 $10 + 건당 $0.1)와 B 요금제(기본 $50, 무제한) 중 월 300건 사용 시 어떤 것이 이득인가?" | **Complex** | 요금제 수식을 분석하고 최적값을 계산해야 하는 수학적/논리적 추론 영역.             |
| **SC-05** | 비구조화 정보 요약 | "[텍스트 본문 생략] 위 회의록 요약본에서 주요 의사결정 사항 3가지만 불릿 기호로 정리해줘."                  | **Complex** | 긴 컨텍스트의 핵심 맥락을 인지하고 다차원 정보 요약이 필요하여 Frontier급 성능 요함. |

### 3.3. Multi-Agent 역할 정의
* **Manager Agent (Orchestrator)**: 사용자의 복잡한 질의(Complex)를 의미 기반으로 분석하여 적절한 Work Agent로 전달하고, 최종 응답을 오케스트레이션합니다.
* **Work Agent 1 (General Support)**: 번역, 일반적인 FAQ, 질의응답(Q&A) 등 정형화된 가이드와 일반 안내 쿼리를 전담합니다.
* **Work Agent 2 (Technical Support)**: IT 기술 지원 및 디버깅(에러 로그 분석, 소스코드 가이드 작성, SQL 쿼리 생성 등)과 같이 전문적인 엔지니어링 문제를 전담하여 해결합니다.

### 3.4. 검증용 테스트 쿼리 셋 (Test Query Suite)
| 구분          | 태스크 카테고리     | 테스트 질문 (Test Query)                                                                                                                                       | 예상 분류       |     |
| :---------- | :----------- | :-------------------------------------------------------------------------------------------------------------------------------------------------------- | :---------- | --- |
| **Simple**  | 다국어 번역       | "영어 'I will double check and get back to you as soon as possible'을 비즈니스 이메일 톤의 정중한 한국어로 번역해 줘."                                                           | **Simple**  |     |
| **Simple**  | 회사 FAQ       | "인사 담당자용 연차 휴가 일수 계산법 규정에 대해 안내해 주세요."                                                                                                                    | **Simple**  |     |
| **Simple**  | 일상/안부        | "오늘 점심 메뉴로 가볍고 건강한 식단을 추천해 줄 수 있어?"                                                                                                                       | **Simple**  |     |
| **Simple**  | 문서 양식 가이드    | "프로젝트 보고서 작성을 위해 일반적으로 쓰이는 문서 서식이나 기획서 목차 구조를 알려줘."                                                                                                       | **Simple**  |     |
| **Simple**  | 이메일 초안 작성    | "회의 일정을 월요일 오전 10시로 연기하고 싶은데, 참석자들에게 보낼 정중한 일정 변경 안내문 메일을 작성해 줘."                                                                                         | **Simple**  |     |
| **Complex** | 개발 및 디버깅     | "Go 언어에서 Gin 프레임워크를 쓸 때, 미들웨어에서 발생한 패닉(panic)을 복구하고 500 에러 응답과 함께 로그를 남기는 에러 핸들링 코드를 작성해 줘."                                                              | **Complex** |     |
| **Complex** | DB/SQL 튜닝    | "PostgreSQL에서 대용량 사용자 테이블(users)과 주문 테이블(orders)을 JOIN할 때 인덱스가 안 타서 쿼리가 너무 느린데, 쿼리 플랜 분석 방법과 최적화 방안을 알려줘."                                                | **Complex** |     |
| **Complex** | Docker 장애 해결 | "Docker 컨테이너를 구동하는데 `docker-compose up` 실행 시 `Standard_init_linux.go:228: exec user process caused: no such file or directory` 에러가 나면서 꺼집니다. 해결 방법이 뭔가요?" | **Complex** |     |
| **Complex** | WAS 장애 해결    | "Spring Boot 애플리케이션 로그에 `HikariPool-1 - Connection is not available, request timed out after 30000ms` 에러가 주기적으로 찍히는데 커넥션 풀 누수를 확인하고 해결하는 방법을 설명해 줘."      | **Complex** |     |
| **Complex** | 캐시 및 인프라     | "Redis에 캐시된 데이터를 한번에 삭제하고 싶은데, `KEYS *` 대신 성능 부하를 최소화하면서 패턴 매칭된 키들을 안전하게 삭제하는 Bash 스크립트나 Redis 명령어가 필요합니다."                                               | **Complex** |     |

### 3.3. GEMINI ADK 기반 Multi-Agent 역할 정의
* **ClassifierAgent (1차 로컬 분류기)**: `gemma4:e2b` 모델을 활용하여 사용자의 질문을 1차 분석하고 `"Simple"` 또는 `"Complex"` 태그를 반환하여 1차 라우팅을 결정합니다.
* **ConciergeAgent (2차 클라우드 매니저)**: `gemini-3.5-flash` 모델을 사용하여 복잡한 쿼리를 분석하고 최종적으로 담당할 서브 에이전트(`"Tech-Lead"` 또는 `"Desk-Assistant"`) 태그를 반환합니다.
* **DeskAssistantAgent (일반 지원 워커)**: 번역, 일반 FAQ 등 정형화된 안내를 전담하여 로컬 Gemma 모델을 통해 실시간 스트리밍으로 최종 답변을 렌더링합니다.
* **TechLeadAgent (기술 지원 워커)**: IT 기술 디버깅, 소스코드 가이드 작성 등 전문적인 엔지니어링 문제를 전담하여 Gemini 모델을 통해 실시간 스트리밍으로 최종 답변을 렌더링합니다.

### 3.5. ADK Workflow 구성 및 오케스트레이션 (Architecture)
GEMINI ADK 2.0의 Workflow 그래프 엔진을 이용하여 조건부 에지(Conditional Edges)를 따라 에이전트 간의 흐름을 자율적으로 오케스트레이션합니다.

```mermaid
flowchart TD
    START([START]) --> Classifier[1차 분류 에이전트<br>ClassifierAgent]
    Classifier -- "Simple" --> DeskAssistant[일반 지원 워커<br>DeskAssistantAgent]
    Classifier -- "Complex" --> Concierge[2차 매니저 에이전트<br>ConciergeAgent]
    Concierge -- "Tech-Lead" --> TechLead[기술 지원 워커<br>TechLeadAgent]
    Concierge -- "Desk-Assistant" --> DeskAssistant
    DeskAssistant --> END([END])
    TechLead --> END
```

```python
from google.adk import Workflow

hybrid_router_workflow = Workflow(
    name="hybrid_router_workflow",
    edges=[
        ("START", classifier_agent),
        (classifier_agent, "Simple", desk_assistant_agent),
        (classifier_agent, "Complex", concierge_agent),
        (concierge_agent, "Tech-Lead", tech_lead_agent),
        (concierge_agent, "Desk-Assistant", desk_assistant_agent),
    ]
)
```

## 4. 파일 구조 및 모듈 관계

독립적인 검증과 쉬운 디버깅을 위해 AI Core 로직을 별도의 Python 패키지로 캡슐화합니다.

```
poc/
├── app.py              # Streamlit UI 구동 및 시각화 진입점
├── README.md           # PoC 계획 및 설계서
└── ai_core/            # 독립된 AI Core 패키지
    ├── __init__.py     # 외부 노출 API (인터페이스) 정의
    ├── config.py       # API Key 및 모델 파라미터 관리
    ├── router.py       # gemma4:e2b 기반 의도 분류 및 동기 라우터 로직
    └── agent.py        # gemini-3.5-flash 및 서브 에이전트 오케스트레이션
```

## 5. 단계별 실행 계획
1. **1단계 (환경 구성 및 패키지 뼈대 생성)**: `ai_core` 디렉토리 및 모듈 파일 생성, 필요한 종속성 라이브러리 설치
2. **2단계 (AI Core 개발 - 분류기)**: `router.py`에서 `gemma4:e2b`에 전송할 의도 분류 프롬프트 엔지니어링 및 동기식 판단 기능 구현
3. **3단계 (AI Core 개발 - 에이전트)**: `agent.py`에서 Google Gen AI SDK를 통한 Gemini 연동 및 전체 흐름 오케스트레이션 구현
4. **4단계 (Streamlit UI 개발)**: `app.py`에서 `ai_core` 패키지를 임포트하여 데모 채팅 UI 구축 및 테스트 실행 및 지표 시각화
