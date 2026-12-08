# Secure Medical Image Storage using Blockchain

## Run
    python -m venv venv
    venv\Scripts\activate          (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py runserver
Open http://127.0.0.1:8000/   Admin login: admin / admin
Doctor OTP is printed in the terminal.

## Demo flow
1. Register a user, log in as admin, activate the user. Admin adds a doctor (mobile number).
2. User logs in, uploads an image (encrypted with AES-256-GCM, SHA-256 hash written to a mined block).
3. Doctor logs in with mobile + OTP: "Verify & View" shows DENIED (no consent yet).
4. User clicks Grant on the consent column. Doctor clicks Verify & View: VERIFIED, image decrypted.
5. Tamper demo: python tamper.py media/files/<file>.enc  then Verify & View again: TAMPERED.
6. Admin > Blockchain shows chain status. Admin > Audit Log shows every event.

## What was added to the original repo
- users/crypto_utils.py  AES-256-GCM encrypt/decrypt + SHA-256
- users/blkchain.py      image hash in transactions, proof of work, chain validation
- users/chainstore.py    blockchain persisted in DB, audit logging
- users/models.py        imageHash, aesKey, consent fields; BlockModel; AuditLog
- users/views.py         encrypt on upload, hashed passwords, consent toggle
- doctors/views.py       OTP gate, ViewImage (consent + hash check + decrypt)
- admins/views.py        chain validity status, audit log page
- tamper.py              attack simulation for demo
