#!/usr/bin/env python3
"""
Ice Dive Search Engine Backend API Tests
Tests all authentication, search, and user management endpoints
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any

class IceDiveAPITester:
    def __init__(self, base_url="https://ice-search-hub.preview.emergentagent.com"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        self.tests_run = 0
        self.tests_passed = 0
        self.user_id = None
        self.admin_credentials = {
            "email": "admin@icedive.com",
            "password": "IceDive2024!"
        }

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        
        if details and success:
            print(f"   {details}")

    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, 
                 data: Dict[Any, Any] = None, check_response: bool = True) -> tuple[bool, Dict[Any, Any]]:
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        
        try:
            if method == 'GET':
                response = self.session.get(url)
            elif method == 'POST':
                response = self.session.post(url, json=data)
            elif method == 'DELETE':
                response = self.session.delete(url)
            else:
                raise ValueError(f"Unsupported method: {method}")

            success = response.status_code == expected_status
            response_data = {}
            
            if check_response:
                try:
                    response_data = response.json()
                except:
                    response_data = {"raw_response": response.text}
            
            details = f"Status: {response.status_code}"
            if not success:
                details += f" (expected {expected_status})"
                if response_data:
                    details += f" - {response_data.get('detail', response_data)}"
            
            self.log_test(name, success, details)
            return success, response_data

        except Exception as e:
            self.log_test(name, False, f"Exception: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test health endpoint"""
        return self.run_test("Health Check", "GET", "health", 200)

    def test_admin_login(self):
        """Test admin login"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            self.admin_credentials
        )
        if success and "id" in response:
            self.user_id = response["id"]
            return True
        return False

    def test_user_registration(self):
        """Test user registration"""
        test_user = {
            "name": "Test User",
            "email": f"test_{datetime.now().strftime('%H%M%S')}@test.com",
            "password": "TestPass123!"
        }
        
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            test_user
        )
        return success, test_user

    def test_get_current_user(self):
        """Test getting current user info"""
        return self.run_test("Get Current User", "GET", "auth/me", 200)

    def test_web_search(self):
        """Test web search functionality"""
        search_data = {
            "query": "python programming",
            "search_type": "web",
            "max_results": 5
        }
        
        success, response = self.run_test(
            "Web Search",
            "POST",
            "search",
            200,
            search_data
        )
        
        if success:
            # Verify response structure
            required_fields = ["query", "search_type", "total_results", "results"]
            if all(field in response for field in required_fields):
                results_count = len(response.get("results", []))
                self.log_test("Web Search Response Structure", True, f"Found {results_count} results")
                return True
            else:
                self.log_test("Web Search Response Structure", False, "Missing required fields")
        
        return success

    def test_image_search(self):
        """Test image search functionality"""
        search_data = {
            "query": "cats",
            "search_type": "images",
            "max_results": 5
        }
        
        success, response = self.run_test(
            "Image Search",
            "POST",
            "search",
            200,
            search_data
        )
        
        if success and response.get("results"):
            # Check if image results have image_url or thumbnail_url
            first_result = response["results"][0]
            has_image_fields = "image_url" in first_result or "thumbnail_url" in first_result
            self.log_test("Image Search Fields", has_image_fields, 
                         "Image results contain image URLs" if has_image_fields else "Missing image URLs")
        
        return success

    def test_video_search(self):
        """Test video search functionality"""
        search_data = {
            "query": "tutorial",
            "search_type": "videos",
            "max_results": 5
        }
        
        success, response = self.run_test(
            "Video Search",
            "POST",
            "search",
            200,
            search_data
        )
        
        if success and response.get("results"):
            # Check if video results have thumbnail_url
            first_result = response["results"][0]
            has_video_fields = "thumbnail_url" in first_result
            self.log_test("Video Search Fields", has_video_fields,
                         "Video results contain thumbnails" if has_video_fields else "Missing video thumbnails")
        
        return success

    def test_search_history(self):
        """Test search history functionality"""
        # First perform a search to create history
        search_data = {
            "query": "test history search",
            "search_type": "web",
            "max_results": 3
        }
        
        search_success, _ = self.run_test(
            "Create Search History",
            "POST",
            "search",
            200,
            search_data
        )
        
        if not search_success:
            return False
        
        # Now get search history
        success, response = self.run_test(
            "Get Search History",
            "GET",
            "search/history",
            200
        )
        
        if success and isinstance(response, list):
            self.log_test("Search History Structure", True, f"Found {len(response)} history items")
            return True
        
        return success

    def test_saved_searches(self):
        """Test saved searches functionality"""
        # Save a search
        save_data = {
            "query": "test saved search",
            "search_type": "web",
            "name": "My Test Search"
        }
        
        save_success, save_response = self.run_test(
            "Save Search",
            "POST",
            "saved-searches",
            200,
            save_data
        )
        
        if not save_success:
            return False
        
        # Get saved searches
        get_success, get_response = self.run_test(
            "Get Saved Searches",
            "GET",
            "saved-searches",
            200
        )
        
        if get_success and isinstance(get_response, list):
            self.log_test("Saved Searches Structure", True, f"Found {len(get_response)} saved searches")
            
            # Try to delete the saved search if we have an ID
            if save_response.get("id"):
                delete_success, _ = self.run_test(
                    "Delete Saved Search",
                    "DELETE",
                    f"saved-searches/{save_response['id']}",
                    200
                )
                return delete_success
        
        return get_success

    def test_logout(self):
        """Test logout functionality"""
        return self.run_test("Logout", "POST", "auth/logout", 200)

    def test_unauthenticated_access(self):
        """Test that protected endpoints require authentication"""
        # Clear session cookies
        self.session.cookies.clear()
        
        # Try to access protected endpoint
        success, _ = self.run_test(
            "Unauthenticated Access (should fail)",
            "GET",
            "auth/me",
            401
        )
        return success

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("🚀 Starting Ice Dive API Tests")
        print(f"🌐 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Basic connectivity
        if not self.test_health_check()[0]:
            print("❌ Health check failed - stopping tests")
            return False
        
        # Authentication tests
        if not self.test_admin_login():
            print("❌ Admin login failed - stopping tests")
            return False
        
        self.test_get_current_user()
        
        # Registration test (creates new user)
        reg_success, test_user = self.test_user_registration()
        
        # Search functionality tests
        self.test_web_search()
        self.test_image_search()
        self.test_video_search()
        
        # User-specific features (requires login)
        self.test_search_history()
        self.test_saved_searches()
        
        # Logout
        self.test_logout()
        
        # Security test
        self.test_unauthenticated_access()
        
        # Summary
        print("=" * 60)
        print(f"📊 Tests completed: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run) * 100 if self.tests_run > 0 else 0
        print(f"📈 Success rate: {success_rate:.1f}%")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return True
        else:
            print("⚠️  Some tests failed")
            return False

def main():
    """Main test runner"""
    tester = IceDiveAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())