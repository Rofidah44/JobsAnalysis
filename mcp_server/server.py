import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from mcp.server.fastmcp import FastMCP
from src.job_api import fetch_rapidapi_jobs
from src.helper import extract_text_from_pdf, ask_openai
import os

# Initialize MCP server
mcp = FastMCP("Ai Job Analyzer")


@mcp.tool()
async def analyze_resume_from_file(file_path: str) -> dict:
    """
    Analyzes a resume PDF file and returns summary, skill gaps, roadmap, ATS score, and keywords.
    
    Args:
        file_path: Full path to the PDF resume file (e.g., C:/Users/name/resume.pdf)
        
    Returns:
        Dictionary with analysis results
    """
    try:
        # Check if file exists
        if not os.path.exists(file_path):
            return {"error": f"File not found: {file_path}"}
        
        # Extract text from PDF
        with open(file_path, 'rb') as file:
            resume_text = extract_text_from_pdf(file)
        
        if not resume_text or len(resume_text.strip()) < 50:
            return {"error": "Could not extract text from PDF or text is too short"}
        
        # Now analyze the extracted text
        return await analyze_resume(resume_text)
        
    except Exception as e:
        return {"error": f"Failed to process file: {str(e)}"}

@mcp.tool()
async def analyze_resume(resume_text: str) -> dict:
    """
    Analyzes resume text and returns summary, skill gaps, roadmap, ATS score, and keywords.
    
    Args:
        resume_text: The text content of the resume
        
    Returns:
        Dictionary with analysis results
    """
    try:
        # Get summary
        summary = ask_openai(
            f"Summarize this resume highlighting the skills, education, and experience: \n\n{resume_text}", 
            max_tokens=500
        )
        
        # Get skill gaps
        gaps = ask_openai(
            f"Analyze this resume and highlight missing skills, certifications, and experiences: \n\n{resume_text}", 
            max_tokens=400
        )
        
        # Get roadmap
        roadmap = ask_openai(
            f"Based on this resume, suggest a future roadmap: \n\n{resume_text}", 
            max_tokens=400
        )
        
        # Get ATS score
        ats_analysis = ask_openai(
            f"""Analyze this resume for ATS compatibility.
Provide: ATS Score (0-100), Explanation, and Recommendations.

Resume: {resume_text}""", 
            max_tokens=600
        )
        
        # Get keywords
        keywords = ask_openai(
            f"Based on this resume, suggest job search keywords (comma-separated only):\n\n{summary}",
            max_tokens=100
        )
        
        # Extract score
        try:
            score_line = ats_analysis.split('\n')[0]
            ats_score = ''.join(filter(str.isdigit, score_line))
        except:
            ats_score = "N/A"
        
        return {
            "summary": summary,
            "skill_gaps": gaps,
            "career_roadmap": roadmap,
            "ats_score": ats_score,
            "ats_analysis": ats_analysis,
            "job_keywords": keywords.strip()
        }
    except Exception as e:
        return {"error": str(e)}

@mcp.tool()
async def fetch_jobs(keywords: str, location: str = "Saudi Arabia") -> dict:
    """
    Fetches job listings from RapidAPI.
    
    Args:
        keywords: Job search keywords (e.g., "Data Scientist, Machine Learning")
        location: Job location (default: "Saudi Arabia")
        
    Returns:
        Dictionary with job listings
    """
    try:
        rapidapi_jobs = fetch_rapidapi_jobs(keywords, location=location, rows=10)
        
        return {
            "rapidapi_jobs": {
                "total": len(rapidapi_jobs),
                "jobs": rapidapi_jobs
            }
        }
    except Exception as e:
        return {"error": str(e)}
    
@mcp.tool()
async def generate_cover_letter(job_title: str, company_name: str, resume_text: str, job_description: str = "") -> str:
    """
    Generates a personalized cover letter based on resume and job details.
    
    Args:
        job_title: The title of the position applying for
        company_name: The company name
        resume_text: The candidate's resume content
        job_description: Optional job description to tailor the letter
        
    Returns:
        Generated cover letter text
    """
    try:
        # Build the prompt
        prompt = f"""Generate a professional, compelling cover letter for the following:

Job Title: {job_title}
Company: {company_name}
"""
        
        if job_description:
            prompt += f"\nJob Description:\n{job_description}\n"
        
        prompt += f"\nCandidate's Resume/Background:\n{resume_text}\n\n"
        prompt += """Requirements:
- Make it personalized and specific to this role and company
- Highlight relevant skills and experiences from the resume that match the job
- Keep it professional yet engaging (3-4 paragraphs)
- Include a strong opening and closing
- Show enthusiasm for the role and company
- DO NOT include placeholder text like [Your Name], [Date], etc.
- Make it ready to use

Generate the cover letter now:"""
        
        return ask_openai(prompt, max_tokens=800)
    except Exception as e:
        return f"Error generating cover letter: {str(e)}"

@mcp.prompt()
def system_prompt() -> str: 
    """
    System instructions for Ai Job Analyzer MCP server
    """
    script_dir = os.path.dirname(__file__)
    prompt_path = os.path.join(script_dir, "prompts", "system_instructions.md")

    with open(prompt_path, "r", encoding="utf-8") as file:
        return file.read()




if __name__ == "__main__":
    import os
    
    print(f"🚀 Starting MCP Server")
    print(f"📡 Available tools: analyze_resume, analyze_resume_from_file, fetch_jobs, generate_cover_letter")
    print(f"⚠️  Keep this terminal running!")
    
    # Run MCP server with HTTP transport
    # Port and host are controlled by environment variables or defaults
    mcp.run(transport="sse")
