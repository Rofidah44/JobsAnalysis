import requests
import json
import threading
import time
import queue
from datetime import datetime
from typing import Dict, Any, Optional

# MCP Server Configuration
MCP_SERVER_URL = "http://127.0.0.1:8000"

class SSEClient:
    """
    A client to handle Server-Sent Events (SSE) connection with MCP Server.
    """
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.session_endpoint = None
        self.response_queue = queue.Queue()
        self.is_connected = False
        self.stop_event = threading.Event()
        self.thread = None

    def connect(self, timeout=15, retries=2):
        """
        Connect to the SSE stream and wait for the initialization event.
        """
        for attempt in range(retries):
            try:
                self.stop_event.clear()
                # Start the listener thread
                self.thread = threading.Thread(target=self._listen, daemon=True)
                self.thread.start()
                
                # Wait for endpoint to be received
                start = time.time()
                while time.time() - start < timeout:
                    if self.session_endpoint:
                        self.is_connected = True
                        print(f"✅ SSE Connected! Session endpoint: {self.session_endpoint}")
                        return True
                    time.sleep(0.1)
                
                # Timeout on this attempt
                print(f"⏱️ Connection attempt {attempt + 1}/{retries} timed out after {timeout}s")
                if attempt < retries - 1:
                    time.sleep(1)  # Wait before retry
                    
            except Exception as e:
                print(f"❌ Connection error (attempt {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    time.sleep(1)  # Wait before retry
                    
        return False

    def _listen(self):
        """
        Internal loop to read SSE events.
        """
        try:
            print(f"🔌 Connecting to {self.base_url}/sse...")
            with requests.get(f"{self.base_url}/sse", stream=True, timeout=60) as response:
                if response.status_code != 200:
                    print(f"❌ SSE Connect Failed: HTTP {response.status_code}")
                    return

                print(f"✅ SSE stream opened successfully")
                
                # Create iterator once and reuse it
                lines = response.iter_lines(decode_unicode=True)
                
                for line in lines:
                    if self.stop_event.is_set():
                        break
                        
                    if not line:
                        continue
                    
                    # Parse SSE format: "event: type" followed by "data: content"
                    if line.startswith('event:'):
                        event_type = line[6:].strip()
                        # Get the next line which should be the data
                        try:
                            data_line = next(lines, None)
                            if data_line and data_line.startswith('data:'):
                                data = data_line[5:].strip()
                                print(f"📨 Received event: {event_type}, data: {data[:50]}...")
                                self._handle_event(event_type, data)
                        except StopIteration:
                            break
                            
        except requests.exceptions.ConnectionError as e:
            print(f"❌ SSE Connection Error: {e}")
        except requests.exceptions.Timeout as e:
            print(f"⏱️ SSE Timeout: {e}")
        except Exception as e:
            print(f"❌ SSE Listener Error: {e}")
            import traceback
            traceback.print_exc()

    def _handle_event(self, event_type, data):
        """
        Process incoming SSE events.
        """
        if event_type == 'endpoint':
            self.session_endpoint = data
            
        elif event_type == 'message':
            try:
                message = json.loads(data)
                self.response_queue.put(message)
            except json.JSONDecodeError:
                pass

    def send_request(self, payload: Dict[str, Any], timeout=30) -> Optional[Dict[str, Any]]:
        """
        Send a JSON-RPC request and wait for the response.
        """
        if not self.session_endpoint:
            return None

        # Determine correct post url
        # data usually comes as relative path "/messages?session_id=..."
        if self.session_endpoint.startswith("http"):
             post_url = self.session_endpoint
        else:
             post_url = f"{self.base_url}{self.session_endpoint}"

        try:
            # Clear old messages
            while not self.response_queue.empty():
                self.response_queue.get_nowait()

            # Send POST
            requests.post(post_url, json=payload, headers={"Content-Type": "application/json"})
            
            # Wait for response
            try:
                response = self.response_queue.get(timeout=timeout)
                return response
            except queue.Empty:
                return None
                
        except Exception as e:
            print(f"Send Request Error: {e}")
            return None

    def close(self):
        self.stop_event.set()


def _make_mcp_request(tool_name: str, arguments: Dict[str, Any], timeout: int = 45) -> Dict[str, Any]:
    """
    Helper to execute a one-off MCP request using SSE.
    """
    mcp_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {
            "name": tool_name,
            "arguments": arguments
        }
    }
    
    start_time = datetime.now()
    
    # Simple one-off client usage
    client = SSEClient(MCP_SERVER_URL)
    
    try:
        # 1. Connect
        if not client.connect():
             raise Exception(f"Failed to connect to SSE at {MCP_SERVER_URL}")

        # 2. Send Request
        rpc_response = client.send_request(mcp_request, timeout=timeout)
        
        end_time = datetime.now()
        duration_ms = int((end_time - start_time).total_seconds() * 1000)

        if not rpc_response:
             raise Exception("Timeout waiting for SSP response")
             
        # Check for JSON-RPC errors
        if "error" in rpc_response:
             return {
                "request": mcp_request,
                "response": rpc_response,
                "timestamp": start_time.isoformat(),
                "duration_ms": duration_ms,
                "success": False
            }

        # Check for tool execution errors in the result
        # FastMCP usually returns result in "result" -> "content"
        return {
            "request": mcp_request,
            "response": rpc_response,
            "timestamp": start_time.isoformat(),
            "duration_ms": duration_ms,
            "success": True
        }
        
    except Exception as e:
        end_time = datetime.now()
        duration_ms = int((end_time - start_time).total_seconds() * 1000)
        return {
            "request": mcp_request,
            "response": {"error": str(e)},
            "timestamp": start_time.isoformat(),
            "duration_ms": duration_ms,
            "success": False
        }
    finally:
        client.close()


def call_mcp_analyze_resume(resume_text: str) -> Dict[str, Any]:
    return _make_mcp_request(
        "analyze_resume", 
        {"resume_text": resume_text},
        timeout=60
    )


def call_mcp_fetch_jobs(keywords: str, location: str = "Saudi Arabia") -> Dict[str, Any]:
    return _make_mcp_request(
        "fetch_jobs", 
        {"keywords": keywords, "location": location},
        timeout=45
    )


def call_mcp_generate_cover_letter(job_title: str, company_name: str, resume_text: str, job_description: str = "") -> Dict[str, Any]:
    return _make_mcp_request(
        "generate_cover_letter", 
        {
            "job_title": job_title,
            "company_name": company_name,
            "resume_text": resume_text,
            "job_description": job_description
        },
        timeout=90
    )


def format_json_for_display(json_data: Any, indent: int = 2) -> str:
    """Format JSON for pretty display."""
    return json.dumps(json_data, indent=indent, ensure_ascii=False)


# Sample resumes (Keep existing data)
SAMPLE_RESUMES = {
    "Software Engineer": """John Doe
Software Engineer

EXPERIENCE:
- Developed web applications using Python and JavaScript
- Worked with databases and APIs
- Collaborated with team members

EDUCATION:
- Bachelor's in Computer Science

SKILLS:
- Python, JavaScript, SQL""",
    
    "Data Scientist": """Jane Smith
Data Scientist

EXPERIENCE:
- Analyzed data using Python and R
- Created machine learning models
- Presented findings to stakeholders

EDUCATION:
- Master's in Data Science

SKILLS:
- Python, R, Machine Learning, SQL""",
    
    "Marketing Manager": """Alice Johnson
Marketing Manager

EXPERIENCE:
- Managed marketing campaigns
- Increased brand awareness
- Led team of 5 people

EDUCATION:
- MBA in Marketing

SKILLS:
- Social Media, SEO, Content Strategy"""
}


def get_sample_resume(name: str) -> Optional[str]:
    """Get a sample resume by name."""
    return SAMPLE_RESUMES.get(name)


def get_sample_resume_names() -> list:
    """Get list of available sample resume names."""
    return list(SAMPLE_RESUMES.keys())
