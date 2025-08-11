#!/usr/bin/env python3
"""
Active Directory Web Manager - Backend API Testing
Tests all API endpoints for the AD management system
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any

class ADManagerAPITester:
    def __init__(self, base_url="https://be692bcb-866c-436b-a61f-97d0103b8e2a.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.server_id = None
        self.job_id = None
        self.restore_job_id = None

    def run_test(self, name: str, method: str, endpoint: str, expected_status: int, data: Dict[Any, Any] = None) -> tuple:
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}" if endpoint else self.base_url
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=30)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=30)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=30)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2, default=str)[:200]}...")
                except:
                    print(f"   Response: {response.text[:200]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:200]}...")

            return success, response.json() if response.text and response.status_code < 500 else {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timeout")
            return False, {}
        except requests.exceptions.ConnectionError:
            print(f"❌ Failed - Connection error")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test basic health check endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "",
            200
        )
        if success:
            winrm_available = response.get('winrm_available', False)
            print(f"   WinRM Available: {winrm_available}")
        return success

    def test_get_servers_empty(self):
        """Test getting servers (should be empty initially)"""
        success, response = self.run_test(
            "Get Servers (Empty)",
            "GET",
            "servers",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} servers")
        return success

    def test_create_server(self):
        """Test creating a new server"""
        server_data = {
            "name": "Test-DC-01",
            "hostname": "192.168.1.100",
            "username": "DOMAIN\\administrator",
            "password": "testpassword",
            "port": 5985,
            "use_https": False
        }
        
        success, response = self.run_test(
            "Create Server",
            "POST",
            "servers",
            200,
            data=server_data
        )
        
        if success and 'id' in response:
            self.server_id = response['id']
            print(f"   Created server with ID: {self.server_id}")
            print(f"   Server status: {response.get('status', 'unknown')}")
        
        return success

    def test_get_servers_with_data(self):
        """Test getting servers after creating one"""
        success, response = self.run_test(
            "Get Servers (With Data)",
            "GET",
            "servers",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} servers")
            if len(response) > 0:
                print(f"   First server: {response[0].get('name', 'Unknown')}")
        return success

    def test_server_connection(self):
        """Test server connection (will likely fail but should handle gracefully)"""
        if not self.server_id:
            print("⚠️  Skipping server connection test - no server ID available")
            return True
            
        success, response = self.run_test(
            "Test Server Connection",
            "POST",
            f"servers/{self.server_id}/test",
            200
        )
        
        if success:
            connection_success = response.get('success', False)
            print(f"   Connection successful: {connection_success}")
            if not connection_success:
                print(f"   Expected failure - no real Windows server available")
        
        return success

    def test_get_backup_jobs_empty(self):
        """Test getting backup jobs (should be empty initially)"""
        success, response = self.run_test(
            "Get Backup Jobs (Empty)",
            "GET",
            "backup-jobs",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} backup jobs")
        return success

    def test_create_backup_job(self):
        """Test creating a backup job"""
        if not self.server_id:
            print("⚠️  Skipping backup job creation - no server ID available")
            return True
            
        job_data = {
            "server_id": self.server_id,
            "name": "Test Daily Backup",
            "backup_type": "ad_objects",
            "schedule": "0 2 * * *",
            "destination_path": "C:\\ADBackups"
        }
        
        success, response = self.run_test(
            "Create Backup Job",
            "POST",
            "backup-jobs",
            200,
            data=job_data
        )
        
        if success and 'id' in response:
            self.job_id = response['id']
            print(f"   Created backup job with ID: {self.job_id}")
            print(f"   Job status: {response.get('status', 'unknown')}")
        
        return success

    def test_get_backup_jobs_with_data(self):
        """Test getting backup jobs after creating one"""
        success, response = self.run_test(
            "Get Backup Jobs (With Data)",
            "GET",
            "backup-jobs",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} backup jobs")
            if len(response) > 0:
                print(f"   First job: {response[0].get('name', 'Unknown')}")
        return success

    def test_get_backup_history(self):
        """Test getting backup history"""
        success, response = self.run_test(
            "Get Backup History",
            "GET",
            "backup-history",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} backup history entries")
        return success

    def test_powershell_execution(self):
        """Test PowerShell command execution"""
        if not self.server_id:
            print("⚠️  Skipping PowerShell execution - no server ID available")
            return True
            
        ps_data = {
            "server_id": self.server_id,
            "command": "Get-Date",
            "timeout": 300
        }
        
        success, response = self.run_test(
            "PowerShell Execution",
            "POST",
            "execute",
            200,
            data=ps_data
        )
        
        if success:
            ps_success = response.get('success', False)
            print(f"   PowerShell execution successful: {ps_success}")
            if not ps_success:
                print(f"   Expected failure - no real Windows server available")
        
        return success

    def test_ad_users(self):
        """Test AD users endpoint"""
        if not self.server_id:
            print("⚠️  Skipping AD users test - no server ID available")
            return True
            
        success, response = self.run_test(
            "Get AD Users",
            "GET",
            f"servers/{self.server_id}/ad/users",
            200
        )
        
        if success:
            ad_success = response.get('success', False)
            print(f"   AD users fetch successful: {ad_success}")
            if not ad_success:
                print(f"   Expected failure - no real Windows server available")
        
        return success

    def test_ad_groups(self):
        """Test AD groups endpoint"""
        if not self.server_id:
            print("⚠️  Skipping AD groups test - no server ID available")
            return True
            
        success, response = self.run_test(
            "Get AD Groups",
            "GET",
            f"servers/{self.server_id}/ad/groups",
            200
        )
        
        if success:
            ad_success = response.get('success', False)
            print(f"   AD groups fetch successful: {ad_success}")
            if not ad_success:
                print(f"   Expected failure - no real Windows server available")
        
        return success

    def test_get_restore_jobs_empty(self):
        """Test getting restore jobs (should be empty initially)"""
        success, response = self.run_test(
            "Get Restore Jobs (Empty)",
            "GET",
            "restore-jobs",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} restore jobs")
        return success

    def test_create_restore_job(self):
        """Test creating a restore job"""
        if not self.server_id:
            print("⚠️  Skipping restore job creation - no server ID available")
            return True
            
        restore_data = {
            "server_id": self.server_id,
            "name": "Test Emergency Restore",
            "restore_type": "ad_objects",
            "backup_source": "C:\\ADBackups\\2025-01-11_120000"
        }
        
        success, response = self.run_test(
            "Create Restore Job",
            "POST",
            "restore-jobs",
            200,
            data=restore_data
        )
        
        if success and 'id' in response:
            self.restore_job_id = response['id']
            print(f"   Created restore job with ID: {self.restore_job_id}")
            print(f"   Job status: {response.get('status', 'unknown')}")
        
        return success

    def test_get_restore_jobs_with_data(self):
        """Test getting restore jobs after creating one"""
        success, response = self.run_test(
            "Get Restore Jobs (With Data)",
            "GET",
            "restore-jobs",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} restore jobs")
            if len(response) > 0:
                print(f"   First job: {response[0].get('name', 'Unknown')}")
        return success

    def test_get_restore_history(self):
        """Test getting restore history"""
        success, response = self.run_test(
            "Get Restore History",
            "GET",
            "restore-history",
            200
        )
        if success and isinstance(response, list):
            print(f"   Found {len(response)} restore history entries")
        return success

    def test_get_backup_versions(self):
        """Test getting backup versions for a server"""
        if not self.server_id:
            print("⚠️  Skipping backup versions test - no server ID available")
            return True
            
        success, response = self.run_test(
            "Get Backup Versions",
            "GET",
            f"servers/{self.server_id}/backup-versions",
            200
        )
        
        if success:
            versions_success = response.get('success', False)
            versions = response.get('versions', [])
            print(f"   Backup versions fetch successful: {versions_success}")
            print(f"   Found {len(versions)} backup versions")
        
        return success

    def test_run_backup_job(self):
        """Test running a backup job (will fail but should handle gracefully)"""
        if not self.job_id:
            print("⚠️  Skipping backup job run - no job ID available")
            return True
            
        success, response = self.run_test(
            "Run Backup Job",
            "POST",
            f"backup-jobs/{self.job_id}/run",
            200
        )
        
        if success:
            backup_success = response.get('success', False)
            print(f"   Backup job execution successful: {backup_success}")
            if not backup_success:
                print(f"   Expected failure - no real Windows server available")
        
        return success

    def test_run_restore_job(self):
        """Test running a restore job (will fail but should handle gracefully)"""
        if not self.restore_job_id:
            print("⚠️  Skipping restore job run - no restore job ID available")
            return True
            
        success, response = self.run_test(
            "Run Restore Job",
            "POST",
            f"restore-jobs/{self.restore_job_id}/run",
            200
        )
        
        if success:
            restore_success = response.get('success', False)
            print(f"   Restore job execution successful: {restore_success}")
            if not restore_success:
                print(f"   Expected failure - no real Windows server available")
        
        return success

    def test_delete_server(self):
        """Test deleting a server (cleanup)"""
        if not self.server_id:
            print("⚠️  Skipping server deletion - no server ID available")
            return True
            
        success, response = self.run_test(
            "Delete Server",
            "DELETE",
            f"servers/{self.server_id}",
            200
        )
        
        if success:
            print(f"   Server deleted successfully")
        
        return success

    def run_all_tests(self):
        """Run all API tests in sequence"""
        print("🚀 Starting Active Directory Manager API Tests")
        print(f"📡 Testing against: {self.base_url}")
        print("=" * 60)

        # Core API tests
        tests = [
            self.test_health_check,
            self.test_get_servers_empty,
            self.test_create_server,
            self.test_get_servers_with_data,
            self.test_server_connection,
            self.test_get_backup_jobs_empty,
            self.test_create_backup_job,
            self.test_get_backup_jobs_with_data,
            self.test_get_backup_history,
            self.test_get_restore_jobs_empty,
            self.test_create_restore_job,
            self.test_get_restore_jobs_with_data,
            self.test_get_restore_history,
            self.test_get_backup_versions,
            self.test_run_backup_job,
            self.test_run_restore_job,
            self.test_powershell_execution,
            self.test_ad_users,
            self.test_ad_groups,
            self.test_delete_server
        ]

        for test in tests:
            try:
                test()
            except Exception as e:
                print(f"❌ Test {test.__name__} failed with exception: {str(e)}")
            print("-" * 40)

        # Print final results
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print(f"⚠️  {self.tests_run - self.tests_passed} tests failed")
            return 1

def main():
    """Main test execution"""
    tester = ADManagerAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())