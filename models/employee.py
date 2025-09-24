"""
models/employee.py
Employee data models and directory management
"""

import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class Employee:
    """Employee data model"""

    def __init__(self, data: Dict[str, Any]):
        self.name = data.get('name', '')
        self.email = data.get('email', '')
        self.role = data.get('role', 'Unknown Role')
        self.department = data.get('department', 'Unknown')
        self.manager = data.get('manager')
        self.manager_name = data.get('manager_name')
        self.username = data.get('username', '')
        self.employee_id = data.get('employee_id', '')
        self.phone = data.get('phone', '')
        self.mobile = data.get('mobile', '')
        self.employee_type = data.get('employee_type', 'FullTime')
        self.enabled = data.get('enabled', True)
        self.groups = data.get('groups', [])
        self.hire_date = data.get('hire_date', '')
        self.last_login = data.get('last_login', '')
        self.location = data.get('location', 'Unknown')
        self.team = data.get('team', data.get('department', 'Unknown'))

    def to_dict(self) -> Dict[str, Any]:
        """Convert employee to dictionary"""
        return {
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'department': self.department,
            'manager': self.manager,
            'manager_name': self.manager_name,
            'username': self.username,
            'employee_id': self.employee_id,
            'phone': self.phone,
            'mobile': self.mobile,
            'employee_type': self.employee_type,
            'enabled': self.enabled,
            'groups': self.groups,
            'hire_date': self.hire_date,
            'last_login': self.last_login,
            'location': self.location,
            'team': self.team
        }

    def __repr__(self):
        return f"Employee(name='{self.name}', email='{self.email}', department='{self.department}')"


class EmployeeDirectory:
    """Manages employee directory and provides lookup functionality"""

    def __init__(self, employees_data: List[Dict[str, Any]] = None, log_callback=None):
        """
        Initialize employee directory

        Args:
            employees_data: List of employee dictionaries
            log_callback: Function to call for logging steps
        """
        self.employees = []
        self.lookup_tables = {
            'by_email': {},
            'by_username': {},
            'by_first_name': {}
        }
        self.log_callback = log_callback or self._default_log

        if employees_data:
            self.load_employees(employees_data)

    def _default_log(self, step: str, details: Any, status: str = "INFO"):
        """Default logging if no callback provided"""
        logger.info(f"[{step}] {details}")

    def load_employees(self, employees_data: List[Dict[str, Any]]):
        """Load employees from data list"""
        self.log_callback("DIRECTORY_LOADING", f"Loading {len(employees_data)} employees into directory")

        self.employees = [Employee(emp_data) for emp_data in employees_data]
        self._build_lookup_tables()

        self.log_callback("DIRECTORY_LOADED", f"Successfully loaded {len(self.employees)} employees")

    def _build_lookup_tables(self):
        """Build lookup tables for fast employee resolution"""
        self.log_callback("BUILDING_LOOKUP_TABLES", "Building employee lookup tables")

        self.lookup_tables = {
            'by_email': {},
            'by_username': {},
            'by_first_name': {}
        }

        for emp in self.employees:
            # Email lookup
            if emp.email:
                self.lookup_tables['by_email'][emp.email.lower()] = emp

            # Username lookup
            if emp.username:
                self.lookup_tables['by_username'][emp.username.lower()] = emp

            # First name lookup (can have multiple matches)
            if emp.name:
                first_name = emp.name.split()[0].lower()
                if first_name not in self.lookup_tables['by_first_name']:
                    self.lookup_tables['by_first_name'][first_name] = []
                self.lookup_tables['by_first_name'][first_name].append(emp)

        self.log_callback("LOOKUP_TABLES_BUILT", {
            "email_entries": len(self.lookup_tables['by_email']),
            "username_entries": len(self.lookup_tables['by_username']),
            "first_name_entries": len(self.lookup_tables['by_first_name'])
        })

    def find_by_email(self, email: str) -> Optional[Employee]:
        """Find employee by email"""
        return self.lookup_tables['by_email'].get(email.lower())

    def find_by_username(self, username: str) -> Optional[Employee]:
        """Find employee by username"""
        return self.lookup_tables['by_username'].get(username.lower())

    def find_by_first_name(self, first_name: str) -> List[Employee]:
        """Find employees by first name (can return multiple matches)"""
        return self.lookup_tables['by_first_name'].get(first_name.lower(), [])

    def resolve_mention(self, mention: str, context_employee: Optional[Employee] = None) -> Optional[Employee]:
        """
        Resolve a mention string to an employee using multiple strategies

        Args:
            mention: The mention string to resolve
            context_employee: Optional context employee for disambiguation

        Returns:
            Resolved employee or None if not found
        """
        mention_lower = mention.lower()

        self.log_callback("MENTION_RESOLUTION_START", f"Resolving: '{mention}'")

        # Try email lookup first
        if '@' in mention:
            self.log_callback("TRYING_EMAIL_LOOKUP", f"Looking for email: {mention_lower}")
            employee = self.find_by_email(mention_lower)
            if employee:
                self.log_callback("EMAIL_LOOKUP_SUCCESS", f"Found by email: {employee.name}")
                return employee

        # Try username lookup
        self.log_callback("TRYING_USERNAME_LOOKUP", f"Looking for username: {mention_lower}")
        employee = self.find_by_username(mention_lower)
        if employee:
            self.log_callback("USERNAME_LOOKUP_SUCCESS", f"Found by username: {employee.name}")
            return employee

        # Try first name lookup with disambiguation
        self.log_callback("TRYING_FIRST_NAME_LOOKUP", f"Looking for first name: {mention_lower}")
        potential_employees = self.find_by_first_name(mention_lower)

        if potential_employees:
            self.log_callback("FIRST_NAME_CANDIDATES_FOUND", {
                "candidates": [emp.name for emp in potential_employees],
                "count": len(potential_employees)
            })

            if len(potential_employees) == 1:
                self.log_callback("FIRST_NAME_UNIQUE_MATCH", f"Single match found: {potential_employees[0].name}")
                return potential_employees[0]
            else:
                # Multiple matches - use context for disambiguation
                resolved = self._disambiguate_employees(potential_employees, context_employee)
                if resolved:
                    self.log_callback("DISAMBIGUATION_SUCCESS", f"Resolved to: {resolved.name}")
                    return resolved

        self.log_callback("MENTION_RESOLUTION_FAILED", f"Could not resolve mention: {mention}", "WARNING")
        return None

    def _disambiguate_employees(self, candidates: List[Employee], context_employee: Optional[Employee]) -> Optional[
        Employee]:
        """
        Disambiguate between multiple employee matches using context

        Args:
            candidates: List of potential employee matches
            context_employee: Employee providing context (usually message sender)

        Returns:
            Best match employee or None
        """
        if not candidates:
            return None

        if len(candidates) == 1:
            return candidates[0]

        # If no context, return first match
        if not context_employee:
            self.log_callback("NO_CONTEXT_FALLBACK", f"No context available, using first match: {candidates[0].name}")
            return candidates[0]

        self.log_callback("DISAMBIGUATION_START",
                          f"Using context from {context_employee.name} ({context_employee.department})")

        # Prefer same department
        same_dept = [emp for emp in candidates if emp.department == context_employee.department]
        if same_dept:
            self.log_callback("SAME_DEPARTMENT_MATCH", f"Found same department match: {same_dept[0].name}")
            return same_dept[0]

        # Prefer same manager
        same_manager = [emp for emp in candidates if emp.manager == context_employee.manager and emp.manager]
        if same_manager:
            self.log_callback("SAME_MANAGER_MATCH", f"Found same manager match: {same_manager[0].name}")
            return same_manager[0]

        # Fallback to first match
        self.log_callback("DISAMBIGUATION_FALLBACK", f"Using first match as fallback: {candidates[0].name}")
        return candidates[0]

    def get_all_employees(self) -> List[Employee]:
        """Get all employees"""
        return self.employees.copy()

    def get_department_employees(self, department: str) -> List[Employee]:
        """Get employees from specific department"""
        return [emp for emp in self.employees if emp.department.lower() == department.lower()]

    def get_team_hierarchy(self, employee: Employee) -> Dict[str, Any]:
        """Get team hierarchy information for an employee"""
        hierarchy = {
            'employee': employee,
            'manager': None,
            'direct_reports': [],
            'department_colleagues': []
        }

        # Find manager
        if employee.manager:
            hierarchy['manager'] = self.find_by_email(employee.manager)

        # Find direct reports
        hierarchy['direct_reports'] = [
            emp for emp in self.employees
            if emp.manager == employee.email
        ]

        # Find department colleagues
        hierarchy['department_colleagues'] = [
            emp for emp in self.employees
            if emp.department == employee.department and emp.email != employee.email
        ]

        return hierarchy

    def get_directory_stats(self) -> Dict[str, Any]:
        """Get directory statistics"""
        departments = {}
        roles = {}
        managers = set()

        for emp in self.employees:
            # Department stats
            if emp.department not in departments:
                departments[emp.department] = 0
            departments[emp.department] += 1

            # Role stats
            if emp.role not in roles:
                roles[emp.role] = 0
            roles[emp.role] += 1

            # Track managers
            if emp.manager:
                managers.add(emp.manager)

        return {
            'total_employees': len(self.employees),
            'departments': departments,
            'roles': roles,
            'total_managers': len(managers),
            'enabled_employees': len([emp for emp in self.employees if emp.enabled])
        }