#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Productivity Diary App
Tests authentication, todos, diary entries, and rating system with avatar generation
"""

import requests
import json
import base64
import time
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('/app/frontend/.env')

# Configuration
BASE_URL = os.getenv('EXPO_PUBLIC_BACKEND_URL', 'https://daymate-10.preview.emergentagent.com')
API_BASE = f"{BASE_URL}/api"

class BackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.auth_token = None
        self.user_id = None
        self.test_results = {
            'authentication': {'passed': 0, 'failed': 0, 'details': []},
            'todos': {'passed': 0, 'failed': 0, 'details': []},
            'diary': {'passed': 0, 'failed': 0, 'details': []},
            'ratings': {'passed': 0, 'failed': 0, 'details': []}
        }
        
    def log_result(self, category, test_name, success, message, response_data=None):
        """Log test result"""
        if success:
            self.test_results[category]['passed'] += 1
            status = "✅ PASS"
        else:
            self.test_results[category]['failed'] += 1
            status = "❌ FAIL"
            
        detail = {
            'test': test_name,
            'status': status,
            'message': message,
            'response_data': response_data
        }
        self.test_results[category]['details'].append(detail)
        print(f"{status}: {test_name} - {message}")
        
    def test_authentication(self):
        """Test user authentication flow"""
        print("\n=== TESTING AUTHENTICATION ===")
        
        # Generate unique test user
        timestamp = int(time.time())
        test_email = f"testuser{timestamp}@example.com"
        test_password = "SecurePass123!"
        test_name = f"Test User {timestamp}"
        
        # Test 1: User Signup
        try:
            signup_data = {
                "email": test_email,
                "password": test_password,
                "name": test_name
            }
            response = self.session.post(f"{API_BASE}/auth/signup", json=signup_data)
            
            if response.status_code == 200:
                data = response.json()
                if 'token' in data and 'id' in data:
                    self.auth_token = data['token']
                    self.user_id = data['id']
                    self.log_result('authentication', 'User Signup', True, 
                                  f"User created successfully with ID: {self.user_id}")
                else:
                    self.log_result('authentication', 'User Signup', False, 
                                  "Missing token or ID in response", data)
            else:
                self.log_result('authentication', 'User Signup', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('authentication', 'User Signup', False, f"Exception: {str(e)}")
            
        # Test 2: User Login
        try:
            login_data = {
                "email": test_email,
                "password": test_password
            }
            response = self.session.post(f"{API_BASE}/auth/login", json=login_data)
            
            if response.status_code == 200:
                data = response.json()
                if 'token' in data and data['id'] == self.user_id:
                    self.log_result('authentication', 'User Login', True, 
                                  "Login successful with correct user ID")
                else:
                    self.log_result('authentication', 'User Login', False, 
                                  "Token missing or user ID mismatch", data)
            else:
                self.log_result('authentication', 'User Login', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('authentication', 'User Login', False, f"Exception: {str(e)}")
            
        # Test 3: Invalid Login
        try:
            invalid_login = {
                "email": test_email,
                "password": "wrongpassword"
            }
            response = self.session.post(f"{API_BASE}/auth/login", json=invalid_login)
            
            if response.status_code == 401:
                self.log_result('authentication', 'Invalid Login Rejection', True, 
                              "Invalid credentials properly rejected")
            else:
                self.log_result('authentication', 'Invalid Login Rejection', False, 
                              f"Expected 401, got {response.status_code}")
        except Exception as e:
            self.log_result('authentication', 'Invalid Login Rejection', False, f"Exception: {str(e)}")
            
        # Test 4: JWT Token Validation
        if self.auth_token:
            try:
                headers = {"Authorization": f"Bearer {self.auth_token}"}
                response = self.session.get(f"{API_BASE}/todos/daily", headers=headers)
                
                if response.status_code in [200, 404]:  # 404 is ok if no todos exist
                    self.log_result('authentication', 'JWT Token Validation', True, 
                                  "JWT token accepted by protected endpoint")
                else:
                    self.log_result('authentication', 'JWT Token Validation', False, 
                                  f"Protected endpoint returned {response.status_code}")
            except Exception as e:
                self.log_result('authentication', 'JWT Token Validation', False, f"Exception: {str(e)}")
        
    def test_todos(self):
        """Test todo list operations"""
        print("\n=== TESTING TODO OPERATIONS ===")
        
        if not self.auth_token:
            self.log_result('todos', 'Todo Tests', False, "No auth token available")
            return
            
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        todo_types = ['daily', 'weekly', 'monthly', 'annually']
        
        for todo_type in todo_types:
            # Test 1: Get empty todo list
            try:
                response = self.session.get(f"{API_BASE}/todos/{todo_type}", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if 'tasks' in data:
                        self.log_result('todos', f'Get Empty {todo_type.title()} Todos', True, 
                                      f"Retrieved {len(data['tasks'])} tasks")
                    else:
                        self.log_result('todos', f'Get Empty {todo_type.title()} Todos', False, 
                                      "Missing 'tasks' field in response", data)
                else:
                    self.log_result('todos', f'Get Empty {todo_type.title()} Todos', False, 
                                  f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_result('todos', f'Get Empty {todo_type.title()} Todos', False, f"Exception: {str(e)}")
                
            # Test 2: Create todo list
            try:
                test_tasks = [
                    {
                        "id": f"task-{todo_type}-1",
                        "text": f"Complete {todo_type} task 1",
                        "completed": False,
                        "created_at": datetime.utcnow().isoformat()
                    },
                    {
                        "id": f"task-{todo_type}-2", 
                        "text": f"Complete {todo_type} task 2",
                        "completed": True,
                        "created_at": datetime.utcnow().isoformat()
                    }
                ]
                
                todo_data = {
                    "type": todo_type,
                    "tasks": test_tasks
                }
                
                response = self.session.post(f"{API_BASE}/todos/{todo_type}", 
                                           json=todo_data, headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success') and 'tasks' in data:
                        self.log_result('todos', f'Create {todo_type.title()} Todos', True, 
                                      f"Created {len(data['tasks'])} tasks")
                    else:
                        self.log_result('todos', f'Create {todo_type.title()} Todos', False, 
                                      "Missing success flag or tasks", data)
                else:
                    self.log_result('todos', f'Create {todo_type.title()} Todos', False, 
                                  f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_result('todos', f'Create {todo_type.title()} Todos', False, f"Exception: {str(e)}")
                
            # Test 3: Retrieve created todos
            try:
                response = self.session.get(f"{API_BASE}/todos/{todo_type}", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    if 'tasks' in data and len(data['tasks']) == 2:
                        self.log_result('todos', f'Retrieve {todo_type.title()} Todos', True, 
                                      f"Retrieved {len(data['tasks'])} tasks correctly")
                    else:
                        self.log_result('todos', f'Retrieve {todo_type.title()} Todos', False, 
                                      f"Expected 2 tasks, got {len(data.get('tasks', []))}", data)
                else:
                    self.log_result('todos', f'Retrieve {todo_type.title()} Todos', False, 
                                  f"HTTP {response.status_code}: {response.text}")
            except Exception as e:
                self.log_result('todos', f'Retrieve {todo_type.title()} Todos', False, f"Exception: {str(e)}")
    
    def test_diary(self):
        """Test diary entries with photos"""
        print("\n=== TESTING DIARY OPERATIONS ===")
        
        if not self.auth_token:
            self.log_result('diary', 'Diary Tests', False, "No auth token available")
            return
            
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        test_date = datetime.now().strftime('%Y-%m-%d')
        
        # Create sample base64 image (small 1x1 pixel PNG)
        sample_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        
        # Test 1: Get empty diary entry
        try:
            response = self.session.get(f"{API_BASE}/diary/{test_date}", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if 'photos' in data and 'note' in data:
                    self.log_result('diary', 'Get Empty Diary Entry', True, 
                                  f"Retrieved entry with {len(data['photos'])} photos")
                else:
                    self.log_result('diary', 'Get Empty Diary Entry', False, 
                                  "Missing photos or note field", data)
            else:
                self.log_result('diary', 'Get Empty Diary Entry', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('diary', 'Get Empty Diary Entry', False, f"Exception: {str(e)}")
            
        # Test 2: Save diary entry with 2 photos
        try:
            diary_data = {
                "date": test_date,
                "photos": [sample_image, sample_image],
                "note": "This is a test diary entry with two photos."
            }
            
            response = self.session.post(f"{API_BASE}/diary", json=diary_data, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    self.log_result('diary', 'Save Diary Entry (2 photos)', True, 
                                  "Diary entry saved successfully")
                else:
                    self.log_result('diary', 'Save Diary Entry (2 photos)', False, 
                                  "Success flag not set", data)
            else:
                self.log_result('diary', 'Save Diary Entry (2 photos)', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('diary', 'Save Diary Entry (2 photos)', False, f"Exception: {str(e)}")
            
        # Test 3: Retrieve saved diary entry
        try:
            response = self.session.get(f"{API_BASE}/diary/{test_date}", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if len(data.get('photos', [])) == 2 and data.get('note'):
                    self.log_result('diary', 'Retrieve Saved Diary Entry', True, 
                                  f"Retrieved entry with {len(data['photos'])} photos and note")
                else:
                    self.log_result('diary', 'Retrieve Saved Diary Entry', False, 
                                  f"Expected 2 photos and note, got {len(data.get('photos', []))} photos", data)
            else:
                self.log_result('diary', 'Retrieve Saved Diary Entry', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('diary', 'Retrieve Saved Diary Entry', False, f"Exception: {str(e)}")
            
        # Test 4: Test max 3 photos limit
        try:
            diary_data = {
                "date": test_date,
                "photos": [sample_image, sample_image, sample_image],  # Exactly 3 photos
                "note": "Testing 3 photos limit."
            }
            
            response = self.session.post(f"{API_BASE}/diary", json=diary_data, headers=headers)
            
            if response.status_code == 200:
                self.log_result('diary', 'Save Diary Entry (3 photos - limit)', True, 
                              "3 photos accepted (within limit)")
            else:
                self.log_result('diary', 'Save Diary Entry (3 photos - limit)', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('diary', 'Save Diary Entry (3 photos - limit)', False, f"Exception: {str(e)}")
            
        # Test 5: Test exceeding 3 photos limit
        try:
            diary_data = {
                "date": test_date,
                "photos": [sample_image, sample_image, sample_image, sample_image],  # 4 photos
                "note": "Testing exceeding photos limit."
            }
            
            response = self.session.post(f"{API_BASE}/diary", json=diary_data, headers=headers)
            
            if response.status_code == 400:
                self.log_result('diary', 'Reject Diary Entry (4 photos - over limit)', True, 
                              "4 photos correctly rejected")
            else:
                self.log_result('diary', 'Reject Diary Entry (4 photos - over limit)', False, 
                              f"Expected 400, got {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('diary', 'Reject Diary Entry (4 photos - over limit)', False, f"Exception: {str(e)}")
    
    def test_ratings(self):
        """Test rating system with avatar generation"""
        print("\n=== TESTING RATING SYSTEM ===")
        
        if not self.auth_token:
            self.log_result('ratings', 'Rating Tests', False, "No auth token available")
            return
            
        headers = {"Authorization": f"Bearer {self.auth_token}"}
        test_date = datetime.now().strftime('%Y-%m-%d')
        
        # Test 1: Get empty rating
        try:
            response = self.session.get(f"{API_BASE}/ratings/{test_date}", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data is None:
                    self.log_result('ratings', 'Get Empty Rating', True, 
                                  "No rating found (expected for new date)")
                else:
                    self.log_result('ratings', 'Get Empty Rating', True, 
                                  f"Retrieved existing rating: {data}")
            else:
                self.log_result('ratings', 'Get Empty Rating', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('ratings', 'Get Empty Rating', False, f"Exception: {str(e)}")
            
        # Test 2: Test invalid ratings (out of range)
        try:
            invalid_rating = {
                "date": test_date,
                "success": 11,  # Invalid: > 10
                "sociality": 5,
                "mood": 0  # Invalid: < 1
            }
            
            response = self.session.post(f"{API_BASE}/ratings", json=invalid_rating, headers=headers)
            
            if response.status_code == 400:
                self.log_result('ratings', 'Reject Invalid Ratings', True, 
                              "Invalid ratings (out of 1-10 range) correctly rejected")
            else:
                self.log_result('ratings', 'Reject Invalid Ratings', False, 
                              f"Expected 400, got {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('ratings', 'Reject Invalid Ratings', False, f"Exception: {str(e)}")
            
        # Test 3: Save valid rating with avatar generation (extended timeout)
        try:
            valid_rating = {
                "date": test_date,
                "success": 8,
                "sociality": 7,
                "mood": 9
            }
            
            print("⏳ Generating avatar (this may take up to 60 seconds)...")
            start_time = time.time()
            
            # Extended timeout for avatar generation
            response = self.session.post(f"{API_BASE}/ratings", json=valid_rating, 
                                       headers=headers, timeout=90)
            
            generation_time = time.time() - start_time
            
            if response.status_code == 200:
                data = response.json()
                if data.get('success') and 'avatar_image' in data:
                    avatar_size = len(data['avatar_image']) if data['avatar_image'] else 0
                    self.log_result('ratings', 'Save Rating with Avatar Generation', True, 
                                  f"Rating saved with avatar ({avatar_size} chars) in {generation_time:.1f}s")
                else:
                    self.log_result('ratings', 'Save Rating with Avatar Generation', False, 
                                  "Missing success flag or avatar_image", data)
            else:
                self.log_result('ratings', 'Save Rating with Avatar Generation', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except requests.exceptions.Timeout:
            self.log_result('ratings', 'Save Rating with Avatar Generation', False, 
                          "Avatar generation timed out (>90 seconds)")
        except Exception as e:
            self.log_result('ratings', 'Save Rating with Avatar Generation', False, f"Exception: {str(e)}")
            
        # Test 4: Retrieve saved rating
        try:
            response = self.session.get(f"{API_BASE}/ratings/{test_date}", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if (data and data.get('success') == 8 and data.get('sociality') == 7 
                    and data.get('mood') == 9 and 'avatar_image' in data):
                    self.log_result('ratings', 'Retrieve Saved Rating', True, 
                                  "Rating retrieved with correct values and avatar")
                else:
                    self.log_result('ratings', 'Retrieve Saved Rating', False, 
                                  "Rating values or avatar missing/incorrect", data)
            else:
                self.log_result('ratings', 'Retrieve Saved Rating', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('ratings', 'Retrieve Saved Rating', False, f"Exception: {str(e)}")
            
        # Test 5: Get latest rating
        try:
            response = self.session.get(f"{API_BASE}/ratings/latest", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if data and 'date' in data and 'avatar_image' in data:
                    self.log_result('ratings', 'Get Latest Rating', True, 
                                  f"Latest rating retrieved for date: {data.get('date')}")
                else:
                    self.log_result('ratings', 'Get Latest Rating', False, 
                                  "Missing date or avatar_image in latest rating", data)
            else:
                self.log_result('ratings', 'Get Latest Rating', False, 
                              f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            self.log_result('ratings', 'Get Latest Rating', False, f"Exception: {str(e)}")
    
    def run_all_tests(self):
        """Run all backend tests"""
        print(f"🚀 Starting Backend API Tests for: {API_BASE}")
        print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        start_time = time.time()
        
        # Run all test suites
        self.test_authentication()
        self.test_todos()
        self.test_diary()
        self.test_ratings()
        
        total_time = time.time() - start_time
        
        # Print summary
        print(f"\n{'='*60}")
        print("🏁 BACKEND API TEST SUMMARY")
        print(f"{'='*60}")
        print(f"⏱️  Total test time: {total_time:.1f} seconds")
        print(f"🌐 API Base URL: {API_BASE}")
        
        total_passed = 0
        total_failed = 0
        
        for category, results in self.test_results.items():
            passed = results['passed']
            failed = results['failed']
            total_passed += passed
            total_failed += failed
            
            status_icon = "✅" if failed == 0 else "❌"
            print(f"\n{status_icon} {category.upper()}: {passed} passed, {failed} failed")
            
            # Show failed tests
            for detail in results['details']:
                if "❌ FAIL" in detail['status']:
                    print(f"   ❌ {detail['test']}: {detail['message']}")
        
        print(f"\n🎯 OVERALL: {total_passed} passed, {total_failed} failed")
        
        if total_failed == 0:
            print("🎉 ALL TESTS PASSED! Backend API is working correctly.")
        else:
            print(f"⚠️  {total_failed} tests failed. Please check the issues above.")
            
        return total_failed == 0

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    exit(0 if success else 1)