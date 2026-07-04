import streamlit as st
import time
from ai_core import route_and_execute

st.set_page_config(page_title="Hybrid LLM Router PoC", layout="wide")

def render_agent_badge(model_used: str):
    if "tech-lead" in model_used.lower() or "gemini" in model_used.lower():
        st.markdown(
            '<div style="display:inline-block; background-color: #ede7f6; color: #5e35b1; padding: 6px 12px; border-radius: 16px; font-weight: bold; font-size: 13px; border: 1px solid #d1c4e9; margin-bottom: 8px;">☁️ Cloud Agent (Tech-Lead)</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown(
            '<div style="display:inline-block; background-color: #e1f5fe; color: #0288d1; padding: 6px 12px; border-radius: 16px; font-weight: bold; font-size: 13px; border: 1px solid #b3e5fc; margin-bottom: 8px;">🖥️ Local Agent (Desk-Assistant)</div>',
            unsafe_allow_html=True
        )


st.title("🎛️ Hybrid LLM Routing Monitor & Chat")
st.markdown("로컬 모델(`gemma4:e2b`)과 클라우드 모델(`gemini-3.5-flash`) 간의 동적 라우팅 동작 및 성능 지표를 검증하는 모니터링 데모입니다.")

# 세션 상태 초기화
if "messages" not in st.session_state:
    st.session_state.messages = []
if "stats" not in st.session_state:
    st.session_state.stats = {"total_queries": 0, "simple_count": 0, "complex_count": 0, "saved_cost": 0.0}

# 레이아웃 분할 (좌측: 지표 대시보드 / 우측: 채팅 화면)
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("📊 성능 지표 (Performance Metrics)")
    st.metric("총 질의 수 (Total Queries)", st.session_state.stats["total_queries"])
    
    sub_col1, sub_col2 = st.columns(2)
    sub_col1.metric("Simple (Local)", st.session_state.stats["simple_count"])
    sub_col2.metric("Complex (Cloud)", st.session_state.stats["complex_count"])
    
    # 가상 절감 비용 계산 (전부 Gemini SOTA 모델로 보냈을 때 대비 절감액)
    st.metric("절감된 예상 API 비용 (Saved Cost)", f"${st.session_state.stats['saved_cost']:.5f}")
    
    st.info("💡 **판단 기준**:\n* **Simple**: 로컬 Gemma가 0원 및 저지연으로 즉시 해결\n* **Complex**: 클라우드 Gemini Flash가 고품질 추론 해결")

with col2:
    st.subheader("💬 AI Chat")
    
    # 대화 이력 렌더링
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if "meta" in msg:
                meta = msg["meta"]
                with st.status(f"🚦 에이전트: {meta['model_used']} | 결정: {meta['router_decision']}", expanded=False, state="complete"):
                    col_b1, col_b2 = st.columns([1, 1])
                    with col_b1:
                        st.markdown("**호출된 AI 에이전트**")
                        render_agent_badge(meta['model_used'])
                    with col_b2:
                        st.markdown("**라우팅 결정 코드**")
                        st.code(meta['router_decision'], language="text")
                    st.markdown(f"**분석 근거**:\n{meta.get('router_reason', 'N/A')}")
                    st.caption(f"⏱️ 총 소요시간: {meta['total_latency_ms']}ms (라우팅: {meta['routing_latency_ms']}ms, 실행: {meta.get('execution_latency_ms', 0)}ms) | 비용: ${meta['cost_usd']:.5f}")
            st.markdown(msg["content"])

    # 유저 입력창
    if prompt := st.chat_input("질문을 입력하세요... (예: '비밀번호 변경 방법', 'Python API 호출 코드 작성')"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
            
        with st.chat_message("assistant"):
            # 1. 라우팅 단계 상태 표시 및 근거 선출력
            with st.status("🚦 라우팅 의사결정 중...", expanded=True) as status:
                result = route_and_execute(prompt)
                status.update(
                    label=f"🚦 에이전트 결정 완료: {result['model_used']}",
                    state="complete",
                    expanded=True
                )
                col_r1, col_r2 = st.columns([1, 1])
                with col_r1:
                    st.markdown("**호출된 AI 에이전트**")
                    render_agent_badge(result['model_used'])
                with col_r2:
                    st.markdown("**라우팅 결정 코드**")
                    st.code(result['router_decision'], language="text")
                st.markdown(f"**분석 근거**:\n{result.get('router_reason', 'N/A')}")
            
            # 2. 제네레이터를 활용한 실시간 스트리밍 출력
            start_exec_time = time.time()
            full_response = st.write_stream(result["answer_stream"])
            exec_latency = int((time.time() - start_exec_time) * 1000)
            
            # 3. 레이턴시 갱신 및 결과 셋팅
            total_latency = result["routing_latency_ms"] + exec_latency
            result["answer"] = full_response
            result["total_latency_ms"] = total_latency
            result["execution_latency_ms"] = exec_latency
            
            # 4. 하단에 실행 성능 지표 및 비용을 가벼운 캡션으로 표시
            st.caption(f"⏱️ 총 소요시간: {total_latency}ms (라우팅: {result['routing_latency_ms']}ms, 실행: {exec_latency}ms) | 비용: ${result['cost_usd']:.5f}")
            
            # 대화 이력에 최종 텍스트 답변과 메타데이터 함께 저장
            st.session_state.messages.append({
                "role": "assistant",
                "content": full_response,
                "meta": result
            })
            
            # 지표 업데이트
            st.session_state.stats["total_queries"] += 1
            if "Simple" in result["router_decision"]:
                st.session_state.stats["simple_count"] += 1
                st.session_state.stats["saved_cost"] += 0.00015
            else:
                st.session_state.stats["complex_count"] += 1
                
            st.rerun()
