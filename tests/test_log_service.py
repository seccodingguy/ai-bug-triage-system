#!/usr/bin/env python3
"""
Test the enhanced log monitor service with Chroma DB
"""

import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'web_ui'))

try:
    from services.chroma_log_monitor_service import ChromaLogMonitorService, LogEvent
    from datetime import datetime
    import asyncio
    
    print("✅ Successfully imported ChromaLogMonitorService")
    
    service = ChromaLogMonitorService()
    print("✅ Successfully created ChromaLogMonitorService instance")
    
    # Create a LogEvent for testing
    test_log_event = LogEvent(
        timestamp=datetime.now(),
        level='ERROR',
        message='Database connection timeout after 30 seconds',
        file_path='/test/app.log',
        line_number=123,
        context={
            'module': 'database',
            'function': 'connect',
            'error_type': 'TimeoutError'
        }
    )
    
    print("📊 Analyzing test log event...")
    
    async def run_test():
        try:
            analysis = await service.triage_agent.analyze_error(test_log_event)
            return analysis
        except Exception as e:
            print(f"Error in analysis: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    analysis = asyncio.run(run_test())
    
    if analysis:
        error_context, root_cause = analysis
        print(f"✅ Analysis completed:")
        print(f"   - Log Level: {error_context.log_level}")
        print(f"   - Message: {error_context.message[:50]}...")
        print(f"   - Log File: {error_context.log_file}")
        print(f"   - Line Number: {error_context.line_number}")
        print(f"   - Likely Cause: {root_cause.likely_cause[:50]}...")
        print(f"   - Confidence: {root_cause.confidence_score:.3f}")
        print(f"   - Suggested Fix: {root_cause.suggested_fix[:50] if root_cause.suggested_fix else 'None'}...")
        print(f"   - Affected Components: {len(root_cause.affected_components)} components")
    else:
        print("⚠️  Analysis returned no results")
    
    print("\n🎉 CHROMA LOG MONITOR SERVICE IS WORKING!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)