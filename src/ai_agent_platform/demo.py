import os

from ai_agent_platform.providers.gemini import GeminiProvider


def main() -> None:
    provider = GeminiProvider(model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash"))
    print(provider.generate("Explique o conceito de dependency injection."))


if __name__ == "__main__":
    main()
