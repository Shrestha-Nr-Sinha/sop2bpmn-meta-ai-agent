import os
from dotenv import load_dotenv  # <-- This was missing
import json
import google.generativeai as genai
import time

# 1. Load the secret .env file immediately
load_dotenv()

class ProcessAgent:
    def __init__(self):
        # 2. Now this will successfully find your key
        api_key = os.getenv("GEMINI_API_KEY")
        
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found. Please check your .env file.")
            
        genai.configure(api_key=api_key)
        
        # Using the stable model we agreed on
        self.model = genai.GenerativeModel('models/gemini-flash-latest')

    def analyze_process(self, content_data):
        """
        Extracts process flow with SHORT gateway labels and FULL descriptions.
        """
        if content_data["type"] == "text":
            prompt_content = f"SOP Text:\n{content_data['content']}"
        else:
            prompt_content = ["Analyze this process flow image.", content_data["image"]]

        prompt = """
        You are a BPMN Architect. Extract the process flow into JSON.
        
        CRITICAL INSTRUCTIONS:
        1. **Short Gateway Labels**: If a step is a decision, create a 'short_label' (Max 3 words, e.g., "Is Valid?", "Approved?"). Put the full question in the description.
        2. **Full Descriptions**: For EVERY step, write a 1-sentence 'description' explaining what happens.
        3. **IT Systems**: Extract specific software names.
        
        JSON Structure:
        {
            "organization_name": "Org Name",
            "process_name": "Process Name",
            "start_event_name": "Start Label (Passive Voice)",
            "end_event_name": "End Label (Passive Voice)",
            "steps": [
                {
                    "id": "step_1",
                    "type": "task",  // or "decision"
                    "lane": "Role Name",
                    "name": "Action Name",
                    "short_label": "Approved? (Only for decisions)",
                    "description": "Full explanation of the activity.",
                    "attributes": {
                        "risk": "Risk text",
                        "control": "Control text",
                        "it_system": "System Name"
                    }
                }
            ]
        }
        """

        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.model.generate_content([prompt, prompt_content])
                cleaned_text = response.text.replace("```json", "").replace("```", "").strip()
                return json.loads(cleaned_text)
            except Exception as e:
                # Retry on rate limits
                if "429" in str(e) or "Quota" in str(e):
                    time.sleep(10)
                    continue
                # If it's the API key error, fail immediately (don't retry)
                if "API_KEY" in str(e):
                    return {"error": "Invalid API Key or Key not found."}
                
                return {"error": f"Gemini API Error: {str(e)}"}
        
        return {"error": "Server busy. Please try again later."}