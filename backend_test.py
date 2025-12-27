#!/usr/bin/env python3

import requests
import sys
import json
from datetime import datetime

class PitchUpAITester:
    def __init__(self, base_url="https://github2deck.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def test_api_health(self):
        """Test basic API connectivity"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}, Response: {response.text[:100]}"
            self.log_test("API Health Check", success, details)
            return success
        except Exception as e:
            self.log_test("API Health Check", False, str(e))
            return False

    def test_generate_endpoint_invalid_url(self):
        """Test generate endpoint with invalid URL"""
        try:
            response = requests.post(
                f"{self.api_url}/generate",
                json={"repo_url": "invalid-url"},
                timeout=30
            )
            # Should return 400 or 500 for invalid URL
            success = response.status_code in [400, 500]
            details = f"Status: {response.status_code}, Response: {response.text[:200]}"
            self.log_test("Generate - Invalid URL", success, details)
            return success
        except Exception as e:
            self.log_test("Generate - Invalid URL", False, str(e))
            return False

    def test_generate_endpoint_valid_url(self):
        """Test generate endpoint with valid GitHub URL"""
        test_repo = "https://github.com/facebook/react"
        
        try:
            print(f"\n🔄 Testing with repository: {test_repo}")
            print("⏳ This may take 1-2 minutes due to AI processing...")
            
            response = requests.post(
                f"{self.api_url}/generate",
                json={"repo_url": test_repo},
                timeout=120  # Extended timeout for AI processing
            )
            
            success = response.status_code == 200
            
            if success:
                data = response.json()
                
                # Validate response structure
                required_fields = ["status", "repo_info", "pitch_deck", "pitch_script", "architecture_diagram"]
                missing_fields = [field for field in required_fields if field not in data]
                
                if missing_fields:
                    success = False
                    details = f"Missing fields: {missing_fields}"
                else:
                    # Validate pitch deck structure
                    pitch_deck = data.get("pitch_deck", [])
                    if not isinstance(pitch_deck, list) or len(pitch_deck) == 0:
                        success = False
                        details = "Pitch deck is empty or invalid format"
                    elif len(pitch_deck) < 6:  # Should have at least 6 slides
                        success = False
                        details = f"Pitch deck has only {len(pitch_deck)} slides, expected at least 6"
                    else:
                        # Check slide structure
                        first_slide = pitch_deck[0]
                        if not isinstance(first_slide, dict) or "title" not in first_slide or "content" not in first_slide:
                            success = False
                            details = "Invalid slide structure"
                        else:
                            details = f"Generated {len(pitch_deck)} slides, script length: {len(data.get('pitch_script', ''))}, diagram: {'Yes' if data.get('architecture_diagram') else 'No'}"
                
                # Log additional details
                if success:
                    print(f"📊 Pitch Deck: {len(data.get('pitch_deck', []))} slides")
                    print(f"📝 Script: {len(data.get('pitch_script', ''))} characters")
                    print(f"🏗️ Architecture: {'Generated' if data.get('architecture_diagram') else 'Missing'}")
                    print(f"📁 Repo: {data.get('repo_info', {}).get('repo_name', 'Unknown')}")
            else:
                details = f"Status: {response.status_code}, Response: {response.text[:300]}"
            
            self.log_test("Generate - Valid GitHub URL", success, details)
            return success, response.json() if success else {}
            
        except requests.exceptions.Timeout:
            self.log_test("Generate - Valid GitHub URL", False, "Request timeout (>120s)")
            return False, {}
        except Exception as e:
            self.log_test("Generate - Valid GitHub URL", False, str(e))
            return False, {}

    def test_cors_headers(self):
        """Test CORS headers"""
        try:
            response = requests.options(f"{self.api_url}/generate")
            cors_header = response.headers.get('Access-Control-Allow-Origin')
            success = cors_header is not None
            details = f"CORS header: {cors_header}"
            self.log_test("CORS Headers", success, details)
            return success
        except Exception as e:
            self.log_test("CORS Headers", False, str(e))
            return False

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting PitchUpAI Backend Tests")
        print(f"🌐 Testing API at: {self.api_url}")
        print("=" * 50)
        
        # Test 1: API Health
        if not self.test_api_health():
            print("❌ API is not accessible. Stopping tests.")
            return False
        
        # Test 2: CORS
        self.test_cors_headers()
        
        # Test 3: Invalid URL handling
        self.test_generate_endpoint_invalid_url()
        
        # Test 4: Valid URL processing (main test)
        success, result_data = self.test_generate_endpoint_valid_url()
        
        # Print summary
        print("\n" + "=" * 50)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️ Some tests failed. Check details above.")
            return False

def main():
    tester = PitchUpAITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())