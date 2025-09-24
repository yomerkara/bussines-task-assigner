#!/usr/bin/env python3
"""
test_free_llm.py
Test script for free/local LLM integration
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv
import requests

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# Load environment variables
load_dotenv()


def check_ollama_status():
    """Check if Ollama is running and available"""
    print("=== Checking Ollama Status ===")

    try:
        response = requests.get("http://localhost:11434/api/version", timeout=5)
        if response.status_code == 200:
            version_info = response.json()
            print(f"✅ Ollama is running (version: {version_info.get('version', 'unknown')})")

            # Check available models
            models_response = requests.get("http://localhost:11434/api/tags", timeout=5)
            if models_response.status_code == 200:
                models_data = models_response.json()
                models = [model['name'] for model in models_data.get('models', [])]

                if models:
                    print(f"✅ Available models: {', '.join(models)}")
                    return True, models[0]  # Return first available model
                else:
                    print("⚠️ Ollama is running but no models are installed")
                    print("Install a model with: ollama pull llama2")
                    return False, None
            else:
                print("⚠️ Could not retrieve model list")
                return False, None
        else:
            print(f"❌ Ollama responded with status {response.status_code}")
            return False, None

    except requests.exceptions.ConnectionError:
        print("❌ Ollama is not running on localhost:11434")
        print("Start Ollama with: ollama serve")
        return False, None
    except Exception as e:
        print(f"❌ Error checking Ollama: {str(e)}")
        return False, None

    print()


def check_huggingface_status():
    """Check HuggingFace API availability"""
    print("=== Checking HuggingFace Status ===")

    try:
        # Test with a simple model
        test_url = "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium"
        headers = {}

        hf_key = os.getenv('HF_API_KEY')
        if hf_key:
            headers["Authorization"] = f"Bearer {hf_key}"
            print(f"✅ HuggingFace API key found: {hf_key[:10]}...")
        else:
            print("⚠️ No HuggingFace API key found (using free tier)")

        # Simple test request
        response = requests.post(
            test_url,
            headers=headers,
            json={"inputs": "Hello"},
            timeout=30
        )

        if response.status_code == 200:
            print("✅ HuggingFace API is accessible")
            return True
        elif response.status_code == 503:
            print("⚠️ HuggingFace model is loading (try again in a few minutes)")
            return False
        else:
            print(f"⚠️ HuggingFace returned status {response.status_code}")
            return False

    except Exception as e:
        print(f"❌ Error checking HuggingFace: {str(e)}")
        return False

    print()


def test_llm_providers():
    """Test all available LLM providers"""
    print("=== Testing LLM Providers ===")

    try:
        from services.llm_service import LLMService, OllamaProvider, HuggingFaceProvider, MockProvider

        # Test Mock Provider (always works)
        print("1. Testing Mock Provider...")
        mock_provider = MockProvider()
        mock_result = mock_provider.generate_response([
            {"role": "user", "content": "Test document QA: How many computers in inventory?"}
        ])

        if mock_result['success']:
            print("   ✅ Mock Provider working")
            print(f"   Response preview: {mock_result['response'][:80]}...")
        else:
            print("   ❌ Mock Provider failed (this shouldn't happen)")

        print()

        # Test Ollama Provider
        print("2. Testing Ollama Provider...")
        ollama_working, model = check_ollama_status()

        if ollama_working:
            try:
                ollama_provider = OllamaProvider(model)
                ollama_result = ollama_provider.generate_response([
                    {"role": "user", "content": "What is 2+2?"}
                ], temperature=0.1)

                if ollama_result['success']:
                    print(f"   ✅ Ollama Provider working with {model}")
                    print(f"   Response: {ollama_result['response'][:80]}...")
                else:
                    print(f"   ❌ Ollama Provider error: {ollama_result['error']}")
            except Exception as e:
                print(f"   ❌ Ollama Provider exception: {str(e)}")

        print()

        # Test HuggingFace Provider
        print("3. Testing HuggingFace Provider...")
        if check_huggingface_status():
            try:
                hf_provider = HuggingFaceProvider()
                hf_result = hf_provider.generate_response([
                    {"role": "user", "content": "Hello, how are you?"}
                ])

                if hf_result['success']:
                    print("   ✅ HuggingFace Provider working")
                    print(f"   Response: {hf_result['response'][:80]}...")
                else:
                    print(f"   ❌ HuggingFace Provider error: {hf_result['error']}")
            except Exception as e:
                print(f"   ❌ HuggingFace Provider exception: {str(e)}")

        print()

        # Test Integrated LLM Service
        print("4. Testing Integrated LLM Service...")
        llm_service = LLMService()

        print(f"   Current Provider: {llm_service.get_current_provider()}")
        print(f"   Service Available: {llm_service.is_available()}")

        if llm_service.is_available():
            # Test document QA
            doc_result = llm_service.document_qa(
                query="How many laptops are mentioned?",
                document_context="The IT inventory shows 45 Dell laptops and 23 MacBook Pros in our office."
            )

            if doc_result['success']:
                print("   ✅ Document QA working")
                print(f"   Response: {doc_result['response'][:100]}...")
            else:
                print(f"   ❌ Document QA failed: {doc_result.get('error', 'unknown error')}")

        return True

    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure you have created services/llm_service.py")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


def test_turkish_support():
    """Test Turkish language support"""
    print("=== Testing Turkish Language Support ===")

    try:
        from services.llm_service import LLMService

        llm = LLMService()

        if llm.is_available():
            turkish_test = llm.document_qa(
                query="Kaç tane bilgisayar var?",
                document_context="Şirket envanterinde 45 Dell laptop ve 23 MacBook Pro bulunmaktadır. Toplam 68 bilgisayar mevcuttur."
            )

            if turkish_test['success']:
                print("✅ Turkish language support working")
                print(f"Response: {turkish_test['response'][:100]}...")
            else:
                print(f"❌ Turkish test failed: {turkish_test.get('error', 'unknown')}")
        else:
            print("⚠️ LLM service not available for Turkish test")

    except Exception as e:
        print(f"❌ Turkish test error: {e}")

    print()


def show_setup_recommendations():
    """Show setup recommendations based on test results"""
    print("=== Setup Recommendations ===")

    ollama_working, _ = check_ollama_status()
    hf_working = check_huggingface_status()

    if ollama_working:
        print("🎉 RECOMMENDED: Ollama is working perfectly!")
        print("   - Best performance and privacy")
        print("   - No API costs or limits")
        print("   - Good Turkish support")

    elif hf_working:
        print("👍 GOOD: HuggingFace is available")
        print("   - Free tier with some limits")
        print("   - No local installation needed")
        print("   - Consider getting a free API key for better limits")

    else:
        print("⚠️ FALLBACK: Using Mock Provider")
        print("   - Good for UI development")
        print("   - Install Ollama for better experience:")
        print("     curl -fsSL https://ollama.ai/install.sh | sh")
        print("     ollama serve")
        print("     ollama pull llama2")

    print()


def main():
    """Main test function"""
    print("🤖 Workday LLM Assistant - Free/Local Integration Test\n")

    # Check environment
    print("=== Environment Check ===")
    env_file = Path('.env')
    if env_file.exists():
        print("✅ .env file found")
    else:
        print("⚠️ .env file not found (using defaults)")

    environment = os.getenv('ENVIRONMENT', 'development')
    print(f"Environment: {environment}")
    print()

    # Test all providers
    if test_llm_providers():
        print("✅ Provider tests completed")
    else:
        print("❌ Provider tests failed")
        return

    # Test Turkish support
    test_turkish_support()

    # Show recommendations
    show_setup_recommendations()

    print("=== Test Complete ===")
    print("Your system is ready for development!")


if __name__ == "__main__":
    main()