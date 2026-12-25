# Hello Cafe

Django cafe management system with owner, chef, waiter and customer logins.

## Run

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver --nostatic
```

Demo logins: owner01, chef01, waiter01, customer01 (password: demo12345). Local demo only.