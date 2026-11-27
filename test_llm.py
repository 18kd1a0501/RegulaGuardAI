from services.llm_service import call_llm

try:
    result = call_llm(
        "You are a regulatory compliance assistant.",
        "Explain regulatory compliance in one sentence."
    )

    print("LLM connection successful!")
    print(result)

except Exception as error:
    print("LLM connection failed:")
    print(error)