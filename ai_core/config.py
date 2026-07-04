import os

# Docker 내부에서 호스트의 Ollama에 접근하기 위해 host.docker.internal 기본 사용
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://host.docker.internal:11434")
ROUTER_MODEL = "gemma4:e2b"
