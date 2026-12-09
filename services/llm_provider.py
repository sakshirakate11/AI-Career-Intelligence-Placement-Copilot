"""Explicitly configured LangChain chat-model access for optional AI features."""

import os
from pathlib import Path

import httpx
from dotenv import load_dotenv


class LLMUnavailableError(RuntimeError):
    """Raised when a configured chat model is missing or cannot be reached."""


def _load_environment() -> None:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)


def validate_llm_configuration() -> tuple[str, str]:
    _load_environment()
    provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    if not provider:
        raise LLMUnavailableError(
            "No LLM is configured. Set LLM_PROVIDER to 'gemini', 'openai', or 'ollama'."
        )
    if provider == "gemini":
        if not os.getenv("GEMINI_API_KEY", "").strip():
            raise LLMUnavailableError("GEMINI_API_KEY is required for the Gemini provider.")
        model_name = os.getenv("GEMINI_MODEL", "").strip()
        if not model_name:
            raise LLMUnavailableError("GEMINI_MODEL is required for the Gemini provider.")
        return provider, model_name
    if provider not in {"openai", "ollama"}:
        raise LLMUnavailableError(
            "Unsupported LLM_PROVIDER. Use 'gemini', 'openai', or 'ollama'."
        )
    model_name = os.getenv("LLM_MODEL", "").strip()
    if not model_name:
        raise LLMUnavailableError(f"LLM_MODEL is required for the {provider} provider.")
    if provider == "openai" and not os.getenv("OPENAI_API_KEY", "").strip():
        raise LLMUnavailableError("OPENAI_API_KEY is required for the OpenAI provider.")
    return provider, model_name


def invoke_llm(system_prompt: str, user_prompt: str) -> tuple[str, str]:
    provider, model_name = validate_llm_configuration()

    if provider == "gemini":
        try:
            from google import genai
            from google.genai import errors, types
        except ImportError as error:
            raise LLMUnavailableError(
                "The Google Gemini SDK is not installed. Install the project requirements."
            ) from error

        try:
            with genai.Client(api_key=os.getenv("GEMINI_API_KEY", "").strip()) as client:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.2,
                    ),
                )
                content = response.text
        except errors.APIError as error:
            status_code = getattr(error, "code", None)
            if status_code == 429:
                message = "Gemini rate limit or quota reached. Please try again later."
            elif status_code in {401, 403}:
                message = "Gemini rejected the API credentials or access to this model."
            elif status_code == 404:
                message = "The configured Gemini model is unavailable. Check GEMINI_MODEL."
            else:
                message = f"Gemini API request failed (status {status_code or 'unknown'})."
            raise LLMUnavailableError(message) from error
        except (httpx.HTTPError, OSError, TimeoutError) as error:
            raise LLMUnavailableError(
                "Gemini could not be reached. Check the network and try again."
            ) from error
        except ValueError as error:
            raise LLMUnavailableError(
                "Gemini could not generate a text response for this request."
            ) from error

        if isinstance(content, str) and content.strip():
            return content.strip(), model_name
        raise LLMUnavailableError("Gemini returned an empty response.")

    try:
        from langchain_core.messages import HumanMessage, SystemMessage
    except ImportError as error:
        raise LLMUnavailableError(
            "LangChain is not installed. Install the project requirements to enable LLM features."
        ) from error

    if provider == "openai":
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        try:
            from openai import APIError
            from langchain_openai import ChatOpenAI
        except ImportError as error:
            raise LLMUnavailableError(
                "The OpenAI LangChain integration is not installed."
            ) from error
        model = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            base_url=os.getenv("OPENAI_BASE_URL") or None,
            temperature=0.2,
            timeout=30,
            max_retries=1,
        )
    elif provider == "ollama":
        try:
            from ollama import ResponseError
            from langchain_ollama import ChatOllama
        except ImportError as error:
            raise LLMUnavailableError(
                "The Ollama LangChain integration is not installed."
            ) from error
        APIError = ResponseError
        model = ChatOllama(
            model=model_name,
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            temperature=0.2,
        )
    try:
        response = model.invoke(
            [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
        )
    except (APIError, httpx.HTTPError, OSError, RuntimeError, TimeoutError, ValueError) as error:
        raise LLMUnavailableError(
            f"The configured {provider} model could not complete the request: {error}"
        ) from error

    content = response.content
    if isinstance(content, str) and content.strip():
        return content.strip(), model_name
    raise LLMUnavailableError("The configured LLM returned an empty response.")
