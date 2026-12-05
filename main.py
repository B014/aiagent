import argparse
import os
import sys
import time
from dotenv import load_dotenv
from openai import OpenAI
from call_function import available_functions, call_function
from prompts import system_prompt

def main():
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not found in .env file")

    client = OpenAI(
        api_key=api_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )

    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": args.user_prompt},
    ]

    if args.verbose:
        print(f"User prompt: {args.user_prompt}")

    for _ in range(20):
        message = generate_content(client, messages, args.verbose)
        messages.append(message)

        if message.tool_calls:
            for tool_call in message.tool_calls:
                result_message = call_function(tool_call, verbose=args.verbose)
                if not result_message.get("content"):
                    raise RuntimeError("Function call returned empty content")
                if args.verbose:
                    print(f"-> {result_message['content']}")
                messages.append(result_message)
        else:
            print("Final response:")
            print(message.content)
            return

    print("Error: Maximum iterations reached without a final response.")
    sys.exit(1)

def generate_content(client, messages, verbose):
    for attempt in range(5):
        try:
            response = client.chat.completions.create(
                model="gemini-3.8-flash",
                messages=messages,
                tools=available_functions,
            )
            break
        except Exception as e:
            if "503" in str(e) and attempt < 4:
                time.sleep(2)
            else:
                raise

    if response.usage is None:
        raise RuntimeError("API request failed: response.usage is None")
    if verbose:
        print(f"Prompt tokens: {response.usage.prompt_tokens}")
        print(f"Response tokens: {response.usage.completion_tokens}")

    return response.choices[0].message

if __name__ == "__main__":
    main()
