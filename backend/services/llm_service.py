from openai import OpenAI
from fastapi import HTTPException, status
import json, re, os
from dotenv import load_dotenv

load_dotenv()

client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)

def safe_parse(content: str) -> list:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\[.*\]", content, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
    return []

def generate_slides(text: str, slide_count: int = 8, language: str = "English") -> list:
    prompt = f"""Split the following text into exactly {slide_count} presentation slides.
Respond in {language}.
Return ONLY a JSON array, no explanation, no markdown fences.
Format:
[
  {{
    "title": "Slide title",
    "bullets": ["Point 1", "Point 2", "Point 3"]
  }}
]

Text:
{text}
"""
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
        )
        content = response.choices[0].message.content
        slides = safe_parse(content)
        if not slides:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to parse slides from AI response"
            )
        return slides
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI service error: {str(e)}"
        )