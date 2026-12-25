# STITCHORA — Complete Flask Tailoring Management Website

A responsive tailoring platform with customer, tailor and admin roles; registration/login; measurement profiles; appointments; order tracking; tailor assignment; delivery dates; and feedback.

## Run on Windows (VS Code / PowerShell)

1. Extract this ZIP.
2. Open the extracted `STITCHORA_Complete` folder in VS Code.
3. In the VS Code terminal run:

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe app.py
```

4. Open `http://127.0.0.1:5000` in Chrome.

## Demo login accounts

- Customer: `customer@stitchora.com` / `customer123`
- Tailor: `tailor@stitchora.com` / `tailor123`
- Admin: `admin@stitchora.com` / `admin123`

Change the demo passwords and `SECRET_KEY` before public deployment. The SQLite database is created automatically on first run.

## Features

- Customer and tailor self-registration; role-based login
- Customer measurement profile (cm)
- Appointment booking and preferred delivery date
- Customer order tracking and tailor assignment display
- Tailor dashboard to accept/update orders and statuses
- Admin overview of users, orders and tailor assignment
- Feedback/rating after delivery
- Tailor directory and responsive luxury-style pages
- `/health` endpoint for deployment health checks

## Important: GitHub Pages vs Flask hosting

GitHub Pages hosts static HTML/CSS/JavaScript only. It cannot run this Flask backend, Python routes, SQLite database, login, booking or dashboards. This ZIP is the full working Flask application. Deploy the Flask app to a Python host (for example Render) and use GitHub for source code. The existing GitHub Pages URL can remain a static preview, but it cannot provide the backend features by itself.

## Existing GitHub repository

https://github.com/agraharampoojitha309-prog/STITCHORA

Existing Pages preview:
https://agraharampoojitha309-prog.github.io/STITCHORA/

To update that repository, copy the project files into the repository working folder and commit/push them. For full functionality, deploy this Flask project to a Python web host and use that deployed app URL.


## Local fashion images

The home hero and design gallery use local images in `static/images/` so they do not rely on third-party image URLs. Included: `hero.jpg`, `boat-neck.jpg`, `festive-embroidery.jpg`, `modern-neck.jpg`, `traditional-blouse.jpg`, and `tailoring-details.jpg`.
