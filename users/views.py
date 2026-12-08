from django.shortcuts import render, HttpResponse, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from .forms import UserRegistrationForm
from .models import UserRegistrationModel, DoctorRegistrationModel, PatientModel, BlockChainTransactionModel
from django.conf import settings
from .chainstore import get_chain, save_block, log_event
from .crypto_utils import encrypt_bytes, sha256_bytes
from datetime import datetime
import os
import uuid
import json


# Create your views here.
from django.shortcuts import render, HttpResponse
from django.contrib import messages
from .forms import UserRegistrationForm
from .models import UserRegistrationModel, DoctorRegistrationModel, PatientModel, BlockChainTransactionModel
from django.conf import settings
from django.core.files.storage import FileSystemStorage
import numpy as np
import random
import os
from .blkchain import Blockchain
from datetime import datetime
import json

blockchain = Blockchain()


# Create your views here.
def UserRegisterActions(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            print('Data is Valid')
            user = form.save(commit=False)
            user.password = make_password(user.password)   # never store plain text
            user.save()
            messages.success(request, 'You have been successfully registered')
            form = UserRegistrationForm()
            return render(request, 'UserRegistrations.html', {'form': form})
        else:
            messages.success(request, 'Email or Mobile Already Existed')
            print("Invalid form")
    else:
        form = UserRegistrationForm()
    return render(request, 'UserRegistrations.html', {'form': form})


def UserLoginCheck(request):
    if request.method == "POST":
        loginid = request.POST.get('loginid')
        pswd = request.POST.get('pswd')
        print("Login ID = ", loginid, ' Password = ', pswd)
        try:
            check = UserRegistrationModel.objects.get(loginid=loginid)
            if not check_password(pswd, check.password):
                raise ValueError('bad password')
            status = check.status
            print('Status is = ', status)
            if status == "activated":
                request.session['id'] = check.id
                request.session['loggeduser'] = check.name
                request.session['loginid'] = loginid
                request.session['email'] = check.email
                print("User id At", check.id, status)
                return render(request, 'users/UserHomePage.html', {})
            else:
                messages.success(request, 'Your Account Not at activated')
                return render(request, 'UserLogin.html')
        except Exception as e:
            print('Exception is ', str(e))
            pass
        messages.success(request, 'Invalid Login id and password')
    return render(request, 'UserLogin.html', {})


def UserHome(request):
    return render(request, 'users/UserHomePage.html', {})


def AddMedicalData(request):
    if request.method == 'POST':
        patientName = request.POST.get('patientName')
        department = request.POST.get('dpts')
        doctor = request.POST.get('doctor')
        address = request.POST.get('address')
        patientEmail = request.POST.get('patientEmail')
        mobile = request.POST.get('mobile')
        loginid = request.session['loginid']

        # 1. read the original image and ENCRYPT it (AES-256-GCM)
        image_file = request.FILES['file']
        raw = image_file.read()
        key_hex, encrypted = encrypt_bytes(raw)

        # 2. SHA-256 of the encrypted image
        image_hash = sha256_bytes(encrypted)

        # 3. save only the encrypted file (plain image is never written to disk)
        safe_name = os.path.basename(image_file.name)
        enc_name = f"{uuid.uuid4().hex}_{safe_name}.enc"
        folder = os.path.join(settings.MEDIA_ROOT, 'files')
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, enc_name), 'wb') as f:
            f.write(encrypted)

        patient = PatientModel.objects.create(
            loginid=loginid, patientName=patientName, department=department, doctor=doctor,
            address=address, patientEmail=patientEmail, mobile=mobile,
            fileName=safe_name, file='files/' + enc_name,
            imageHash=image_hash, aesKey=key_hex, consent=False)

        # 4. write the hash on the blockchain (proof of work, persisted in DB)
        blockchain = get_chain()
        blockchain.new_transaction(loginid, doctor, image_hash, patient.id)
        proof = blockchain.proof_of_work(blockchain.last_block['proof'])
        block = blockchain.new_block(proof)
        save_block(block)

        tx = block['transactions'][0]
        prev = blockchain.chain[-2]
        p_tx = prev['transactions'][0] if prev['transactions'] else {}
        BlockChainTransactionModel.objects.create(
            c_index=block['index'], c_timestamp=datetime.fromtimestamp(block['timestamp']),
            c_sender=tx['sender'], c_recipient=tx['recipient'], c_vote=tx['image_hash'],
            c_proof=block['proof'], c_previous_hash=block['previous_hash'],
            p_index=prev['index'], p_timestamp=datetime.fromtimestamp(prev['timestamp']),
            p_sender=p_tx.get('sender', '-'), p_recipient=p_tx.get('recipient', '-'),
            p_vote=p_tx.get('image_hash', '-'), p_proof=prev['proof'],
            p_previous_hash=prev['previous_hash'])

        log_event(loginid, 'user', 'UPLOAD', patient.id,
                  f'encrypted + hash {image_hash[:16]}... written to block {block["index"]}')
        return render(request, 'users/UploadForm.html', {'msg': 'Success'})
    return render(request, 'users/UploadForm.html', {})


def get_doctors(request):
    if request.method == 'GET':
        department = request.GET.copy().get('department')
        print(department)
        context = dict()
        if department and DoctorRegistrationModel.objects.filter(doctorQualification=department).exists:
            data = DoctorRegistrationModel.objects.filter(doctorQualification=department)

        result_list = list(data.values('doctorName'))
        # print('What is Data', data, result_list)
        return HttpResponse(json.dumps(result_list))


def UserViewPatients(request):
    loginid = request.session['loginid']
    data = PatientModel.objects.filter(loginid=loginid)
    return render(request, 'users/viewPatients.html', {'data': data})


def ToggleConsent(request):
    """Patient grants or revokes the doctor's access to one image."""
    loginid = request.session['loginid']
    patient = PatientModel.objects.filter(id=request.GET.get('id'), loginid=loginid).first()
    if patient:
        patient.consent = not patient.consent
        patient.save()
        log_event(loginid, 'user', 'CONSENT_GRANTED' if patient.consent else 'CONSENT_REVOKED',
                  patient.id, f'doctor: {patient.doctor}')
    return redirect('UserViewPatients')
