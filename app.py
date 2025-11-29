from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from db_config import get_db_connection
from flask import Flask, render_template_string  # Add render_template_string
from werkzeug.security import check_password_hash
from datetime import datetime




app = Flask(__name__)
app.secret_key = 'mysecretkey123'


# HOME (Landing Page)
@app.route('/')
def home():
    return render_template('index.html')



@app.route('/contact')
def contact():
    return render_template('contact.html')   # or return "Contact Page"

@app.route('/features')
def features():
    return render_template('feature.html')  # or return "Features Page"
# ----------------- SIGNUP (Employee only) -----------------
# @app.route("/signup", methods=["GET", "POST"])
# def signup():
#     if request.method == "POST":
#         name = request.form["name"]
#         username = request.form["username"]
#         password = request.form["password"]

#         conn = get_db_connection()
#         cursor = conn.cursor()

#         cursor.execute("INSERT INTO employee_users (name, username, password) VALUES (%s, %s, %s)",
#                        (name, username, password))
#         conn.commit()

#         cursor.close()
#         conn.close()

#         return redirect(url_for("login"))

#     return render_template("signup.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        username = request.form["username"]
        password = request.form["password"]
        employee_id = request.form["employee_id"]  # new field

        conn = get_db_connection()
        cursor = conn.cursor()

        # Check if employee_id exists in Employees table
        cursor.execute("SELECT EmployeeID FROM employees WHERE EmployeeID=%s", (employee_id,))
        emp = cursor.fetchone()

        if not emp:
            cursor.close()
            conn.close()
            return "Invalid Employee ID. Please contact HR."

        # Insert into employee_users (link with employee_id)
        cursor.execute(
            "INSERT INTO employee_users (name, username, password, employee_id) VALUES (%s, %s, %s, %s)",
            (name, username, password, employee_id)
        )
        conn.commit()

        cursor.close()
        conn.close()

        return redirect(url_for("login"))

    return render_template("signup.html")


# ----------------- LOGIN (Admin + Employee both) -----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # First check in Admins
        cursor.execute("SELECT * FROM admins WHERE username=%s AND password=%s", (username, password))
        admin = cursor.fetchone()

        if admin:
            session["user"] = admin["username"]
            session["role"] = "admin"
            cursor.close()
            conn.close()
            return redirect(url_for("admin_dashboard"))

        # If not admin, check employee_users
        cursor.execute("SELECT * FROM employee_users WHERE username=%s AND password=%s", (username, password))
        employee = cursor.fetchone()

        cursor.close()
        conn.close()

        if employee:
            session["user"] = employee["username"]
            session["role"] = "employee"
            session["employee_id"] = employee["employee_id"]  # <--- LINKED EmployeeID
            # ✅ pass employee object to template
            return render_template("employee_dashboard.html", employee=employee)
        else:
            return "Invalid username or password!"

    return render_template("login.html")

# # ----------------- DASHBOARDS -----------------
@app.route("/admin_dashboard")
def admin_dashboard():
    if "user" in session and session.get("role") == "admin":

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        # Total Employees
        cursor.execute("SELECT COUNT(*) AS total_employees FROM Employees")
        total_employees = cursor.fetchone()['total_employees']

        # Present Today
        cursor.execute("SELECT COUNT(*) AS present_today FROM Attendance WHERE Date = CURDATE() AND Status='Present'")
        present_today = cursor.fetchone()['present_today']

        # Pending Payroll (since no status column exists → set 0)
        pending_payroll = 0

        # New Messages (you do NOT have chats table, so I removed it)
        new_messages = 0

        conn.close()

        return render_template(
            "dashboard.html",
            total_employees=total_employees,
            present_today=present_today,
            pending_payroll=pending_payroll,
            alerts=2,
            new_messages_count=new_messages
        )

    return redirect(url_for("login"))



@app.route("/employee_dashboard")
def employee_dashboard():
    if "user" in session and session.get("role") == "employee":
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM employee_users WHERE username=%s", (session["user"],))
        employee = cursor.fetchone()
        cursor.close()
        conn.close()
        
        # Pass employee object to the template
        return render_template("employee_dashboard.html", employee=employee)
    
    return redirect(url_for("login"))




@app.route('/employees')
def employees():
    if 'user' not in session:
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Employees")
    employees = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('employees.html', employees=employees)

# @app.route('/add_employee', methods=['GET', 'POST'])
# def add_employee():
#     if 'user' not in session:
#         return redirect(url_for('login'))

#     if request.method == 'POST':
#         name = request.form['name']
#         contact = request.form['contact']
#         jobtitle = request.form['jobtitle']
#         department = request.form['department']
#         joindate = request.form['joindate']

#         conn = get_db_connection()
#         cursor = conn.cursor()
#         cursor.execute(
#             "INSERT INTO Employees (Name, Contact, JobTitle, Department, JoinDate) VALUES (%s, %s, %s, %s, %s)",
#             (name, contact, jobtitle, department, joindate)
#         )
#         conn.commit()
#         cursor.close()
#         conn.close()

#         flash('Employee added successfully!', 'success')
#         return redirect(url_for('employees'))

#     return render_template('add_employee.html')



@app.route('/logout')
def logout():
    session.pop('user', None)
    return render_template('index.html')

@app.route('/')
def index():
    return render_template('index.html')

    
@app.route('/edit_employee/<int:id>', methods=['GET', 'POST'])
def edit_employee(id):
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['name']
        contact = request.form['contact']
        jobtitle = request.form['jobtitle']
        department = request.form['department']
        joindate = request.form['joindate']

        cursor.execute("""
            UPDATE Employees SET Name=%s, Contact=%s, JobTitle=%s, Department=%s, JoinDate=%s
            WHERE EmployeeID=%s
        """, (name, contact, jobtitle, department, joindate, id))
        conn.commit()
        cursor.close()
        conn.close()

        flash('Employee updated successfully!', 'success')
        return redirect(url_for('employees'))

    cursor.execute("SELECT * FROM Employees WHERE EmployeeID=%s", (id,))
    employee = cursor.fetchone()
    cursor.close()
    conn.close()

    return render_template('edit_employee.html', employee=employee)


@app.route('/delete_employee/<int:id>', methods=['POST'])
def delete_employee(id):
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Employees WHERE EmployeeID=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()

    flash('Employee deleted successfully!', 'success')
    return redirect(url_for('employees'))

@app.route('/payrolls')
def payrolls():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.PayrollID, e.Name, p.BasicSalary, p.Allowances, p.Deductions, p.NetSalary, p.PayDate
        FROM Payroll p
        JOIN Employees e ON p.EmployeeID = e.EmployeeID
    """)
    payrolls = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('payrolls.html', payrolls=payrolls)






@app.route('/attendance')
def attendance():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT a.AttendanceID, e.Name, a.Date, a.Status
        FROM Attendance a
        JOIN Employees e ON a.EmployeeID = e.EmployeeID
        ORDER BY a.Date DESC
    """)
    records = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('attendance.html', records=records)






@app.route('/reports/overall')
def overall_report():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT e.EmployeeID, e.Name, e.Department,
               IFNULL(SUM(p.BasicSalary + p.Allowances - p.Deductions), 0) AS TotalSalary,
               SUM(CASE WHEN a.Status = 'Present' THEN 1 ELSE 0 END) AS DaysPresent,
               SUM(CASE WHEN a.Status = 'Absent' THEN 1 ELSE 0 END) AS DaysAbsent
        FROM Employees e
        LEFT JOIN Payroll p ON e.EmployeeID = p.EmployeeID
        LEFT JOIN Attendance a ON e.EmployeeID = a.EmployeeID
        GROUP BY e.EmployeeID, e.Name, e.Department;
    """)
    data = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('overall_report.html', data=data)




@app.route("/employee/profile")
def view_profile():
    if "employee_id" not in session:
        return redirect(url_for("login"))

    employee_id = session["employee_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM employees WHERE EmployeeID=%s", (employee_id,))
    employee = cursor.fetchone()
    cursor.close()
    conn.close()

    if employee:
        return render_template("employee_profile.html", employee=employee)
    else:
        return render_template("employee_profile.html", message="Profile not added by HR yet.")





# @app.route("/employee/attendance")
# def view_attendance():
#     return "Employee Attendance Page"


@app.route("/employee/attendance")
def view_attendance():
    if "employee_id" not in session:
        return redirect(url_for("login"))

    employee_id = session["employee_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch only the logged-in employee's attendance
    cursor.execute("""
        SELECT Date, Status
        FROM Attendance
        WHERE EmployeeID = %s
        ORDER BY Date DESC
    """, (employee_id,))
    attendance_records = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("employee_attendance.html", attendance_records=attendance_records)


# @app.route("/employee/salary")
# def view_salary():
#     return "Employee Salary Page"


@app.route("/employee/salary")
def view_salary():
    if "employee_id" not in session:
        return redirect(url_for("login"))

    employee_id = session["employee_id"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch payroll records for this employee
    cursor.execute("""
        SELECT * FROM Payroll
        WHERE EmployeeID = %s
        ORDER BY PayDate DESC
    """, (employee_id,))
    payrolls = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("employee_salary.html", payrolls=payrolls)




# new routes

@app.route("/send_message", methods=["POST"])
def send_message():
    if "user" not in session:
        return redirect(url_for("login"))

    sender = session["user"]
    role = session["role"]
    message = request.form["message"]

    conn = get_db_connection()
    cursor = conn.cursor()

    if role == "employee":
        receiver = "admin"
    else:
        receiver = request.form["receiver"]  # Admin selects which employee

    cursor.execute("INSERT INTO messages (sender, receiver, message) VALUES (%s, %s, %s)",
                   (sender, receiver, message))
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for("chat"))

@app.route("/chat")
def chat():
    if "user" not in session:
        return redirect(url_for("login"))

    username = session["user"]
    role = session["role"]

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    if role == "employee":
        cursor.execute("""SELECT * FROM messages 
                          WHERE (sender=%s AND receiver='admin') 
                             OR (sender='admin' AND receiver=%s) 
                          ORDER BY timestamp""", (username, username))
        chats = cursor.fetchall()
        conn.close()
        return render_template("employee_chat.html", chats=chats)

    elif role == "admin":
        # Show all employee names who have chatted
        cursor.execute("SELECT DISTINCT sender FROM messages WHERE sender!='admin'")
        employees = cursor.fetchall()
        conn.close()
        return render_template("admin_chat_list.html", employees=employees)
    

@app.route("/chat/<employee>")
def chat_with_employee(employee):
    if "user" not in session or session["role"] != "admin":
        return redirect(url_for("login"))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""SELECT * FROM messages 
                      WHERE (sender=%s AND receiver='admin') 
                         OR (sender='admin' AND receiver=%s) 
                      ORDER BY timestamp""", (employee, employee))
    chats = cursor.fetchall()
    conn.close()
    return render_template("admin_chat.html", chats=chats, employee=employee)
        



@app.route('/add_employee', methods=['GET', 'POST'])
def add_employee():
    if 'user' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form['name']
        contact = request.form['contact']
        jobtitle = request.form['jobtitle']
        department = request.form['department']
        joindate = request.form['joindate']

        conn = get_db_connection()
        cursor = conn.cursor()

        # Insert employee record
        cursor.execute(
            "INSERT INTO Employees (Name, Contact, JobTitle, Department, JoinDate) VALUES (%s, %s, %s, %s, %s)",
            (name, contact, jobtitle, department, joindate)
        )
        conn.commit()

        # Get the auto-generated EmployeeID
        employee_id = cursor.lastrowid

        cursor.close()
        conn.close()

        flash(f'Employee added successfully! Employee ID = {employee_id}', 'success')
        return redirect(url_for('employees'))

    return render_template('add_employee.html')


@app.route('/add_payroll', methods=['GET', 'POST'])
def add_payroll():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Fetch employees for dropdown
    cursor.execute("SELECT EmployeeID, Name FROM Employees")
    employees = cursor.fetchall()

    if request.method == 'POST':
        employee_id = request.form['employee_id']
        basic_salary = float(request.form['basic_salary'])
        allowances = float(request.form['allowances'])
        deductions = float(request.form['deductions'])
        net_salary = basic_salary + allowances - deductions
        pay_date = request.form['pay_date']

        cursor.execute("""
            INSERT INTO Payroll (EmployeeID, BasicSalary, Allowances, Deductions, NetSalary, PayDate)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (employee_id, basic_salary, allowances, deductions, net_salary, pay_date))
        conn.commit()

        cursor.close()
        conn.close()

        flash('Payroll record added successfully!', 'success')
        return redirect(url_for('payrolls'))

    cursor.close()
    conn.close()
    return render_template('add_payroll.html', employees=employees)



@app.route('/mark_attendance', methods=['GET', 'POST'])
def mark_attendance():
    if 'user' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT EmployeeID, Name FROM Employees")
    employees = cursor.fetchall()

    if request.method == 'POST':
        date = request.form['date']
        attendance_data = request.form.getlist('status[]')
        employee_ids = request.form.getlist('employee_id[]')

        # First delete existing attendance for that date to avoid duplicates
        cursor.execute("DELETE FROM Attendance WHERE Date = %s", (date,))

        # Insert attendance records
        for emp_id, status in zip(employee_ids, attendance_data):
            cursor.execute(
                "INSERT INTO Attendance (EmployeeID, Date, Status) VALUES (%s, %s, %s)",
                (emp_id, date, status)
            )
        conn.commit()

        cursor.close()
        conn.close()

        flash('Attendance marked successfully!', 'success')
        return redirect(url_for('attendance'))

    cursor.close()
    conn.close()
    return render_template('mark_attendance.html', employees=employees)



if __name__ == '__main__':
    app.run(debug=True)
