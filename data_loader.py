"""
data_loader.py
Handles loading and converting employee data from various sources
WITHOUT embedded company data
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class EmployeeDataLoader:
    """Handles loading employee data from JSON files and converting AD format"""

    def __init__(self, log_callback=None):
        """
        Initialize data loader

        Args:
            log_callback: Function to call for logging steps
        """
        self.log_callback = log_callback or self._default_log

    def _default_log(self, step: str, details: Any, status: str = "INFO"):
        """Default logging if no callback provided"""
        logger.info(f"[{step}] {details}")

    def load_employees(self, json_file_path: str = 'employees.json') -> List[Dict[str, Any]]:
        """
        Load employee data from JSON file

        Args:
            json_file_path: Path to the employees.json file

        Returns:
            List of employee dictionaries in our standard format
        """
        try:
            with open(json_file_path, 'r', encoding='utf-8') as f:
                ad_data = json.load(f)

            self.log_callback("JSON_FILE_LOADED", f"Successfully loaded {json_file_path}")

            # Convert AD data to our format
            employees = self._convert_ad_to_employee_format(ad_data)

            self.log_callback("EMPLOYEE_DATA_LOADED", f"Loaded {len(employees)} employees total")
            return employees

        except FileNotFoundError:
            self.log_callback("JSON_FILE_NOT_FOUND", f"{json_file_path} not found", "ERROR")
            raise FileNotFoundError(f"Employee data file {json_file_path} not found. Please provide a valid JSON file.")
        except json.JSONDecodeError as e:
            self.log_callback("JSON_PARSE_ERROR", f"Invalid JSON in {json_file_path}: {str(e)}", "ERROR")
            raise ValueError(f"Invalid JSON format in {json_file_path}: {str(e)}")
        except Exception as e:
            self.log_callback("EMPLOYEE_LOAD_ERROR", f"Error loading employee data: {str(e)}", "ERROR")
            raise

    def _fix_turkish_encoding(self, text: str) -> str:
        """Fix Turkish character encoding issues from AD export"""
        if not text:
            return ""

        # Common encoding fixes for Turkish characters
        fixes = {
            'Ã–': 'Ö', 'Ã¶': 'ö',  # Ö, ö
            'Ä±': 'ı', 'Ä°': 'İ',  # ı, İ
            'Ã¼': 'ü', 'Ãœ': 'Ü',  # ü, Ü
            'Ã§': 'ç', 'Ã‡': 'Ç',  # ç, Ç
            'Åž': 'ş', 'Å': 'Ş',  # ş, Ş
            'ÄŸ': 'ğ', 'Äž': 'Ğ',  # ğ, Ğ
            'YÄ±ldÄ±z': 'Yıldız'  # Specific fix for Yıldız
        }

        for wrong, correct in fixes.items():
            text = text.replace(wrong, correct)

        return text

    def _convert_ad_to_employee_format(self, ad_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Convert Active Directory JSON format to our employee format"""
        self.log_callback("AD_CONVERSION_START", f"Converting {len(ad_data.get('users', []))} AD users")

        employees = []
        users = ad_data.get('users', [])

        # Build manager lookup first
        manager_lookup = {}
        for user in users:
            sam_account = user.get('sAMAccountName', '')
            if sam_account:
                manager_lookup[sam_account] = {
                    'name': self._fix_turkish_encoding(user.get('displayName', user.get('name', ''))),
                    'email': user.get('mail', '')
                }

        self.log_callback("MANAGER_LOOKUP_BUILT", f"Built manager lookup for {len(manager_lookup)} users")

        for i, user in enumerate(users):
            self.log_callback(f"CONVERTING_USER_{i + 1}", f"Converting user: {user.get('sAMAccountName', 'unknown')}")

            # Fix name encoding
            display_name = self._fix_turkish_encoding(user.get('displayName', user.get('name', 'Unknown')))
            given_name = self._fix_turkish_encoding(user.get('givenName', ''))
            surname = self._fix_turkish_encoding(user.get('sn', ''))

            # Build full name properly
            if not display_name or 'Ã' in display_name or len(display_name.split()) < 2:
                full_name = f"{given_name} {surname}".strip()
            else:
                full_name = display_name

            # Find manager info
            manager_email = None
            manager_name = None
            manager_sam = user.get('manager_sAMAccountName')

            if manager_sam and manager_sam in manager_lookup:
                manager_info = manager_lookup[manager_sam]
                manager_email = manager_info['email']
                manager_name = manager_info['name']

                self.log_callback(f"USER_{i + 1}_MANAGER_FOUND", f"Manager: {manager_name}")

            # Extract additional info
            other_attrs = user.get('otherAttributes', {})

            employee = {
                'name': full_name,
                'email': user.get('mail', user.get('userPrincipalName', '')),
                'role': user.get('title', 'Unknown Role'),
                'department': user.get('department', 'Unknown'),
                'manager': manager_email,
                'manager_name': manager_name,
                'username': user.get('sAMAccountName', ''),
                'employee_id': other_attrs.get('employeeID', ''),
                'phone': other_attrs.get('telephoneNumber', ''),
                'mobile': other_attrs.get('mobile', ''),
                'employee_type': other_attrs.get('employeeType', 'FullTime'),
                'enabled': user.get('enabled', True),
                'groups': user.get('memberOf', []),
                'hire_date': user.get('whenCreated', ''),
                'last_login': user.get('lastLogonTimestamp', ''),
                'location': user.get('location', 'Unknown'),  # No default location
                'team': user.get('department', 'Unknown')  # Use department as team
            }

            employees.append(employee)

            self.log_callback(f"USER_{i + 1}_CONVERTED", {
                'name': employee['name'],
                'email': employee['email'],
                'department': employee['department'],
                'role': employee['role'],
                'manager': employee['manager_name'] or 'None'
            })

        # Log department summary
        departments = {}
        for emp in employees:
            dept = emp['department']
            if dept not in departments:
                departments[dept] = []
            departments[dept].append(emp['name'])

        self.log_callback("DEPARTMENT_SUMMARY", {
            dept: len(members) for dept, members in departments.items()
        })

        self.log_callback("AD_CONVERSION_COMPLETE", f"Successfully converted {len(employees)} employees")
        return employees

    def get_department_info(self, employees: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Get department information from employee data"""
        departments = {}

        for emp in employees:
            dept = emp['department']
            if dept not in departments:
                departments[dept] = {
                    'name': dept,
                    'members': [],
                    'managers': []
                }

            departments[dept]['members'].append(emp)

            # Check if this person is a manager (has direct reports)
            for other_emp in employees:
                if other_emp.get('manager') == emp['email']:
                    if emp not in departments[dept]['managers']:
                        departments[dept]['managers'].append(emp)
                    break

        return departments

    def validate_employee_data(self, employees: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Validate loaded employee data and return validation report"""
        validation_report = {
            'total_employees': len(employees),
            'valid_employees': 0,
            'issues': [],
            'departments': set(),
            'managers_found': 0,
            'orphaned_employees': []
        }

        email_set = set()
        manager_emails = set()

        for emp in employees:
            # Check for required fields
            if not emp.get('name') or not emp.get('email'):
                validation_report['issues'].append(f"Missing name or email for employee: {emp}")
                continue

            # Check for duplicate emails
            if emp['email'] in email_set:
                validation_report['issues'].append(f"Duplicate email: {emp['email']}")
            email_set.add(emp['email'])

            # Track departments
            if emp.get('department'):
                validation_report['departments'].add(emp['department'])

            # Track managers
            if emp.get('manager'):
                manager_emails.add(emp['manager'])

            validation_report['valid_employees'] += 1

        # Check for orphaned employees (manager not found)
        for emp in employees:
            if emp.get('manager') and emp['manager'] not in email_set:
                validation_report['orphaned_employees'].append({
                    'employee': emp['name'],
                    'missing_manager': emp['manager']
                })

        validation_report['managers_found'] = len(manager_emails)
        validation_report['departments'] = list(validation_report['departments'])

        return validation_report