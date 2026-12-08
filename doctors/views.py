import mimetypes
import os
import base64
from django.conf import settings
from cryptography.exceptions import InvalidTag
from django.shortcuts import render
from users.chainstore import get_chain, log_event
from users.crypto_utils import decrypt_bytes, sha256_bytes
from users.models import DoctorRegistrationModel,PatientModel
from django.contrib import messages
import random


# Create your views here.


def DoctorLoginCheck(request):
    if request.method == "POST":
        mobile = request.POST.get('mobile')

        try:
            check = DoctorRegistrationModel.objects.get(mobile=mobile)
            if check.id:
                request.session['id'] = check.id
                request.session['otp_ok'] = False
                request.session['email'] = check.email
                request.session['loginid'] = check.doctorName
                request.session['email'] = check.email
                otp = ''.join([str(random.randint(0, 999)).zfill(3) for _ in range(2)])
                print("OTP:", otp)
                request.session['originalOtp'] = otp
                return render(request, 'otpCheck.html', {})
            else:
                messages.success(request, 'Invalid Mobile Number')
                return render(request, 'DoctorLogin.html')
        except Exception as e:
            messages.success(request, 'Invalid Mobile Number')
            pass
        # messages.success(request, 'Invalid Mobile')
    return render(request, 'DoctorLogin.html', {})


def drOtpCheck(request):
    if request.method == 'POST':
        brOtp = request.POST.get('brotp')
        originalOtp = request.session['originalOtp']
        if originalOtp == brOtp:
            request.session['otp_ok'] = True
            return render(request, 'dctrs/doctorHome.html',{})
        else:
            messages.success(request, 'Invalid OPT')
            return render(request, 'DoctorLogin.html')


def DoctorHome(request):
    return render(request, 'dctrs/doctorHome.html', {})


def ViewMedicalInfo(request):
    if not request.session.get('otp_ok'):
        return render(request, 'DoctorLogin.html')
    loginid = request.session['loginid']
    data = PatientModel.objects.filter(doctor=loginid)
    return render(request, 'dctrs/viewPatients.html', {'data': data})


def ViewImage(request):
    """Verify integrity against the blockchain, check consent, then decrypt for the doctor."""
    if not request.session.get('otp_ok'):
        return render(request, 'DoctorLogin.html')
    doctor = request.session['loginid']
    patient = PatientModel.objects.filter(id=request.GET.get('id'), doctor=doctor).first()
    if not patient:
        return render(request, 'dctrs/verifyResult.html', {'status': 'DENIED', 'reason': 'Record not found for this doctor.'})

    ctx = {'patient': patient, 'status': 'DENIED'}
    if not patient.consent:
        log_event(doctor, 'doctor', 'VIEW_DENIED', patient.id, 'patient has not given consent')
        ctx['reason'] = 'Patient has not granted consent for this image.'
        return render(request, 'dctrs/verifyResult.html', ctx)

    path = os.path.join(settings.MEDIA_ROOT, patient.file.name)
    if not os.path.exists(path):
        log_event(doctor, 'doctor', 'VIEW_FAILED', patient.id, 'encrypted file missing')
        ctx.update(status='TAMPERED', reason='Encrypted file is missing from storage.')
        return render(request, 'dctrs/verifyResult.html', ctx)
    with open(path, 'rb') as f:
        blob = f.read()

    current_hash = sha256_bytes(blob)
    chain = get_chain()
    chain_ok, bad_block = chain.is_valid()
    block_index = chain.find_hash(current_hash)      # is the CURRENT file hash registered on-chain?
    ctx.update(current_hash=current_hash, stored_hash=patient.imageHash,
               chain_ok=chain_ok, block_index=block_index, hash_match=(current_hash == patient.imageHash))

    if not chain_ok:
        ctx.update(status='TAMPERED', reason=f'Blockchain integrity broken at block {bad_block}.')
    elif block_index is None or not ctx['hash_match']:
        ctx.update(status='TAMPERED', reason='Image hash does not match the hash stored on the blockchain.')
    else:
        try:
            plain = decrypt_bytes(patient.aesKey, blob)
            mime = mimetypes.guess_type(patient.fileName)[0] or 'application/octet-stream'
            if mime.startswith('image/'):
                ctx['image_data'] = f"data:{mime};base64," + base64.b64encode(plain).decode()
            ctx.update(status='VERIFIED', reason='Hash matches the blockchain record. Image decrypted.')
        except InvalidTag:
            ctx.update(status='TAMPERED', reason='AES authentication failed. Ciphertext was modified.')
    log_event(doctor, 'doctor', 'VIEW_' + ctx['status'], patient.id, ctx['reason'])
    return render(request, 'dctrs/verifyResult.html', ctx)
