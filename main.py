import os
import sys
from dotenv import load_dotenv
try:
    from colorama import init, Fore, Style
    init()
except ImportError:
    class Fore: RED = ""; GREEN = ""; YELLOW = ""; BLUE = ""; CYAN = ""; RESET = ""
    class Style: BRIGHT = ""; RESET_ALL = ""

from agents import DrafterAgent, JudgeAgent
from mock_vector_db import db


load_dotenv()

def print_header(title):
    print(f"\n{Fore.CYAN}{Style.BRIGHT}{'='*60}")
    print(f" {title}")
    print(f"{'='*60}{Style.RESET_ALL}")

def resume_from_file(filepath="FINAL_TEST_PLAN.md"):
    """
    Reads the existing test plan and valid feedback (verdict) to resume the loop.
    """
    if not os.path.exists(filepath):
        print(f"{Fore.RED}Error: File {filepath} not found.{Style.RESET_ALL}")
        return None, None
        
    with open(filepath, "r") as f:
        content = f.read()
        
    # Simple heuristic to extract verdict and plan
    # Assumes format: "**Verdict**: STATUS: FAIL\n\n[PLAN CONTENT]"
    try:
        verdict_start = content.find("**Verdict**:")
        plan_start = content.find("# ", verdict_start + 10) # Find the first header after verdict
        
        if verdict_start == -1:
            return None, content # No verdict found, treat whole file as draft
            
        verdict_line_end = content.find("\n", verdict_start)
        verdict = content[verdict_start:plan_start].strip() # Capture verdict text 
        plan = content[plan_start:].strip()
        
        return plan, verdict
    except Exception as e:
        print(f"{Fore.RED}Error parsing file: {e}{Style.RESET_ALL}")
        return None, content

def run_qa_workflow(pm_input: str, initial_plan: str = None, initial_feedback: str = ""):
    print_header(f"Starting Workflow for: {pm_input}")
    
    # Initialize Agents
    drafter = DrafterAgent()
    judge = JudgeAgent()
    
    # STEP 1: RAG - Get relevant company rules
    print(f"{Fore.YELLOW}🔍 Searching Mock Vector DB for standards...{Style.RESET_ALL}")
    context = db.search(pm_input, k=3)
    print(f"{Fore.GREEN}Found Standards:{Style.RESET_ALL}\n{context}\n")
    
    current_draft = initial_plan if initial_plan else ""
    feedback = initial_feedback
    max_attempts = 3
    
    for i in range(max_attempts):
        print_header(f"Attempt {i+1}: Drafting Test Plan")
        
        # Draft
        if feedback:
            print(f"{Fore.YELLOW}ℹ️  Incorporating Judge's Feedback...{Style.RESET_ALL}")
            # If we are resuming, we want to improve the current_draft based on feedback
            # Using the previous draft as context for the next iteration is key 
            # We pass the 'current_draft' implicitly if it's the first run after resume, 
            # or the prompt handles it. 
            # NOTE: The DrafterAgent's `draft_plan` prompt might need to be aware 
            # it's editing an existing plan. For simplicity, we pass the current_draft
            # as part of the feedback if it's substantial, or rely on the agent to rewrite.
            
            # To make it robust:
            detailed_feedback = f"Previous Plan:\n{current_draft}\n\nCritique:\n{feedback}"
            current_draft = drafter.draft_plan(pm_input, context, detailed_feedback)
        else:
            current_draft = drafter.draft_plan(pm_input, context, feedback)
        
        # Ideally we'd stream this, but for now just print a snippet
        print(f"{Fore.BLUE}Draft Generated ({len(current_draft)} chars). Output snippet:{Style.RESET_ALL}")
        print("\n".join(current_draft.split('\n')[:5])) # Print 5 lines
        
        # Judge
        print_header(f"Judge Agent Reviewing Attempt {i+1}")
        verdict = judge.review_plan(pm_input, current_draft, context)
        
        print(f"{Fore.MAGENTA}Judge's Verdict:{Style.RESET_ALL} {verdict.splitlines()[0]}")
        
        if "STATUS: PASS" in verdict:
            print(f"\n{Fore.GREEN}✅ SUCCESS: Judge passed the plan!{Style.RESET_ALL}")
            return current_draft, verdict
        else:
            print(f"{Fore.RED}❌ REJECTED. Parsing feedback...{Style.RESET_ALL}")
            # Extract feedback (everything after the first line usually)
            feedback = verdict
            print(f"Feedback: {feedback[:100]}...") # Show snippet
            
    print(f"\n{Fore.RED}⚠️ SYSTEM: Max attempts reached. Human review needed.{Style.RESET_ALL}")
    return current_draft, feedback

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="AI Agent QA Workflow")
    parser.add_argument("prompt", nargs="*", help="The requirements prompt")
    parser.add_argument("--resume", action="store_true", help="Resume from FINAL_TEST_PLAN.md")
    
    args = parser.parse_args()
    
    user_req = " ".join(args.prompt) if args.prompt else "Design tests for the new profile picture upload feature with a max size of 5MB."
    
    start_plan = None
    start_feedback = ""
    
    if args.resume:
        print(f"{Fore.CYAN}--- Resuming from file ---{Style.RESET_ALL}")
        start_plan, start_feedback = resume_from_file()
        if start_plan:
            print("Loaded previous plan and feedback.")
        else:
            print("Could not load previous plan correctly. Starting fresh.")
    
    final_plan, final_verdict = run_qa_workflow(user_req, start_plan, start_feedback)
    
    # Save output
    with open("FINAL_TEST_PLAN.md", "w") as f:
        f.write(f"# Final Test Plan\n\n")
        f.write(f"**Verdict**: {final_verdict}\n\n")
        f.write(final_plan)
        
    print(f"\n{Fore.GREEN}Results saved to FINAL_TEST_PLAN.md{Style.RESET_ALL}")