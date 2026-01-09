import os
import textwrap
from google import genai
try:
    from colorama import Fore, Style
except ImportError:
    class Fore: RED = ""; GREEN = ""; YELLOW = ""; BLUE = ""; CYAN = ""; RESET = ""
    class Style: BRIGHT = ""; RESET_ALL = ""

class Agent:
    def __init__(self, name: str, role: str, model: str = "gemini-2.5-flash"):
        self.name = name
        self.role = role
        self.model_name = model
        
        api_key = os.getenv("GEMINI_API_KEY")
        self.has_key = False
        self.client = None
        
        if api_key:
            self.client = genai.Client(api_key=api_key)
            self.has_key = True

    def _mock_response(self, user_prompt: str) -> str:
        return f"[{self.name} Mock Response (No Gemini Key)]\nI received: {user_prompt[:50]}..."

    def query(self, prompt: str, system_context: str = "") -> str:
        """
        Sends a prompt to the LLM and returns the response.
        """
        if not self.has_key or not self.client:
            print(f"{Fore.RED}Warning: GEMINI_API_KEY not found. Returning mock response.{Style.RESET_ALL}")
            return self._mock_response(prompt)

        try:
            # New SDK usage
            # Use strict system instruction + user prompt
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config={
                    'system_instruction': f"You are {self.name}, {self.role}.\n{system_context}"
                }
            )
            return response.text
        except Exception as e:
            return f"Error calling Gemini (google-genai SDK): {str(e)}"

class DrafterAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Test Plan Drafter", 
            role="a Senior QA & Test Automation Architect",
            model="gemini-2.5-flash" 
        )

    def draft_plan(self, requirements: str, standards: str, feedback: str = "") -> str:
        system_context = textwrap.dedent("""
            Your goal is to create a comprehensive Test Plan based on Requirements and Company Standards.
            You must separate the plan into two distinct sections:
            
            1. **Developer Test Plan**:
               - Unit Tests: Focus on individual functions, edge cases, and mocking external dependencies.
               - Integration Tests: Focus on interaction between modules and database/API contracts.
            
            2. **QA Test Plan**:
               - E2E Tests: Focus on user flows, utilizing the UI, and critical business paths.
            
            Verify that you adhere strictly to the provided Company Standards.
        """)
        
        user_prompt = textwrap.dedent(f"""
            *** REQUIREMENTS ***
            {requirements}
            
            *** COMPANY STANDARDS (from Vector DB) ***
            {standards}
            
            *** PREVIOUS FEEDBACK (if any) ***
            {feedback}
            
            OUTPUT FORMAT:
            Product a Markdown document with clear headers.
            For each test case, include: ID, Description, Type (Unit/Integration/E2E), and Expected Result.
        """)
        
        return self.query(user_prompt, system_context)

class JudgeAgent(Agent):
    def __init__(self):
        super().__init__(
            name="Strict QA Judge", 
            role="a highly critical QA Auditor",
            model="gemini-2.5-flash"
        )

    def review_plan(self, requirements: str, plan: str, standards: str) -> str:
        system_context = textwrap.dedent("""
            You are quality control. You review Test Plans for completeness and adherence to standards.
            You have a sharp eye for missing edge cases and unverified standards.
            
            Your Output must start with exactly one of these two strings (no quotes):
            STATUS: PASS
            STATUS: FAIL
            
            If FAIL, provide a bulleted list of specific things to fix.
        """)
        
        user_prompt = textwrap.dedent(f"""
            *** ORIGINAL REQUIREMENTS ***
            {requirements}
            
            *** STANDARDS TO ENFORCE ***
            {standards}
            
            *** PROPOSED TEST PLAN ***
            {plan}
            
            TASK:
            1. Check if all standards are met (e.g. if standard says 'mock generic API', check if unit tests mention mocking).
            2. Check if both Developer (Unit/Integration) and QA (E2E) sections exist.
            3. Check coverage of the requirements.
        """)
        
        return self.query(user_prompt, system_context)
