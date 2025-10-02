#!/usr/bin/env python3
"""
Test script for Kinesis webhook endpoint
Simulates Kinesis records being sent to the FastAPI application
"""
import asyncio
import base64
import json
import sys
from typing import Dict, Any, List
import httpx


# Test configuration
API_BASE_URL = "http://localhost:8000"
SESSION_ID = "test-session-123"


def create_kinesis_record(session_id: str, source: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a mock Kinesis record
    
    Args:
        session_id: Session identifier
        source: Data source name
        payload: Data payload
        
    Returns:
        Kinesis record structure
    """
    # Create data payload
    data = {
        "session_id": session_id,
        "source": source,
        "payload": payload,
        "metadata": {
            "test": True
        }
    }
    
    # Encode to base64 (simulating Kinesis)
    data_json = json.dumps(data)
    data_b64 = base64.b64encode(data_json.encode()).decode()
    
    return {
        "kinesis": {
            "data": data_b64,
            "partitionKey": session_id,
            "sequenceNumber": "12345",
            "approximateArrivalTimestamp": 1234567890
        },
        "eventID": f"test-event-{source}",
        "eventName": "aws:kinesis:record",
        "eventSource": "aws:kinesis",
        "awsRegion": "us-east-1"
    }


async def send_webhook(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Send webhook request to FastAPI
    
    Args:
        records: List of Kinesis records
        
    Returns:
        API response
    """
    payload = {"Records": records}
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE_URL}/api/v1/kinesis-webhook",
            json=payload,
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()


async def check_session_status(session_id: str) -> Dict[str, Any]:
    """
    Check session status
    
    Args:
        session_id: Session identifier
        
    Returns:
        Session status
    """
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_BASE_URL}/api/v1/session/{session_id}/status",
            timeout=10.0
        )
        if response.status_code == 404:
            return {"status": "not_found"}
        response.raise_for_status()
        return response.json()


async def test_single_source():
    """Test sending data from a single source"""
    print("\n" + "="*60)
    print("TEST 1: Single Source (Source A)")
    print("="*60)
    
    record = create_kinesis_record(
        session_id=SESSION_ID,
        source="source_a",
        payload={"temperature": 25.5, "humidity": 60}
    )
    
    print(f"\n📤 Sending Source A data...")
    response = await send_webhook([record])
    print(f"✅ Response: {json.dumps(response, indent=2)}")
    
    # Check status
    status = await check_session_status(SESSION_ID)
    print(f"\n📊 Session Status: {json.dumps(status, indent=2)}")


async def test_two_sources():
    """Test sending data from two sources"""
    print("\n" + "="*60)
    print("TEST 2: Two Sources (Source A + B)")
    print("="*60)
    
    records = [
        create_kinesis_record(
            session_id=SESSION_ID,
            source="source_a",
            payload={"temperature": 25.5, "humidity": 60}
        ),
        create_kinesis_record(
            session_id=SESSION_ID,
            source="source_b",
            payload={"pressure": 1013.25, "altitude": 100}
        )
    ]
    
    print(f"\n📤 Sending Source A + B data...")
    response = await send_webhook(records)
    print(f"✅ Response: {json.dumps(response, indent=2)}")
    
    # Check status
    status = await check_session_status(SESSION_ID)
    print(f"\n📊 Session Status: {json.dumps(status, indent=2)}")


async def test_complete_session():
    """Test completing a session with all three sources"""
    print("\n" + "="*60)
    print("TEST 3: Complete Session (All Sources)")
    print("="*60)
    
    # Send Source A
    print(f"\n📤 Sending Source A...")
    record_a = create_kinesis_record(
        session_id=SESSION_ID,
        source="source_a",
        payload={"temperature": 25.5, "humidity": 60}
    )
    response_a = await send_webhook([record_a])
    print(f"✅ Source A Response: {json.dumps(response_a, indent=2)}")
    await asyncio.sleep(1)
    
    # Send Source B
    print(f"\n📤 Sending Source B...")
    record_b = create_kinesis_record(
        session_id=SESSION_ID,
        source="source_b",
        payload={"pressure": 1013.25, "altitude": 100}
    )
    response_b = await send_webhook([record_b])
    print(f"✅ Source B Response: {json.dumps(response_b, indent=2)}")
    await asyncio.sleep(1)
    
    # Send Source C (completes the session)
    print(f"\n📤 Sending Source C (should complete session)...")
    record_c = create_kinesis_record(
        session_id=SESSION_ID,
        source="source_c",
        payload={"wind_speed": 15.5, "direction": "NW"}
    )
    response_c = await send_webhook([record_c])
    print(f"✅ Source C Response: {json.dumps(response_c, indent=2)}")
    
    # Check final status
    status = await check_session_status(SESSION_ID)
    print(f"\n📊 Final Session Status: {json.dumps(status, indent=2)}")
    
    if response_c.get("completed_sessions"):
        print(f"\n🎉 Session completed! Aggregated data sent to WebSocket!")


async def test_duplicate_source():
    """Test sending duplicate data from same source"""
    print("\n" + "="*60)
    print("TEST 4: Duplicate Source (Idempotency)")
    print("="*60)
    
    session_id = "test-session-duplicate"
    
    record = create_kinesis_record(
        session_id=session_id,
        source="source_a",
        payload={"version": 1, "data": "first"}
    )
    
    print(f"\n📤 Sending Source A (first time)...")
    response1 = await send_webhook([record])
    print(f"✅ Response 1: {json.dumps(response1, indent=2)}")
    
    # Send same source again with different data
    record2 = create_kinesis_record(
        session_id=session_id,
        source="source_a",
        payload={"version": 2, "data": "second"}
    )
    
    print(f"\n📤 Sending Source A (second time - should update)...")
    response2 = await send_webhook([record2])
    print(f"✅ Response 2: {json.dumps(response2, indent=2)}")
    
    # Check status
    status = await check_session_status(session_id)
    print(f"\n📊 Session Status: {json.dumps(status, indent=2)}")


async def test_health_check():
    """Test health check endpoint"""
    print("\n" + "="*60)
    print("TEST: Health Check")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{API_BASE_URL}/health", timeout=10.0)
        response.raise_for_status()
        health = response.json()
        print(f"\n✅ Health Status: {json.dumps(health, indent=2)}")


async def test_websocket_stats():
    """Test WebSocket statistics endpoint"""
    print("\n" + "="*60)
    print("TEST: WebSocket Statistics")
    print("="*60)
    
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{API_BASE_URL}/api/v1/websocket-stats",
            timeout=10.0
        )
        response.raise_for_status()
        stats = response.json()
        print(f"\n📊 WebSocket Stats: {json.dumps(stats, indent=2)}")


async def run_all_tests():
    """Run all tests sequentially"""
    print("\n" + "🧪 "*20)
    print("STARTING COMPREHENSIVE TEST SUITE")
    print("🧪 "*20)
    
    try:
        # Health check first
        await test_health_check()
        
        # WebSocket stats
        await test_websocket_stats()
        
        # Test scenarios
        await test_single_source()
        await asyncio.sleep(2)
        
        await test_two_sources()
        await asyncio.sleep(2)
        
        # Clean test - new session ID
        global SESSION_ID
        SESSION_ID = "test-session-complete"
        await test_complete_session()
        await asyncio.sleep(2)
        
        await test_duplicate_source()
        
        # Final stats
        await test_websocket_stats()
        
        print("\n" + "="*60)
        print("✅ ALL TESTS COMPLETED SUCCESSFULLY!")
        print("="*60)
        
    except httpx.HTTPError as e:
        print(f"\n❌ HTTP Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


async def interactive_mode():
    """Interactive testing mode"""
    print("\n" + "="*60)
    print("INTERACTIVE MODE")
    print("="*60)
    
    while True:
        print("\n📋 Available Tests:")
        print("1. Single Source")
        print("2. Two Sources")
        print("3. Complete Session (All 3 Sources)")
        print("4. Duplicate Source (Idempotency)")
        print("5. Health Check")
        print("6. WebSocket Stats")
        print("7. Run All Tests")
        print("0. Exit")
        
        choice = input("\nSelect test (0-7): ").strip()
        
        if choice == "0":
            print("👋 Goodbye!")
            break
        elif choice == "1":
            await test_single_source()
        elif choice == "2":
            await test_two_sources()
        elif choice == "3":
            await test_complete_session()
        elif choice == "4":
            await test_duplicate_source()
        elif choice == "5":
            await test_health_check()
        elif choice == "6":
            await test_websocket_stats()
        elif choice == "7":
            await run_all_tests()
        else:
            print("❌ Invalid choice!")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(description="Test Kinesis Webhook")
    parser.add_argument(
        "--mode",
        choices=["all", "interactive"],
        default="all",
        help="Test mode: 'all' runs all tests, 'interactive' for manual testing"
    )
    parser.add_argument(
        "--url",
        default="http://localhost:8000",
        help="API base URL"
    )
    parser.add_argument(
        "--session-id",
        default="test-session-123",
        help="Session ID for testing"
    )

    args = parser.parse_args()

    # Update globals
    global API_BASE_URL, SESSION_ID
    API_BASE_URL = args.url
    SESSION_ID = args.session_id

    print(f"\n🔧 Configuration:")
    print(f"   API URL: {API_BASE_URL}")
    print(f"   Session ID: {SESSION_ID}")

    # Run tests
    if args.mode == "all":
        asyncio.run(run_all_tests())
    else:
        asyncio.run(interactive_mode())


if __name__ == "__main__":
    main()
