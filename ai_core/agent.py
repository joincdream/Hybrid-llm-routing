import requests
import time
import os
import json
from google import genai
from google.genai import types

OLLAMA_BASE_URL = "http://host.docker.internal:11434"
ROUTER_MODEL = "gemma4:e2b"

def get_gemini_client():
    api_key = os.environ.get("GEMINI_API_KEY", "")
    return genai.Client(api_key=api_key) if api_key else genai.Client()

from google.adk import Agent

# Concierge Agent (Manager Agent) 정의
concierge_agent = Agent(
    name="Concierge",
    model="gemini-3.5-flash",
    instruction="""You are the Concierge Agent, a professional manager orchestrating a support system.
Analyze the user query and decide which worker agent should handle it.

Worker Agents:
- 'Desk-Assistant': Handles language translation, general advanced FAQ, simple office task guidelines, or email draft creation.
- 'Tech-Lead': Handles IT technical support, software debugging, error log analysis, writing source code/SQL, or database performance tuning.

Respond in JSON format ONLY with the following structure. Write the "reason" field in Korean:
{
  "target_agent": "Desk-Assistant" or "Tech-Lead",
  "reason": "해당 서브 에이전트를 선택한 구체적인 한국어 설명"
}"""
)

def run_concierge_agent(query: str) -> dict:
    """
    Gemini API를 직접 호출하여 사용자의 복잡한 질의를 2차 분석하고 담당할 워커 에이전트를 분기합니다.
    """
    client = get_gemini_client()
    prompt = f"""You are the Concierge Agent, a professional manager orchestrating a support system.
Analyze the user query and decide which worker agent should handle it.

Worker Agents:
- 'Desk-Assistant': Handles language translation, general advanced FAQ, simple office task guidelines, or email draft creation.
- 'Tech-Lead': Handles IT technical support, software debugging, error log analysis, writing source code/SQL, or database performance tuning.

Respond in JSON format ONLY with the following structure. Write the "reason" field in Korean:
{{
  "target_agent": "Desk-Assistant" or "Tech-Lead",
  "reason": "해당 서브 에이전트를 선택한 구체적인 한국어 설명"
}}

User Query: "{query}"
JSON Response:"""

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            )
        )
        data = json.loads(response.text.strip())
        return data
    except Exception as e:
        return {
            "target_agent": "Desk-Assistant",
            "reason": f"Concierge Agent error: {str(e)}"
        }

def run_desk_assistant_agent(query: str):
    """
    Desk-Assistant (Work Agent 1):
    Ollama(gemma4:e2b)를 활용하여 실시간 스트리밍(yield)으로 답변을 밀어냅니다.
    """
    system_instruction = (
        "You are Desk-Assistant, a polite and helpful administrative assistant. "
        "Your role is to translate sentences, explain general company rules/FAQs, and help write standard office email draft guidelines."
    )
    prompt = f"{system_instruction}\n\nUser Query: {query}"
    
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": ROUTER_MODEL,
                "prompt": prompt,
                "stream": True
            },
            stream=True,
            timeout=25
        )
        if response.status_code == 200:
            for line in response.iter_lines():
                if line:
                    chunk = json.loads(line.decode('utf-8'))
                    yield chunk.get("response", "")
        else:
            yield f"Desk-Assistant error: HTTP status code {response.status_code}"
    except Exception as e:
        yield f"Desk-Assistant connection failed: {str(e)}"

def run_tech_lead_agent(query: str):
    """
    Tech-Lead (Work Agent 2):
    Gemini SDK를 활용하여 실시간 스트리밍(yield)으로 답변을 밀어냅니다.
    """
    client = get_gemini_client()
    system_instruction = (
        "You are Tech-Lead, a senior IT technical support engineer. "
        "Your task is to analyze error logs, write precise programming code or SQL queries, "
        "and provide structural technical troubleshooting steps to resolve complex systems issues."
    )
    
    try:
        response = client.models.generate_content_stream(
            model="gemini-3.5-flash",
            contents=query,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction
            )
        )
        for chunk in response:
            if chunk.text:
                yield chunk.text
    except Exception as e:
        yield f"Tech-Lead connection/API failed: {str(e)}"
