# HealFindeed — Healthcare Investment Full Stack & DBMS Project

## Setup & Execution Steps
1. **Create MySQL Database & Schema:**
   - Open **MySQL Workbench** and execute `database/mysql_schema.sql`.
   - This creates `healfindeed_db`, all 7 normalized tables with `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, `NOT NULL`, `DEFAULT`, and `CHECK` constraints, plus sample data.
2. **Configure Environment:**
   - Copy `.env.example` to `.env` and set your MySQL `DB_USER` and `DB_PASSWORD`.
   - Install dependencies:
     ```bash
     pip install -r requirements.txt
     ```
3. **Sync Django System Tables (`auth`, `sessions`, `admin`) & Set Demo Passwords:**
   - Note: All 7 application models use `managed = False` so Django maps directly to your MySQL tables.
   - Run:
     ```bash
     python manage.py migrate
     python manage.py reset_demo_passwords
     python manage.py runserver
     ```
4. **Demo Login Credentials (`Pass@123`):**
   - **Admin:** `admin@healfindeed.com`
   - **Intermediary (Agent):** `agent@healfindeed.com`
   - **Customer:** `customer@healfindeed.com`
