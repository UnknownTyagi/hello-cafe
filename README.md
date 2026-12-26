# ☕ Hello Cafe

A cafe management system built with Django, with separate logins for the owner, chefs, waiters and customers.

## ✨ Features

- **Owner:** manage staff, customer bills, menu, raw materials and expenses
- **Chef and waiter:** view attendance, ratings and leave requests
- **Customer:** browse the menu, place orders, download PDF bills and rate the service
- Waiter and chef are assigned to orders automatically
- Each role can open only its own pages

## 🛠️ Built With

Python, Django, django-unfold, SQLite, HTML, CSS, JavaScript and jsPDF

## 🚀 Run Locally

```bash
git clone https://github.com/UnknownTyagi/hello-cafe.git
cd hello-cafe
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver --nostatic
```

Demo logins: `owner01`, `chef01`, `waiter01`, `customer01` (password: `demo12345`). For local use only.

## 📸 Screenshots

### Login

<img src="screenshots/login%20(1).png" width="100%" alt="Login page">

### Customer

<p>
<img src="screenshots/customer%20(1).png" width="49%" alt="Customer 1">
<img src="screenshots/customer%20(2).png" width="49%" alt="Customer 2">
<img src="screenshots/customer%20(3).png" width="49%" alt="Customer 3">
<img src="screenshots/customer%20(4).png" width="49%" alt="Customer 4">
<img src="screenshots/customer%20(5).png" width="49%" alt="Customer 5">
<img src="screenshots/customer%20(6).png" width="49%" alt="Customer 6">
<img src="screenshots/customer%20(7).png" width="49%" alt="Customer 7">
<img src="screenshots/customer%20(8).png" width="49%" alt="Customer 8">
<img src="screenshots/customer%20(9).png" width="49%" alt="Customer 9">
<img src="screenshots/customer%20(10).png" width="49%" alt="Customer 10">
</p>

### Owner

<p>
<img src="screenshots/owner%20(1).png" width="49%" alt="Owner 1">
<img src="screenshots/owner%20(2).png" width="49%" alt="Owner 2">
<img src="screenshots/owner%20(3).png" width="49%" alt="Owner 3">
<img src="screenshots/owner%20(4).png" width="49%" alt="Owner 4">
<img src="screenshots/owner%20(5).png" width="49%" alt="Owner 5">
<img src="screenshots/owner%20(6).png" width="49%" alt="Owner 6">
<img src="screenshots/owner%20(7).png" width="49%" alt="Owner 7">
<img src="screenshots/owner%20(8).png" width="49%" alt="Owner 8">
<img src="screenshots/owner%20(9).png" width="49%" alt="Owner 9">
</p>

### Waiter

<p>
<img src="screenshots/waiter%20(1).png" width="49%" alt="Waiter 1">
<img src="screenshots/waiter%20(2).png" width="49%" alt="Waiter 2">
<img src="screenshots/waiter%20(3).png" width="49%" alt="Waiter 3">
</p>

### Admin Panel

<p>
<img src="screenshots/admin%20(1).png" width="49%" alt="Admin 1">
<img src="screenshots/admin%20(2).png" width="49%" alt="Admin 2">
<img src="screenshots/admin%20(3).png" width="49%" alt="Admin 3">
<img src="screenshots/admin%20(4).png" width="49%" alt="Admin 4">
<img src="screenshots/admin%20(5).png" width="49%" alt="Admin 5">
<img src="screenshots/admin%20(6).png" width="49%" alt="Admin 6">
<img src="screenshots/admin%20(7).png" width="49%" alt="Admin 7">
<img src="screenshots/admin%20(8).png" width="49%" alt="Admin 8">
<img src="screenshots/admin%20(9).png" width="49%" alt="Admin 9">
<img src="screenshots/admin%20(10).png" width="49%" alt="Admin 10">
</p>

## 📄 License

MIT License