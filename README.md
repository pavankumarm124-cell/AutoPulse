# AutoPulse – Vehicle Service Tracking and Transparency System

A Flask and MongoDB prototype for digitizing vehicle workshop customer registration and service job cards.

## Features
- Admin registration and login
- Customer and vehicle registration with optional vehicle image
- Linked customer and vehicle records
- Parts selection, quantities, notes, labour, GST and discount
- Save a service job card to MongoDB

## Run locally
Install Python 3 and MongoDB Community Server, and start MongoDB. In the project folder:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000, register an admin, log in, enter customer and vehicle details, then add parts and save the job card. MongoDB database: `autopulse`; collections: `admins`, `customers`, `vehicles`, `service_jobs`. Bootstrap loads from a CDN, requiring internet access for styling.

## Configuration
`MONGO_URI` defaults to `mongodb://localhost:27017/`. Set `SECRET_KEY` to a strong random value before deployment. Uploaded images are stored locally in `uploads/` and excluded from Git.

## Scope
This is a local demonstration build assembled from the available project files. Customer-facing tracking, invoice generation and other future modules are not included in this build. Public admin registration and the default secret are for local testing only; restrict registration, configure authentication and use a production server before deploying. Test the workflow with your own MongoDB instance.
