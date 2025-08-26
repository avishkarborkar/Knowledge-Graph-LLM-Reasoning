"""
Create Sample SQLite Database

Creates a sample database for testing the SQL extractor.
"""

import sqlite3
import os
from datetime import datetime


def create_sample_database():
    """Create a sample SQLite database with some test data."""
    
    # Create data directory if it doesn't exist
    os.makedirs('data/sample_data', exist_ok=True)
    
    db_path = 'data/sample_data/sample.db'
    
    # Connect to database (this will create it if it doesn't exist)
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create employees table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            salary REAL NOT NULL,
            hire_date DATE NOT NULL,
            location TEXT NOT NULL
        )
    ''')
    
    # Create projects table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            start_date DATE NOT NULL,
            end_date DATE,
            budget REAL,
            status TEXT DEFAULT 'active'
        )
    ''')
    
    # Create employee_projects table (many-to-many relationship)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS employee_projects (
            employee_id INTEGER,
            project_id INTEGER,
            role TEXT NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE,
            FOREIGN KEY (employee_id) REFERENCES employees (id),
            FOREIGN KEY (project_id) REFERENCES projects (id),
            PRIMARY KEY (employee_id, project_id)
        )
    ''')
    
    # Insert sample employee data
    employees_data = [
        (1, 'John Smith', 'Engineering', 75000, '2020-01-15', 'New York'),
        (2, 'Sarah Johnson', 'Marketing', 65000, '2019-03-22', 'Los Angeles'),
        (3, 'Michael Brown', 'Sales', 70000, '2021-06-10', 'Chicago'),
        (4, 'Emily Davis', 'Engineering', 80000, '2018-11-05', 'San Francisco'),
        (5, 'David Wilson', 'Marketing', 60000, '2022-02-14', 'Boston'),
        (6, 'Lisa Anderson', 'Sales', 72000, '2020-09-18', 'Seattle'),
        (7, 'Robert Taylor', 'Engineering', 85000, '2017-12-03', 'Austin'),
        (8, 'Jennifer Martinez', 'Marketing', 68000, '2021-04-25', 'Denver'),
        (9, 'Christopher Lee', 'Sales', 75000, '2019-08-12', 'Miami'),
        (10, 'Amanda Garcia', 'Engineering', 90000, '2016-05-30', 'Portland')
    ]
    
    cursor.executemany('''
        INSERT OR REPLACE INTO employees (id, name, department, salary, hire_date, location)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', employees_data)
    
    # Insert sample project data
    projects_data = [
        (1, 'Website Redesign', 'Redesign company website with modern UI/UX', '2023-01-15', '2023-06-30', 50000, 'completed'),
        (2, 'Mobile App Development', 'Develop iOS and Android mobile applications', '2023-03-01', '2023-12-31', 150000, 'active'),
        (3, 'Marketing Campaign Q1', 'Q1 marketing campaign for new product launch', '2023-01-01', '2023-03-31', 25000, 'completed'),
        (4, 'Sales Training Program', 'Comprehensive sales training for new hires', '2023-02-01', '2023-05-31', 15000, 'active'),
        (5, 'Data Migration', 'Migrate legacy data to new system', '2023-04-01', '2023-08-31', 75000, 'active')
    ]
    
    cursor.executemany('''
        INSERT OR REPLACE INTO projects (id, name, description, start_date, end_date, budget, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', projects_data)
    
    # Insert sample employee-project assignments
    assignments_data = [
        (1, 1, 'Lead Developer', '2023-01-15', '2023-06-30'),
        (4, 1, 'UI/UX Designer', '2023-01-15', '2023-06-30'),
        (7, 1, 'Backend Developer', '2023-01-15', '2023-06-30'),
        (1, 2, 'Mobile Developer', '2023-03-01', '2023-12-31'),
        (4, 2, 'UI/UX Designer', '2023-03-01', '2023-12-31'),
        (10, 2, 'Senior Developer', '2023-03-01', '2023-12-31'),
        (2, 3, 'Campaign Manager', '2023-01-01', '2023-03-31'),
        (5, 3, 'Content Creator', '2023-01-01', '2023-03-31'),
        (8, 3, 'Social Media Specialist', '2023-01-01', '2023-03-31'),
        (3, 4, 'Sales Trainer', '2023-02-01', '2023-05-31'),
        (6, 4, 'Sales Representative', '2023-02-01', '2023-05-31'),
        (9, 4, 'Sales Representative', '2023-02-01', '2023-05-31'),
        (7, 5, 'Data Engineer', '2023-04-01', '2023-08-31'),
        (10, 5, 'Senior Data Engineer', '2023-04-01', '2023-08-31')
    ]
    
    cursor.executemany('''
        INSERT OR REPLACE INTO employee_projects (employee_id, project_id, role, start_date, end_date)
        VALUES (?, ?, ?, ?, ?)
    ''', assignments_data)
    
    # Create a view for employee summary
    cursor.execute('''
        CREATE VIEW IF NOT EXISTS employee_summary AS
        SELECT 
            e.id,
            e.name,
            e.department,
            e.salary,
            e.hire_date,
            e.location,
            COUNT(ep.project_id) as project_count,
            AVG(p.budget) as avg_project_budget
        FROM employees e
        LEFT JOIN employee_projects ep ON e.id = ep.employee_id
        LEFT JOIN projects p ON ep.project_id = p.id
        GROUP BY e.id, e.name, e.department, e.salary, e.hire_date, e.location
    ''')
    
    # Commit changes and close connection
    conn.commit()
    conn.close()
    
    print(f"✅ Sample database created: {db_path}")
    print("📊 Database contains:")
    print("   - employees table (10 records)")
    print("   - projects table (5 records)")
    print("   - employee_projects table (14 records)")
    print("   - employee_summary view")


if __name__ == '__main__':
    create_sample_database()
