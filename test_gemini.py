from dotenv import load_dotenv
from google import genai


def main():
    load_dotenv()
    client = genai.Client()
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Reply with OK only.",
    )
    print("Gemini response:", response.text)


if __name__ == "__main__":
    main()