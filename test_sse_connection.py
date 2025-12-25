"""
Simple test script to verify SSE connection works
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.mcp_client import call_mcp_analyze_resume

# Test with simple text
print("🧪 Testing MCP SSE Connection...")
print("=" * 50)

result = call_mcp_analyze_resume("John Doe, Software Engineer with 5 years of Python experience.")

print("\n📊 Result:")
print(f"Success: {result['success']}")
print(f"Duration: {result['duration_ms']}ms")
print(f"\n📤 Request:")
print(result['request'])
print(f"\n📥 Response:")
print(result['response'])
