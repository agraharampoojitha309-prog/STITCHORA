STITCHORA — COMPLETE LOCAL FLASK PROJECT

WHAT IS INCLUDED
- Modern responsive website design
- Home, registration, login and logout
- Customer dashboard and appointment booking
- Customer measurement storage
- Tailor dashboard, profile and order status updates
- Customer name, email and saved measurements visible to tailor
- Delivery dashboard and delivery status updates
- Admin dashboard overview
- Customer feedback and ratings
- English / Telugu navigation and home text
- SQLite database created automatically

RUN ON WINDOWS
1. Extract this ZIP file.
2. Open the extracted STITCHORA_Complete folder in VS Code.
3. Open Terminal > New Terminal.
4. Run:
   py -m venv venv
   .\venv\Scripts\python.exe -m pip install -r requirements.txt
   .\venv\Scripts\python.exe app.py
5. Open Chrome:
   http://127.0.0.1:5000

DEMO LOGIN ACCOUNTS
Customer: customer@example.com / Customer123!
Tailor:   tailor@example.com / Tailor123!
Delivery: delivery@example.com / Delivery123!
Admin:    admin@example.com / Admin123!

IMPORTANT
- The SQLite database file stitchora.db is created automatically in this folder.
- Demo accounts are created automatically the first time the app runs.
- This is a local learning/demo version. It is NOT deployed to Amazon AWS.
- Real email/SMS notifications, online payments, live delivery tracking and production security are not included.
- Before public deployment, set a strong SECRET_KEY, use a production server, enable HTTPS, review permissions and configure cloud services.
